"""Format, corruption, S2C-boundary and CLI checks using independent wire bytes."""

from dataclasses import replace
import gzip
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dmo_parser as parser


ROOT = Path(__file__).resolve().parents[1]
TRAILER = struct.pack("<iii", -1, -1, 88) + bytes(88)


def header(*, magic=b"ASSAULTCUBE_DEMO", version=2, protocol=1300):
    # Independent concatenation explicitly includes the Win32 tail padding.
    return magic + struct.pack("<ii", version, protocol) + bytes(80 + 322 + 2)


def frame(payload=b"", time=0, channel=1):
    return struct.pack("<iii", time, channel, len(payload)) + payload


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ac-dmo-tests-")
        self.root = Path(self.temp.name).resolve()
        # Verify the owned temporary directory before its automatic cleanup.
        self.assertEqual(self.root.parent, Path(tempfile.gettempdir()).resolve())
        self.addCleanup(self.temp.cleanup)

    def file(self, decompressed, *, compressed=True):
        path = self.root / "input.dmo"
        path.write_bytes(gzip.compress(decompressed, mtime=0) if compressed else decompressed)
        return path

    def parse(self, body=b"", **kwargs):
        return parser.parse_demo(self.file(header() + body + TRAILER), **kwargs)

    def test_classroom_fixture_expected_statistics(self):
        spec = importlib.util.spec_from_file_location("sample_fixture", ROOT / "examples/make_sample_demo.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        path = self.root / "synthetic.dmo"
        path.write_bytes(module.build_demo())
        result = parser.parse_demo(path, strict=True)
        self.assertTrue(result["synthetic_fixture"])
        self.assertEqual(result["maps"][0]["map"], "ac_desert")
        self.assertEqual(result["maps"][0]["mode"], "Deathmatch")
        self.assertEqual(result["duration"]["milliseconds"], 120000)
        self.assertEqual(result["frames"]["normal_records"], 6)
        self.assertEqual(result["message_coverage"]["decoded_messages"], 20)
        self.assertTrue(result["message_coverage"]["complete"])
        self.assertEqual(result["events"], {
            "kill_events": 2, "death_events": 3, "suicides": 1,
            "unattributed_deaths": 0, "damage_events": 2,
            "incoming_hit_damage": 38, "reloads": 1, "shot_effects": 2,
        })
        self.assertEqual(result["client_slots"][0]["last_seen_name"], "Student_A")

    def test_getint_known_wire_vectors(self):
        vectors = [("00", 0), ("7f", 127), ("82", -126), ("ff", -1),
                   ("808000", 128), ("8081ff", -127), ("8080ff", -128),
                   ("800080", -32768), ("8100800000", 32768),
                   ("81ffffff7f", 2147483647), ("8100000080", -2147483648)]
        for encoded, expected in vectors:
            with self.subTest(encoded=encoded):
                self.assertEqual(parser.Cursor(bytes.fromhex(encoded)).integer(), expected)

    def test_getuint_four_byte_sign_rule_and_boundary(self):
        vectors = [("7f", 127), ("8001", 128), ("808001", 16384),
                   ("80808001", 2097152), ("ffffffff", -1),
                   ("80808080", -268435456)]
        for encoded, expected in vectors:
            with self.subTest(encoded=encoded):
                cursor = parser.Cursor(bytes.fromhex(encoded) + b"\x2a")
                self.assertEqual(cursor.uint(), expected)
                self.assertEqual(cursor.byte(), 42)

    def test_s2c_sizes_do_not_use_generic_msgsize_table(self):
        payload = bytes([33] + [0] * 24 + [34] + [0] * 22
                        + [41, 3, 1, 18, 0, 2, 94, 1, 26, 1, 0, 1, 6])
        result = self.parse(frame(payload), strict=True)
        for name in ("SPAWNSTATE", "SPAWN", "ITEMACC", "VOICECOMTEAM", "PAUSEMODE", "DIED"):
            self.assertEqual(result["message_counts"]["SV_" + name], 1)
        self.assertEqual(result["events"]["kill_events"], 1)

    def test_unknown_message_does_not_scan_for_fake_kills(self):
        result = self.parse(frame(bytes([90, 26, 1, 0, 1, 6])))
        self.assertFalse(result["message_coverage"]["complete"])
        self.assertEqual(result["events"]["kill_events"], 0)
        self.assertEqual(result["message_coverage"]["undecoded_bytes"], 6)

    def test_client_only_message_sizes_are_not_guessed(self):
        # PING45 and PRIMARYWEAP62 have no S2C handler in this release.
        for token in (45, 62):
            with self.subTest(token=token):
                result = self.parse(frame(bytes([token, 0, 26, 1, 0, 1, 6])))
                self.assertFalse(result["message_coverage"]["complete"])
                self.assertEqual(result["events"]["kill_events"], 0)

    def test_unknown_nested_payload_preserves_outer_boundary(self):
        nested = bytes([90, 26, 1, 0, 1, 6])
        outer = bytes([89, 1, len(nested)]) + nested + bytes([26, 1, 0, 1, 6])
        result = self.parse(frame(outer))
        self.assertEqual(result["events"]["kill_events"], 1)
        self.assertFalse(result["message_coverage"]["complete"])
        self.assertEqual(result["message_coverage"]["issue_examples"][0]["payload_offset"], 3)

    def test_unknown_top_level_does_not_prevent_later_frames(self):
        result = self.parse(frame(b"\x7f") + frame(bytes([26, 1, 0, 1, 6]), time=1000))
        self.assertEqual(result["events"]["kill_events"], 1)
        self.assertEqual(result["message_coverage"]["fully_decoded_frames"], 1)

    def test_strict_mode_rejects_unsupported(self):
        with self.assertRaises(parser.UnsupportedMessage):
            self.parse(frame(b"\x5a"), strict=True)

    def test_position_and_file_bytes_are_not_message_tokens(self):
        result = self.parse(frame(bytes([26, 1, 0, 1, 6]), channel=0)
                            + frame(bytes([26, 1, 0, 1, 6]), channel=2))
        self.assertEqual(result["events"]["kill_events"], 0)
        self.assertEqual(result["frames"]["by_channel"], {"0": 1, "2": 1})

    def test_signature_raw_bytes_do_not_become_messages(self):
        payload = bytes([92]) + bytes([26]) * 24 + bytes([93, 10]) + bytes([26]) * 68
        payload += bytes([26, 1, 0, 1, 6])
        result = self.parse(frame(payload), strict=True)
        self.assertEqual(result["events"]["kill_events"], 1)
        self.assertEqual(result["message_counts"]["SV_DEMOSIGNATURE"], 1)

    def test_dropped_flag_uses_getuint(self):
        payload = bytes.fromhex("400002800180800180808001") + bytes([26, 1, 0, 1, 6])
        result = self.parse(frame(payload), strict=True)
        self.assertEqual(result["events"]["kill_events"], 1)

    def test_damage_is_incoming_value_not_inferred_health_loss(self):
        result = self.parse(frame(bytes([28, 1, 0, 6, 22, 91, 87])))
        self.assertEqual(result["events"]["incoming_hit_damage"], 22)
        self.assertIn("not health loss", parser.format_summary(result))

    def test_negative_damage_rejected(self):
        with self.assertRaisesRegex(parser.ParseError, "negative incoming"):
            self.parse(frame(bytes([28, 1, 0, 6, 255, 91, 87])))

    def test_minus_protocol_is_compatible_but_reported(self):
        result = parser.parse_demo(self.file(header(protocol=-1300) + TRAILER))
        self.assertEqual(result["header"]["protocol"], -1300)
        self.assertTrue(any("modified" in note for note in result["notes"]))

    def test_bad_header_fields(self):
        cases = [(header(magic=b"WRONG_MAGIC_____"), "magic"),
                 (header(version=3), "version"), (header(protocol=1201), "protocol")]
        for raw, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(parser.ParseError, error):
                parser.parse_demo(self.file(raw + TRAILER))

    def test_outer_gzip_required(self):
        with self.assertRaisesRegex(parser.ParseError, "gzip"):
            parser.parse_demo(self.file(header(), compressed=False))

    def test_header_is_428_not_426_or_24(self):
        self.assertEqual(parser.HEADER.size, 428)
        for size in (24, 426, 427):
            with self.subTest(size=size), self.assertRaisesRegex(parser.ParseError, "truncated"):
                parser.parse_demo(self.file(header()[:size]))

    def test_header_padding_not_treated_as_magic_or_packet(self):
        changed = bytearray(header())
        changed[426:] = b"\xaa\xbb"
        result = parser.parse_demo(self.file(bytes(changed) + TRAILER))
        self.assertEqual(result["frames"]["normal_records"], 0)

    def test_gzip_crc_failure(self):
        data = bytearray(gzip.compress(header() + TRAILER, mtime=0))
        data[-8] ^= 1
        with self.assertRaisesRegex(parser.ParseError, "gzip"):
            parser.parse_demo(self.file(bytes(data), compressed=False))

    def test_truncated_compressed_trailer(self):
        data = gzip.compress(header() + TRAILER, mtime=0)[:-3]
        with self.assertRaises(parser.ParseError):
            parser.parse_demo(self.file(data, compressed=False))

    def test_truncated_stamp_and_payload(self):
        cases = [header() + b"\0", header() + struct.pack("<iii", 0, 1, 10) + b"abc"]
        for raw in cases:
            with self.subTest(raw=raw[-16:]), self.assertRaisesRegex(parser.ParseError, "truncated"):
                parser.parse_demo(self.file(raw))

    def test_truncated_known_message_is_fatal(self):
        with self.assertRaisesRegex(parser.ParseError, "frame 1"):
            self.parse(frame(bytes([26, 1, 0, 1])))

    def test_invalid_stamp_values(self):
        for stamp in ((-2, 1, 0), (0, -1, 0), (0, 3, 0), (0, 1, -1)):
            with self.subTest(stamp=stamp), self.assertRaisesRegex(parser.ParseError, "invalid stamp"):
                parser.parse_demo(self.file(header() + struct.pack("<iii", *stamp)))

    def test_final_record_length_truncation_and_trailing_data(self):
        cases = [struct.pack("<iii", -1, -1, 87) + bytes(87),
                 TRAILER[:-1], TRAILER + b"\0"]
        for raw in cases:
            with self.subTest(size=len(raw)), self.assertRaises(parser.ParseError):
                parser.parse_demo(self.file(header() + raw))

    def test_final_stamp_does_not_affect_duration_or_normal_count(self):
        result = self.parse(frame(time=1000) + frame(time=6000))
        self.assertEqual(result["duration"]["milliseconds"], 5000)
        self.assertEqual(result["frames"]["normal_records"], 2)
        self.assertEqual(result["final_record"]["authentication"], "not verified")

    def test_missing_final_record_is_reported(self):
        result = parser.parse_demo(self.file(header() + frame(time=7)))
        self.assertFalse(result["final_record"]["present"])
        self.assertTrue(any("unfinished" in note for note in result["notes"]))

    def test_timestamp_regression_span_is_explicit(self):
        result = self.parse(frame(time=5000) + frame(time=1000))
        self.assertEqual(result["duration"]["milliseconds"], 4000)
        self.assertEqual(result["duration"]["timestamp_regressions"], 1)

    def test_limits_before_large_payload_allocation(self):
        limits = replace(parser.Limits(), max_payload_bytes=8)
        with self.assertRaisesRegex(parser.ParseError, "payload length"):
            parser.parse_demo(self.file(header() + struct.pack("<iii", 0, 1, 2**30)), limits=limits)
        with self.assertRaisesRegex(parser.ParseError, "decompressed"):
            self.parse(frame(b"\0"), limits=replace(parser.Limits(), max_uncompressed_bytes=428))
        with self.assertRaisesRegex(parser.ParseError, "record count"):
            self.parse(frame() + frame(), limits=replace(parser.Limits(), max_records=1))
        with self.assertRaisesRegex(parser.ParseError, "message count"):
            self.parse(frame(bytes([3, 0, 3, 0])), limits=replace(parser.Limits(), max_messages=1))

    def test_client_length_and_nesting_limits(self):
        for payload in (bytes([89, 0, 10, 3, 0]), bytes.fromhex("5900ffffffff")):
            with self.subTest(payload=payload), self.assertRaises(parser.ParseError):
                self.parse(frame(payload))
        nested = bytes([89, 0, 3, 89, 0, 0])
        with self.assertRaisesRegex(parser.ParseError, "nesting"):
            self.parse(frame(nested), limits=replace(parser.Limits(), max_nesting=1))

    def test_encoded_high_bit_character_and_unterminated_string(self):
        cursor = parser.Cursor(bytes.fromhex("8080ff00"))
        self.assertEqual(cursor.string(), "\\x80")
        with self.assertRaises(parser.ParseError):
            self.parse(frame(b"\x2aunterminated"))

    def test_terminal_controls_are_escaped(self):
        raw = bytearray(header())
        raw[24:29] = b"\x1b[31m"
        result = parser.parse_demo(self.file(bytes(raw) + TRAILER))
        output = parser.format_summary(result)
        self.assertNotIn("\x1b", output)
        self.assertIn("\\x1b", output)

    def test_cli_json_and_exit_codes(self):
        good = self.file(header() + frame(bytes([3, 0])) + TRAILER)
        command = [sys.executable, str(ROOT / "dmo_parser.py"), str(good), "--json"]
        completed = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["header"]["size"], 428)
        good.write_bytes(gzip.compress(header() + frame(b"\x5a") + TRAILER))
        completed = subprocess.run(command + ["--strict"], text=True, capture_output=True)
        self.assertEqual(completed.returncode, 3)
        self.assertEqual(json.loads(completed.stdout)["exit_code"], 3)
        good.write_bytes(b"invalid")
        completed = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(completed.returncode, 2)
        self.assertNotIn("Traceback", completed.stderr)


if __name__ == "__main__":
    unittest.main()
