"""Draw a maze and open it locally in AssaultCube."""

import argparse
import gzip
import json
import re
import struct
import subprocess
import time
from collections import deque
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

from .maze_reader import read_map

PROJECT = Path(__file__).resolve().parents[1]
GAME = PROJECT / "AssaultCube 1.3.0.2"
GAME_MAPS = GAME / "packages" / "maps"
PROFILE = PROJECT / "showcase" / "profile"
SIZE = 12
SCALE = 4
FACTOR = 6
WIDTH = 1 << FACTOR
MARGIN = (WIDTH - SIZE * SCALE) // 2
START = (1, 6)
GOAL = (10, 6)
DOOR = (5, 6)
PROTECTED = {START, GOAL}
HEADER_SIZE = 980
SOLID_RECORD = bytes((0, 1, 0))
FLOOR_RECORD = bytes((4, 0, 12, 1, 40, 27, 0, 1, 0))
GOAL_RECORD = bytes((4, 0, 12, 1, 66, 27, 0, 1, 0))


@dataclass(frozen=True)
class Build:
    name: str
    map_path: Path
    drawing_path: Path
    milliseconds: float


def sample(closed: bool = False) -> set[tuple[int, int]]:
    gaps = {3} if closed else {3, 6}
    return {(5, row) for row in range(SIZE) if row not in gaps}


def label(cell: tuple[int, int]) -> str:
    x, y = cell
    return f"{chr(65 + x)}{y + 1}"


def find_route(walls: set[tuple[int, int]]) -> tuple[tuple[int, int], ...]:
    previous = explore_grid(walls)
    if GOAL not in previous:
        return ()
    path = [GOAL]
    while previous[path[-1]] is not None:
        path.append(previous[path[-1]])
    return tuple(reversed(path))


def explore_grid(walls: set[tuple[int, int]]) -> dict[tuple[int, int], tuple[int, int] | None]:
    previous = {START: None}
    queue = deque([START])
    while queue:
        current = queue.popleft()
        x, y = current
        for cell in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1)):
            nx, ny = cell
            if 0 <= nx < SIZE and 0 <= ny < SIZE and cell not in walls and cell not in previous:
                previous[cell] = current
                queue.append(cell)
    return previous


def world_bounds(cell: tuple[int, int]) -> tuple[int, int]:
    return MARGIN + cell[0] * SCALE, MARGIN + cell[1] * SCALE


def terrain_grid(walls: set[tuple[int, int]]) -> tuple[bytes, ...]:
    cells = [SOLID_RECORD] * (WIDTH * WIDTH)
    for y in range(SIZE):
        for x in range(SIZE):
            record = SOLID_RECORD if (x, y) in walls else GOAL_RECORD if (x, y) == GOAL else FLOOR_RECORD
            lo_x, lo_y = world_bounds((x, y))
            for dy in range(SCALE):
                base = (lo_y + dy) * WIDTH + lo_x
                cells[base:base + SCALE] = [record] * SCALE
    return tuple(cells)


def encode_terrain(cells: tuple[bytes, ...]) -> bytes:
    data = bytearray()
    for record, run in groupby(cells):
        data.extend(record)
        remaining = sum(1 for _ in run) - 1
        while remaining:
            count = min(remaining, 255)
            data.extend((255, count))
            remaining -= count
    return bytes(data)


def map_entities(walls: set[tuple[int, int]]) -> tuple[bytes, ...]:
    entity = struct.Struct("<hhhhBBBBhbB")
    x, y = world_bounds(START)
    # Use one start for each team plus one free-for-all start. All face east.
    starts = [
        entity.pack(x + 2, y + 2, 6, 900, 2, team, 0, 0, 0, 0, 0)
        for team in (0, 1, 100)
    ]
    lights = []
    for gx, gy in ((1, 1), START, (1, 10), (4, 3), (7, 3), (9, 1), GOAL, (9, 10)):
        if (gx, gy) not in walls:
            x, y = world_bounds((gx, gy))
            rgb = (120, 190, 255) if (gx, gy) == GOAL else (230, 212, 175)
            lights.append(entity.pack(x + 2, y + 2, 10, 20, 1, *rgb, 0, 0, 0))
    return (*starts, *lights)


def build_map(name: str, walls: set[tuple[int, int]], directory: Path = GAME_MAPS) -> Build:
    started = time.perf_counter()
    if not re.fullmatch(r"ese_[a-z0-9_]{1,21}", name):
        raise ValueError("Use an ese_ map name followed by 1–21 lowercase letters, digits, or underscores.")
    if walls & PROTECTED or any(not (0 <= x < SIZE and 0 <= y < SIZE) for x, y in walls):
        raise ValueError("Walls must be inside the drawing and outside the protected start and destination.")
    if not find_route(walls):
        raise ValueError("Restore a path between Start B7 and Finish K7 before building.")
    map_path = directory / f"{name}.cgz"
    drawing_path = directory / f"{name}.json"
    if map_path.exists() or drawing_path.exists():
        raise FileExistsError(f"Build name {name} already exists. Use a fresh name.")
    entities = map_entities(walls)
    header = bytearray(HEADER_SIZE)
    struct.pack_into("<4s4i", header, 0, b"ACMP", 10, HEADER_SIZE, FACTOR, len(entities))
    title = b"Draw a maze - Khoumari Adam, M2 ESE"
    header[20:20 + len(title)] = title
    header[148:916] = bytes(range(256)) * 3
    struct.pack_into("<i4B4i", header, 916, -100000, 25, 76, 102, 178, 1, 100, 0, 0)
    data = bytes(header) + b"".join(entities) + encode_terrain(terrain_grid(walls))
    directory.mkdir(parents=True, exist_ok=True)
    with map_path.open("xb") as output:
        output.write(gzip.compress(data, mtime=0))
    try:
        width, _, cells = read_map(map_path)
        # Read every cell back, including the border, through the independent reader.
        expected_solids = tuple(
            not (MARGIN <= x < WIDTH - MARGIN and MARGIN <= y < WIDTH - MARGIN)
            or ((x - MARGIN) // SCALE, (y - MARGIN) // SCALE) in walls
            for y in range(WIDTH) for x in range(WIDTH)
        )
        if width != WIDTH or tuple(cell.solid for cell in cells) != expected_solids:
            raise ValueError("Round-trip check did not reconstruct the drawing.")
        with drawing_path.open("x", encoding="utf-8") as output:
            json.dump({"map": name, "rows": [
                "".join("#" if (x, y) in walls else "." for x in range(SIZE))
                for y in range(SIZE)
            ]}, output, indent=2)
    except (OSError, ValueError):
        map_path.unlink()
        raise
    return Build(name, map_path, drawing_path, (time.perf_counter() - started) * 1000)


def describe_square(path: Path, square: tuple[int, int]) -> str:
    width, data, cells = read_map(path)
    if width != WIDTH or any(not 0 <= value < SIZE for value in square):
        raise ValueError("Select one of the 12 × 12 drawing squares in a generated 64 × 64 map.")
    x, y = world_bounds(square)
    # Use the center cell but check that all sixteen cells encode the same state.
    region = [cells[(y + dy) * width + x + dx] for dy in range(SCALE) for dx in range(SCALE)]
    center = cells[(y + 2) * width + x + 2]
    if any(cell.solid != center.solid for cell in region):
        raise ValueError("This file does not contain a uniform drawing square here.")
    repeated = center.record_offset != center.source_offset
    record = center.record.hex(" ").upper()
    source = data[center.source_offset]
    explanation = (
        f"{record} tells the game to repeat the preceding cell {center.record[1]} times."
        if repeated else f"The first byte {source:02X} tells the game which kind of cell to read."
    )
    return (
        f"{label(square)} · {'Solid wall' if center.solid else 'Open floor'}\n"
        f"Drawing square covers x={x}–{x + 3}, y={y}–{y + 3}.\n"
        f"Center cell ({x + 2}, {y + 2}): bytes {record} at offset {center.record_offset:,}.\n"
        f"{explanation}\n"
        f"Source cell at offset {center.source_offset:,}: "
        f"first byte {source:02X} ({'solid' if center.solid else 'open'}).\n"
        "Offsets count from the start of the decompressed file."
    )


def launch_level(name: str) -> subprocess.Popen:
    if not re.fullmatch(r"ese_[a-z0-9_]{1,21}", name):
        raise ValueError("Launch requires a generated ese_ map name.")
    PROFILE.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen([
        str(GAME / "bin_win32" / "ac_client.exe"), f"--home={PROFILE}",
        "-m127.0.0.1", "-t0", "-w960", "-h540", f"--loadmap={name}",
        f"-eautodownload 0; sleep 2500 [closemenu (curmenu); loadmap {name}] 1",
    ], cwd=GAME)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", choices=("open", "closed"), help="build a rehearsal map without opening the editor")
    parser.add_argument("--name", help="unique ese_ map name for a sample")
    parser.add_argument("--launch", action="store_true", help="open the built sample in the game")
    args = parser.parse_args()
    if args.sample:
        try:
            level = build_map(args.name or f"ese_maze_{args.sample}", sample(args.sample == "closed"))
            print(f"Built {level.name} in {level.milliseconds:.1f} ms")
            print(describe_square(level.map_path, DOOR))
            if args.launch:
                launch_level(level.name)
        except (OSError, ValueError) as error:
            parser.exit(1, f"{error}\n")
    else:
        from .maze_ui import run
        run()


if __name__ == "__main__":
    main()
