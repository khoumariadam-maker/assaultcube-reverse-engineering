#!/usr/bin/env python3
"""Generate a SYNTHETIC classroom fixture, not a captured/playable game.

It exercises the verified file framing and selected S2C messages. Its digest
and signature are dummy zero bytes. It imports no parser code, providing a
separate construction of the on-disk format for demonstration and tests.
"""

import argparse
import gzip
import io
from pathlib import Path
import struct


def integer(value: int) -> bytes:
    if -126 <= value <= 127:
        return bytes([value & 255])
    if -32768 <= value <= 32767:
        return b"\x80" + struct.pack("<h", value)
    return b"\x81" + struct.pack("<i", value)


def ints(*values: int) -> bytes:
    return b"".join(integer(value) for value in values)


def string(value: str) -> bytes:
    # This fixture uses ASCII, for which each character is one getint byte.
    return value.encode("ascii") + b"\0"


def frame(milliseconds: int, payload: bytes) -> bytes:
    return struct.pack("<iii", milliseconds, 1, len(payload)) + payload


def build_demo() -> bytes:
    header = bytearray(428)
    header[:16] = b"ASSAULTCUBE_DEMO"
    struct.pack_into("<ii", header, 16, 2, 1300)
    description = b"[SYNTHETIC FIXTURE] DM / ac_desert / classroom example"
    player_list = b"Student_A Student_B"
    header[24:24 + len(description)] = description
    header[104:104 + len(player_list)] = player_list

    welcome = ints(3, 2, 42) + string("ac_desert") + ints(2, 0, 7, 12345)
    welcome += ints(39, 0, 120000, 60, -1, 37)  # TIMEUP, ITEMLIST, RESUME.
    for cn in (0, 1):
        state = [0, 1, 6, 6, 0, 0, 0, 100, 100, 0]
        ammo = [0] * 9
        magazine = [0] * 9
        ammo[6], magazine[6] = 60, 20
        welcome += ints(cn, *state, *ammo, *magazine)
    welcome += ints(-1)
    for cn, name in ((0, "Student_A"), (1, "Student_B")):
        welcome += ints(4, cn) + string(name) + ints(0, 0, cn, 20, 0, 90, 40, 0)
    welcome += ints(77, 0, 94, 0, 11) + string("Synthetic classroom example")

    shot_a = ints(30, 0, 6, 160, 320, 480, 28, 1, 0, 6, 22, 91, 87)
    kill_a_reload = ints(26, 1, 0, 1, 6, 24, 0, 6)
    nested_b = ints(30, 1, 4, 160, 320, 480,
                    28, 0, 1, 4, 16, 94, 90, 26, 0, 1, 1, 4)
    assert len(nested_b) < 128  # One-byte putuint for this CLIENT length.
    client_b = ints(89, 1) + bytes([len(nested_b)]) + nested_b
    suicide = ints(26, 1, 1, 0, 7)
    end_clock = ints(39, 120000, 120000)
    decompressed = bytes(header) + b"".join([
        frame(0, welcome), frame(1000, shot_a), frame(2000, kill_a_reload),
        frame(5000, client_b), frame(60000, suicide), frame(120000, end_clock),
    ])
    decompressed += struct.pack("<iii", -1, -1, 88) + bytes(88)
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as output:
        output.write(decompressed)
    return buffer.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).with_name("synthetic_match.dmo"))
    parser.add_argument("--force", action="store_true", help="replace an existing output file")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("wb" if args.force else "xb") as output:
        output.write(build_demo())
    print(f"Created SYNTHETIC fixture: {args.output}")
    print("Expected: ac_desert / Deathmatch / 02:00.000 / 2 kills / 1 suicide")
    print("Dummy digest/signature; this is not a recorded or gameplay-validated match.")


if __name__ == "__main__":
    main()
