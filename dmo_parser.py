#!/usr/bin/env python3
"""Read AssaultCube 1.3.0.2 / protocol 1300 replay files offline.

Standard library only, Python 3.10+. No game installation is needed to run it.
The verified file layout is documented in evidence/technical/PHASE2_FINDINGS.md. Binary anchors:
0x497E10 reads the 428-byte header; 0x4991D0 writes 12-byte record stamps;
0x499320 appends {-1, -1, 88}; 0x4909F0 serializes welcome/map metadata.

Message bodies follow the exact release's *server-to-client* handlers in
clients2c.cpp. protocol.cpp's generic msgsize table is not a S2C schema.
Position/file channels stay opaque. Unknown channel-1 messages stop only the
current bounded payload; they never trigger speculative byte resynchronization.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import gzip
import json
from pathlib import Path
import struct
import sys
from typing import BinaryIO
import zlib


MAGIC = b"ASSAULTCUBE_DEMO"  # Exactly 16 bytes, WITHOUT a terminating NUL.
HEADER = struct.Struct("<16sii80s322s2x")  # Two Win32 ABI tail-padding bytes.
STAMP = struct.Struct("<iii")
DEMO_VERSION = 2
PROTOCOL = 1300
MAX_CLIENTS = 256
SYNTHETIC_MARKER = "[SYNTHETIC FIXTURE]"
MIB = 1024 * 1024

MESSAGE_NAMES = """
SERVINFO SERVINFO_RESPONSE SERVINFO_CONTD WELCOME INITCLIENT POS POSC POSC2 POSC3
POSC4 POSN TEXT TEAMTEXT TEXTME TEAMTEXTME TEXTPRIVATE SOUND VOICECOM VOICECOMTEAM
CDIS SHOOT EXPLODE SUICIDE AKIMBO RELOAD GIBDIED DIED GIBDAMAGE DAMAGE HITPUSH
SHOTFX THROWNADE TRYSPAWN SPAWNSTATE SPAWN SPAWNDENY FORCEDEATH RESUME DISCSCORES
TIMEUP EDITENT ITEMACC MAPCHANGE ITEMSPAWN ITEMPICKUP PING PONG CLIENTPING
EDITMODE EDITXY EDITARCH EDITBLOCK EDITD EDITE NEWMAP SENDMAP RECVMAP REMOVEMAP
SERVMSG SERVMSGVERB ITEMLIST WEAPCHANGE PRIMARYWEAP FLAGACTION FLAGINFO FLAGMSG
FLAGCNT ARENAWIN SETADMIN SERVOPINFO CALLVOTE CALLVOTESUC CALLVOTEERR VOTE
VOTERESULT SETTEAM TEAMDENY SERVERMODE IPLIST SPECTCN LISTDEMOS SENDDEMOLIST
GETDEMO SENDDEMO DEMOPLAYBACK CONNECT SWITCHNAME SWITCHSKIN SWITCHTEAM CLIENT
EXTENSION MAPIDENT DEMOCHECKSUM DEMOSIGNATURE PAUSEMODE GETVITA VITADATA
""".split()

MODE_NAMES = [
    "Team Deathmatch", "Cooperative Edit", "Deathmatch", "Survivor",
    "Team Survivor", "Capture the Flag", "Pistol Frenzy", "Bot Team Deathmatch",
    "Bot Deathmatch", "Last Swiss Standing", "One Shot One Kill",
    "Team One Shot One Kill", "Bot One Shot One Kill", "Hunt the Flag",
    "Team Keep the Flag", "Keep the Flag", "Team Pistol Frenzy",
    "Team Last Swiss Standing", "Bot Pistol Frenzy", "Bot Last Swiss Standing",
    "Bot Team Survivor", "Bot Team One Shot One Kill",
]

# Body integer counts EXCLUDE the message token. These are audited S2C counts,
# including deliberate differences from the generic/C2S msgsize table.
FIXED_BODY_INTS = {
    "SOUND": 1, "VOICECOM": 1, "VOICECOMTEAM": 2, "CDIS": 1,
    "RELOAD": 2, "GIBDIED": 4, "DIED": 4, "GIBDAMAGE": 6, "DAMAGE": 6,
    "HITPUSH": 5, "SHOTFX": 5, "THROWNADE": 7,
    "SPAWNSTATE": 24, "SPAWN": 22, "SPAWNDENY": 1, "FORCEDEATH": 1,
    "TIMEUP": 2, "ITEMACC": 2, "ITEMSPAWN": 1,
    "PONG": 1, "CLIENTPING": 1, "EDITMODE": 1,
    "WEAPCHANGE": 1, "FLAGCNT": 2, "ARENAWIN": 1,
    "SERVOPINFO": 2, "SETTEAM": 2, "TEAMDENY": 1, "SERVERMODE": 1,
    "SPECTCN": 1, "SWITCHSKIN": 2, "SWITCHTEAM": 1,
    "MAPIDENT": 2, "PAUSEMODE": 1,
}


class ParseError(Exception):
    """Invalid, truncated, incompatible, or over-budget replay data."""


class UnsupportedMessage(ParseError):
    """Strict mode encountered a message whose body is not implemented."""


@dataclass(frozen=True)
class Limits:
    max_uncompressed_bytes: int = 256 * MIB
    max_payload_bytes: int = 16 * MIB
    max_records: int = 1_000_000
    max_messages: int = 2_000_000
    max_nesting: int = 8


class Cursor:
    """A bounded view of ONE payload, or a length-delimited CLIENT subpayload."""

    def __init__(self, data: bytes | memoryview, base: int = 0):
        self.data = memoryview(data)
        self.pos = 0
        self.base = base  # Offset relative to the outermost frame's payload.

    @property
    def remaining(self) -> int:
        return len(self.data) - self.pos

    def take(self, size: int) -> memoryview:
        if size < 0 or size > self.remaining:
            raise ParseError(f"payload byte {self.base + self.pos}: need {size} bytes, "
                             f"only {self.remaining} remain")
        start = self.pos
        self.pos += size
        return self.data[start:self.pos]

    def byte(self) -> int:
        return self.take(1)[0]

    def integer(self) -> int:
        """Cube getint: signed byte, or 0x80/int16LE, or 0x81/int32LE."""
        first = self.byte()
        if first == 0x80:
            return struct.unpack("<h", self.take(2))[0]
        if first == 0x81:
            return struct.unpack("<i", self.take(4))[0]
        return first if first < 128 else first - 256

    def integers(self, count: int) -> list[int]:
        return [self.integer() for _ in range(count)]

    def uint(self) -> int:
        """Exact getuint continuation/sign-extension rule; never read byte five."""
        value = self.byte()
        if value & 0x80:
            value += (self.byte() << 7) - 0x80
            if value & (1 << 14):
                value += (self.byte() << 14) - (1 << 14)
            if value & (1 << 21):
                value += (self.byte() << 21) - (1 << 21)
            if value & (1 << 28):
                value |= 0xF0000000
        return value - (1 << 32) if value & 0x80000000 else value

    def string(self) -> str:
        # getstring narrows getint to a character; ordinary ASCII is one byte.
        raw = bytearray()
        for _ in range(16_384):
            char = self.integer() & 0xFF
            if char == 0:
                return decode_text(raw)
            raw.append(char)
        raise ParseError("encoded string exceeds the 16383-character limit")


def decode_text(raw: bytes | bytearray) -> str:
    """UTF-8 when valid; preserve undecodable bytes as printable backslash escapes."""
    return bytes(raw).decode("utf-8", errors="backslashreplace")


class BudgetReader:
    """Stream gzip data while counting decompressed bytes, not compressed size."""

    def __init__(self, stream: BinaryIO, limit: int):
        self.stream = stream
        self.limit = limit
        self.offset = 0

    def read(self, count: int) -> bytes:
        # One extra byte detects an over-budget stream without a large allocation.
        data = self.stream.read(min(count, self.limit - self.offset + 1))
        self.offset += len(data)
        if self.offset > self.limit:
            raise ParseError("decompressed data exceeds the configured byte limit")
        return data

    def exact(self, count: int, what: str, *, eof_ok: bool = False) -> bytes | None:
        start = self.offset
        chunks = bytearray()
        while len(chunks) < count:
            block = self.read(count - len(chunks))
            if not block:
                if eof_ok and not chunks:
                    return None
                raise ParseError(f"truncated {what} at decompressed offset 0x{start:x}: "
                                 f"expected {count} bytes, got {len(chunks)}")
            chunks.extend(block)
        return bytes(chunks)


class MessageDecoder:
    def __init__(self, limits: Limits, strict: bool):
        self.limits = limits
        self.strict = strict
        self.counts: Counter[str] = Counter()
        self.events: Counter[str] = Counter()
        self.clients: dict[int, str | None] = {}
        self.maps: list[dict] = []
        self.last_clock: dict | None = None
        self.issue_count = 0
        self.issue_examples: list[dict] = []
        self.undecoded_bytes = 0
        self.decoded_messages = 0

    def client(self, cn: int) -> None:
        if not 0 <= cn < MAX_CLIENTS:
            raise ParseError(f"client number {cn} is outside this build's 0..255 range")
        self.clients.setdefault(cn, None)

    def unsupported(self, cursor: Cursor, token: int, start: int,
                    frame: int, payload_offset: int) -> None:
        name = MESSAGE_NAMES[token] if 0 <= token < len(MESSAGE_NAMES) else "UNKNOWN"
        issue = {"frame": frame, "message_id": token, "name": f"SV_{name}",
                 "payload_offset": cursor.base + start,
                 "uncompressed_offset": payload_offset + cursor.base + start,
                 "undecoded_bytes": len(cursor.data) - start}
        self.issue_count += 1
        self.undecoded_bytes += issue["undecoded_bytes"]
        if len(self.issue_examples) < 20:
            self.issue_examples.append(issue)
        if self.strict:
            raise UnsupportedMessage(f"frame {frame}: unsupported {issue['name']} "
                                     f"({token}) at payload byte {issue['payload_offset']}")
        cursor.pos = len(cursor.data)  # Do not guess where an unknown body ends.

    def decode(self, cursor: Cursor, timestamp: int, frame: int, payload_offset: int,
               client_context: int | None = None, depth: int = 0) -> None:
        if depth > self.limits.max_nesting:
            raise ParseError("CLIENT envelope nesting exceeds the configured limit")
        while cursor.remaining:
            if self.decoded_messages >= self.limits.max_messages:
                raise ParseError("decoded message count exceeds the configured limit")
            start = cursor.pos
            token = cursor.integer()
            if not 0 <= token < len(MESSAGE_NAMES):
                self.unsupported(cursor, token, start, frame, payload_offset)
                return
            name = MESSAGE_NAMES[token]
            values: list[int] = []

            if name == "CLIENT":
                cn, size = cursor.integer(), cursor.uint()
                self.client(cn)
                nested_base = cursor.base + cursor.pos
                nested = Cursor(cursor.take(size), nested_base)
                # Count the validated envelope before descending, bounding recursion
                # and work even when its subpayload is only another CLIENT message.
                self.counts["SV_CLIENT"] += 1
                self.decoded_messages += 1
                self.decode(nested, timestamp, frame, payload_offset, cn, depth + 1)
                continue
            if name == "WELCOME":
                cursor.integer()  # Reported client count; not an identity roster.
            elif name == "MAPCHANGE":
                map_name = cursor.string()
                mode, size, revision, salt = cursor.integers(4)
                if len(self.maps) >= 1024:
                    raise ParseError("map-change count exceeds the 1024-entry limit")
                self.maps.append({"timestamp_ms": timestamp, "map": map_name,
                                  "mode_id": mode, "mode": mode_name(mode),
                                  "download_size": size, "revision": revision, "salt": salt})
            elif name == "INITCLIENT":
                cn = cursor.integer()
                self.client(cn)
                player_name = cursor.string()
                cursor.integers(8)  # 2 skins, team, 4 view parameters, censored IP.
                self.clients[cn] = player_name
            elif name == "RESUME":
                for _ in range(MAX_CLIENTS + 1):
                    cn = cursor.integer()
                    if cn < 0:
                        break
                    self.client(cn)
                    cursor.integers(28)  # 10 state/score fields + ammo[9] + mag[9].
                else:
                    raise ParseError("RESUME list has no negative terminator")
            elif name == "ITEMLIST":
                for _ in range(65_537):
                    if cursor.integer() == -1:
                        break
                else:
                    raise ParseError("ITEMLIST exceeds the item-list limit")
            elif name == "DISCSCORES":
                for _ in range(65_537):
                    if cursor.integer() < 0:
                        break
                    cursor.string()
                    cursor.integers(3)
                else:
                    raise ParseError("DISCSCORES exceeds the list limit")
            elif name == "FLAGINFO":
                flag, state = cursor.integers(2)
                if flag not in (0, 1) or state not in (0, 1, 2, 3):
                    raise ParseError("invalid FLAGINFO flag/state for this protocol")
                if state == 1:
                    cursor.integer()
                elif state == 2:
                    for _ in range(3):
                        cursor.uint()
            elif name == "FLAGMSG":
                _, message, _ = cursor.integers(3)
                if message == 5:  # FM_KTFSCORE adds a flag-time integer.
                    cursor.integer()
            elif name in {"TEXT", "TEXTME", "SERVMSG", "SERVMSGVERB", "SWITCHNAME"}:
                text = cursor.string()
                if name == "SWITCHNAME" and client_context is not None:
                    self.clients[client_context] = text
            elif name in {"TEAMTEXT", "TEAMTEXTME", "TEXTPRIVATE"}:
                cursor.integers(2 if name == "TEXTPRIVATE" else 1)
                cursor.string()
            elif name == "DEMOCHECKSUM":
                cursor.take(24)  # Raw bytes, not 24 encoded integers.
            elif name == "DEMOSIGNATURE":
                cursor.integer()  # Port; IP and signature are opaque raw bytes.
                cursor.take(4 + 64)
            elif name == "DEMOPLAYBACK":
                cursor.string()
                cursor.integer()
            elif name in FIXED_BODY_INTS:
                values = cursor.integers(FIXED_BODY_INTS[name])
            else:
                self.unsupported(cursor, token, start, frame, payload_offset)
                return

            if name in {"DAMAGE", "GIBDAMAGE"} and values[3] < 0:
                raise ParseError("negative incoming damage in a DAMAGE message")
            self.counts[f"SV_{name}"] += 1
            self.decoded_messages += 1
            if name in {"DIED", "GIBDIED"}:
                victim, actor, _reported_actor_frags, _gun = values
                self.events["death_events"] += 1
                if victim == actor:
                    self.events["suicides"] += 1
                elif actor >= 0:
                    self.events["kill_events"] += 1
                else:
                    self.events["unattributed_deaths"] += 1
            elif name in {"DAMAGE", "GIBDAMAGE"}:
                # The server sends incoming damage, not dodamage()'s health loss.
                self.events["damage_events"] += 1
                self.events["incoming_hit_damage"] += values[3]
            elif name == "RELOAD":
                self.events["reloads"] += 1
            elif name == "SHOTFX":
                self.events["shot_effects"] += 1
            elif name == "TIMEUP":
                self.last_clock = {"current_game_ms": values[0], "game_limit_ms": values[1]}


def mode_name(mode: int) -> str:
    if mode == -1:
        return "Demo playback"
    return MODE_NAMES[mode] if 0 <= mode < len(MODE_NAMES) else f"Unknown mode {mode}"


def parse_demo(filename: str | Path, *, strict: bool = False,
               limits: Limits | None = None) -> dict:
    """Validate gzip/header/frames and summarize supported channel-1 messages.

    Fatal format errors raise ParseError. Unsupported messages are reported as
    partial coverage unless strict=True. A final signature is recognized by
    structure only: no cryptographic authentication is performed.
    """
    limits = limits or Limits()
    if any(value <= 0 for value in asdict(limits).values()):
        raise ValueError("all parser limits must be positive")
    filename = Path(filename)
    decoder = MessageDecoder(limits, strict)
    channels: Counter[int] = Counter()
    records = payload_bytes = complete_frames = regressions = 0
    first = last = minimum = maximum = None
    final_record = None
    try:
        with filename.open("rb") as raw:
            if raw.read(2) != b"\x1f\x8b":
                raise ParseError("not a gzip replay (expected outer magic 1F 8B)")
            raw.seek(0)
            with gzip.GzipFile(fileobj=raw, mode="rb") as stream:
                reader = BudgetReader(stream, limits.max_uncompressed_bytes)
                header = reader.exact(HEADER.size, "428-byte replay header")
                magic, version, protocol, desc, players = HEADER.unpack(header)
                if magic != MAGIC:
                    raise ParseError("wrong decompressed replay magic; expected ASSAULTCUBE_DEMO")
                if version != DEMO_VERSION:
                    raise ParseError(f"unsupported demo version {version}; expected 2")
                if protocol not in (PROTOCOL, -PROTOCOL):
                    raise ParseError(f"unsupported protocol {protocol}; expected 1300 or -1300")
                description = decode_text(desc.split(b"\0", 1)[0])
                player_list = decode_text(players.split(b"\0", 1)[0])
                while True:
                    stamp_offset = reader.offset
                    stamp = reader.exact(STAMP.size, "record stamp", eof_ok=True)
                    if stamp is None:
                        break  # Reading to EOF also validates gzip's CRC/ISIZE.
                    timestamp, channel, size = STAMP.unpack(stamp)
                    if (timestamp, channel) == (-1, -1):
                        if size != 88:
                            raise ParseError(f"final record length {size}; expected 88")
                        trailer = reader.exact(88, "final digest/signature")
                        final_record = {"present": True, "digest_hex": trailer[:24].hex(),
                                        "signature_hex": trailer[24:].hex(),
                                        "authentication": "not verified"}
                        if reader.read(1):
                            raise ParseError("data follows the final digest/signature record")
                        break
                    if timestamp < 0 or channel not in (0, 1, 2) or size < 0:
                        raise ParseError(f"invalid stamp at decompressed offset 0x{stamp_offset:x}: "
                                         f"time={timestamp}, channel={channel}, length={size}")
                    if size > limits.max_payload_bytes:
                        raise ParseError(f"payload length {size} exceeds the configured byte limit")
                    if records >= limits.max_records:
                        raise ParseError("record count exceeds the configured limit")
                    payload_offset = reader.offset
                    payload = reader.exact(size, "record payload")
                    records += 1
                    payload_bytes += size
                    channels[channel] += 1
                    if first is None:
                        first = minimum = maximum = timestamp
                    if last is not None and timestamp < last:
                        regressions += 1
                    minimum = min(minimum, timestamp)
                    maximum = max(maximum, timestamp)
                    last = timestamp
                    if channel == 1:
                        previous_issues = decoder.issue_count
                        try:
                            decoder.decode(Cursor(payload), timestamp, records, payload_offset)
                        except UnsupportedMessage:
                            raise
                        except ParseError as exc:
                            raise ParseError(f"frame {records}, channel 1: {exc}") from exc
                        complete_frames += decoder.issue_count == previous_issues
                uncompressed_bytes = reader.offset
    except (OSError, EOFError, zlib.error, struct.error) as exc:
        raise ParseError(f"cannot read complete gzip replay: {exc}") from exc

    notes = []
    if final_record is None:
        notes.append("No final digest/signature record; this may be an unfinished recording.")
    if not decoder.maps:
        notes.append("No decoded SV_MAPCHANGE; map/mode are unavailable, not guessed from description.")
    if protocol < 0:
        notes.append("Negative protocol denotes a modified profile; decoding uses the known 1300 layouts.")
    if regressions:
        notes.append("Timestamps regress; duration is the min/max recorded game-time span.")
    if decoder.issue_count:
        notes.append("Event totals cover decoded messages only; unsupported payload tails were not scanned.")
    events = {name: decoder.events[name] for name in (
        "kill_events", "death_events", "suicides", "unattributed_deaths", "damage_events",
        "incoming_hit_damage", "reloads", "shot_effects")}
    return {
        "file": str(filename), "synthetic_fixture": description.startswith(SYNTHETIC_MARKER),
        "header": {"magic": MAGIC.decode("ascii"), "size": HEADER.size, "version": version,
                   "protocol": protocol, "description": description, "player_list": player_list},
        "validation": {"gzip_crc_and_size": "passed", "header_and_frames": "passed",
                       "uncompressed_bytes": uncompressed_bytes},
        "maps": decoder.maps,
        "duration": {"milliseconds": 0 if first is None else maximum - minimum,
                     "first_timestamp_ms": first, "last_timestamp_ms": last,
                     "minimum_timestamp_ms": minimum, "maximum_timestamp_ms": maximum,
                     "definition": "maximum minus minimum normal-record game milliseconds; includes intermission",
                     "timestamp_regressions": regressions},
        "frames": {"normal_records": records, "payload_bytes": payload_bytes,
                   "by_channel": {str(k): v for k, v in sorted(channels.items())}},
        "message_coverage": {"scope": "channel 1 only; channel 0 positions and channel 2 files are opaque",
                             "complete": decoder.issue_count == 0,
                             "fully_decoded_frames": complete_frames,
                             "channel_1_frames": channels[1],
                             "decoded_messages": decoder.decoded_messages,
                             "unsupported_payloads": decoder.issue_count,
                             "undecoded_bytes": decoder.undecoded_bytes,
                             "issue_examples": decoder.issue_examples},
        "message_counts": dict(sorted(decoder.counts.items())),
        "events": events,
        "client_slots": [{"id": cn, "last_seen_name": name}
                         for cn, name in sorted(decoder.clients.items())],
        "last_reported_clock": decoder.last_clock,
        "final_record": final_record or {"present": False, "authentication": "not verified"},
        "notes": notes,
    }


def printable(value: object) -> str:
    """Keep names/descriptions on one terminal line without terminal controls."""
    return "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii")
                   for c in str(value))


def format_summary(result: dict) -> str:
    header, duration = result["header"], result["duration"]
    milliseconds = duration["milliseconds"]
    seconds, millis = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    coverage = result["message_coverage"]
    lines = ["AssaultCube offline replay summary", f"File: {printable(result['file'])}"]
    if result["synthetic_fixture"]:
        lines.append("SYNTHETIC TEACHING FIXTURE - not a recorded game")
    lines += [f"Validation: gzip integrity, {header['size']}-byte header and record framing passed",
              f"Format: demo version {header['version']}, protocol {header['protocol']}",
              f"Description: {printable(header['description'])}",
              f"Header player list: {printable(header['player_list']) or '(empty)'}"]
    for entry in result["maps"]:
        lines.append(f"Map: {printable(entry['map'])} | Mode: {entry['mode']} ({entry['mode_id']}) "
                     f"| Revision: {entry['revision']}")
    if not result["maps"]:
        lines.append("Map / mode: unavailable")
    lines += [f"Recorded game-time span: {minutes:02d}:{seconds:02d}.{millis:03d} "
              "(includes intermission)",
              f"Normal records: {result['frames']['normal_records']} | Channels: "
              + ", ".join(f"{k}={v}" for k, v in result["frames"]["by_channel"].items()),
              "Channel-1 message coverage: " + ("complete for this file" if coverage["complete"]
                                               else "PARTIAL - counts are decoded observations only"),
              f"Decoded messages: {coverage['decoded_messages']} | Fully decoded message frames: "
              f"{coverage['fully_decoded_frames']}/{coverage['channel_1_frames']}",
              "Event summary (decoded observations):"]
    event = result["events"]
    lines += [f"  Kills: {event['kill_events']} | Deaths: {event['death_events']} "
              f"| Suicides: {event['suicides']}",
              f"  Damage messages: {event['damage_events']} | Incoming hit damage: "
              f"{event['incoming_hit_damage']} (not health loss)",
              f"  Reloads: {event['reloads']} | Shot-effect messages: {event['shot_effects']}",
              "Message counts:"]
    lines += [f"  {name}: {count}" for name, count in result["message_counts"].items()]
    lines.append("Final digest/signature: " + ("present, authentication not verified"
                 if result["final_record"]["present"] else "absent"))
    lines += [f"Note: {note}" for note in result["notes"]]
    for issue in coverage["issue_examples"][:3]:
        lines.append(f"  Unsupported: frame {issue['frame']}, payload byte "
                     f"{issue['payload_offset']}, {issue['name']} ({issue['message_id']})")
    return "\n".join(lines)


def positive_int(text: str) -> int:
    try:
        number = int(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("replay", type=Path, help="gzip-compressed AssaultCube .dmo file")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--strict", action="store_true", help="fail on unsupported channel-1 messages")
    parser.add_argument("--max-uncompressed-mib", type=positive_int, default=256)
    parser.add_argument("--max-payload-mib", type=positive_int, default=16)
    args = parser.parse_args(argv)
    try:
        result = parse_demo(args.replay, strict=args.strict,
                            limits=Limits(max_uncompressed_bytes=args.max_uncompressed_mib * MIB,
                                          max_payload_bytes=args.max_payload_mib * MIB))
    except (ParseError, ValueError) as exc:
        code = 3 if isinstance(exc, UnsupportedMessage) else 2
        if args.json:
            print(json.dumps({"error": str(exc), "exit_code": code}, ensure_ascii=True))
        else:
            print(f"error: {printable(exc)}", file=sys.stderr)
        return code
    print(json.dumps(result, indent=2, ensure_ascii=True) if args.json else format_summary(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
