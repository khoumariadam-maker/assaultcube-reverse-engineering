"""Read terrain records from an ACMP version 10 file for classroom inspection."""

import gzip
import struct
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Cell:
    solid: bool
    source_offset: int
    record_offset: int
    record: bytes


def read_map(path: Path) -> tuple[int, bytes, tuple[Cell, ...]]:
    """Return world width, decompressed bytes, and row-major terrain cells."""
    data = gzip.decompress(path.read_bytes())
    if len(data) < 980:
        raise ValueError("The map header is incomplete.")
    magic, version, header_size, factor, entity_count = struct.unpack_from("<4s4I", data)
    if (magic, version) != (b"ACMP", 10) or not 6 <= factor <= 11:
        raise ValueError("Expected an AssaultCube version 10 map.")
    if not 980 <= header_size <= len(data) or entity_count > 65535:
        raise ValueError("The map's header or entity count is invalid.")
    cursor = header_size + 16 * entity_count
    width = 1 << factor
    target = width * width
    cells = []
    last = None
    while cursor < len(data) and len(cells) < target:
        kind = data[cursor]
        if kind == 255:
            if last is None or cursor + 2 > len(data):
                raise ValueError("A repeat must follow a complete cell record.")
            count = data[cursor + 1]
            if count == 0 or len(cells) + count > target:
                raise ValueError("A repeat has an invalid cell count.")
            repeated = Cell(last.solid, last.source_offset, cursor, data[cursor:cursor + 2])
            cells.extend([repeated] * count)
            cursor += 2
            continue
        if kind == 0:
            length = 3
        elif kind in (1, 2, 3, 4, 253):
            length = 9
        else:
            raise ValueError(f"Unknown cell type {kind} at offset {cursor}.")
        if cursor + length > len(data):
            raise ValueError("The map ends inside a cell record.")
        last = Cell(kind in (0, 253), cursor, cursor, data[cursor:cursor + length])
        cells.append(last)
        cursor += length
    if len(cells) != target or cursor != len(data):
        raise ValueError("The terrain does not fill the declared grid exactly.")
    return width, data, tuple(cells)
