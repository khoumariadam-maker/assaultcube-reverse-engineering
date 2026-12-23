"""Write a fictional offline AssaultCube replay of players forming 'M2'."""

import gzip
import math
import struct
from pathlib import Path

from make_sample_demo import ints, string

PROJECT = Path(__file__).resolve().parents[1]
GAME = PROJECT / "AssaultCube 1.3.0.2"
DEMO = GAME / "demos" / "ese_choreography.dmo"
GLYPHS = (
    "#...#  ###.",
    "##.##  ...#",
    "#.#.#  .##.",
    "#...#  #...",
    "#...#  ####",
)
TARGETS = tuple(
    (42.0 + 3.15 * col, 68.0 - 3.15 * row)
    for row, line in enumerate(GLYPHS)
    for col, symbol in enumerate(line) if symbol == "#"
)
COUNT = len(TARGETS)
FRAME = struct.Struct("<iii")
LAST_MS = 24_000
STEP_MS = 100


def packed_coordinate(value):
    """The simple position packet uses unsigned coordinates in 1/16 map units."""
    raw = round(value * 16)
    if not 0 <= raw < 16_384:
        raise ValueError("Coordinate outside this demo's two-byte encoding")
    if raw < 128:
        return bytes((raw,))
    return bytes((0x80 | (raw & 127), raw >> 7))


def position_message(client, x, y, yaw):
    flags = 4 | (1 << 7)  # No movement keys and on the floor.
    orientation = (yaw << 19) | (128 << 11) | flags
    return ints(5, client) + packed_coordinate(x) + packed_coordinate(y) + b"\0" + struct.pack("<I", orientation)


def introduction():
    body = ints(3, COUNT, 42) + string("ac_douze") + ints(2, 0, 40, 1)
    body += ints(39, 0, LAST_MS, 60, -1)
    for client in range(COUNT):
        body += ints(4, client) + string(f"Marker-{client + 1:02d}")
        body += ints(0, 0, 0 if client % 2 == 0 else 1, 20, 0, 90, 40, 0)
    body += ints(37)
    for client in range(COUNT):
        body += ints(client, 0, 0, 6, 6, 0, 0, 0, 100, 0, 0, *([0] * 18))
    return body + ints(-1)


def positions_at(ms):
    blend = min(1, max(0, (ms - 2200) / 6200))
    blend = blend * blend * (3 - 2 * blend)
    for client, (end_x, end_y) in enumerate(TARGETS):
        angle = 2 * math.pi * client / COUNT
        start_x, start_y = 58 + 16 * math.cos(angle), 61 + 9 * math.sin(angle)
        x = start_x + blend * (end_x - start_x)
        y = start_y + blend * (end_y - start_y)
        yield x, y, (round(math.degrees(angle) / 360 * 1024) % 1024)


def assemble():
    description = b"[FICTIONAL REPLAY] M2 choreography / Khoumari Adam"
    header = struct.pack("<16sii80s322s2x", b"ASSAULTCUBE_DEMO", 2, 1300,
                         description, b"Synthetic markers")
    intro = introduction()
    chunks = [header, FRAME.pack(0, 1, len(intro)), intro]
    for ms in range(0, LAST_MS + 1, STEP_MS):
        body = b"".join(position_message(client, x, y, yaw)
                        for client, (x, y, yaw) in enumerate(positions_at(ms)))
        chunks.extend((FRAME.pack(ms, 0, len(body)), body))
    return gzip.compress(b"".join(chunks), mtime=0)


if __name__ == "__main__":
    DEMO.parent.mkdir(parents=True, exist_ok=True)
    replay = assemble()
    try:
        with DEMO.open("xb") as stream:
            stream.write(replay)
    except FileExistsError:
        if gzip.decompress(DEMO.read_bytes()) != gzip.decompress(replay):
            raise SystemExit("Remove or rename the existing generated demo before rebuilding.")
    print(f"{COUNT} scripted players, {LAST_MS / 1000:g} seconds. Fictional replay: {DEMO}")
