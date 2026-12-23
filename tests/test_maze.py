import gzip
import tempfile
import unittest
from pathlib import Path

from showcase import maze
from showcase.maze_reader import read_map


class MazeTests(unittest.TestCase):
    def test_open_and_closed_doorway_are_both_playable(self):
        direct = maze.find_route(maze.sample())
        alternate = maze.find_route(maze.sample(closed=True))
        self.assertIn(maze.DOOR, direct)
        self.assertNotIn(maze.DOOR, alternate)
        self.assertIn((5, 3), alternate)
        self.assertEqual((len(direct), len(alternate)), (10, 16))

    def test_new_drawing_round_trip_checks_every_cell(self):
        walls = {(6, row) for row in range(maze.SIZE) if row not in (1, 7)}
        walls.update({(9, 2), (9, 3), (9, 4), (8, 4), (1, 8)})
        with tempfile.TemporaryDirectory() as temp:
            result = maze.build_map("ese_unseen", walls, Path(temp))
            width, _, terrain = read_map(result.map_path)
            self.assertEqual(width, 64)
            self.assertEqual(len(terrain), 4096)
            for world_y in range(width):
                for world_x in range(width):
                    x, y = (world_x - 8) // 4, (world_y - 8) // 4
                    self.assertEqual(
                        terrain[world_y * width + world_x].solid,
                        not (0 <= x < 12 and 0 <= y < 12) or (x, y) in walls,
                        (world_x, world_y),
                    )

    def test_trace_finds_the_source_of_repeated_records(self):
        with tempfile.TemporaryDirectory() as temp:
            for closed, tag in ((False, "04"), (True, "00")):
                result = maze.build_map(f"ese_trace_{closed}".lower(), maze.sample(closed), Path(temp))
                trace = maze.describe_square(result.map_path, maze.DOOR)
                self.assertIn("x=28–31, y=32–35", trace)
                self.assertIn("bytes FF", trace)
                self.assertIn(f"first byte {tag}", trace)

    def test_rejects_bad_path_and_duplicate_maps(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            with self.assertRaisesRegex(ValueError, "Restore a path"):
                maze.build_map("ese_blocked", {(5, y) for y in range(12)}, directory)
            with self.assertRaisesRegex(ValueError, "protected"):
                maze.build_map("ese_bad", {maze.START}, directory)
            first = maze.build_map("ese_once", set(), directory)
            original = first.map_path.read_bytes()
            with self.assertRaises(FileExistsError):
                maze.build_map("ese_once", {(5, 4)}, directory)
            self.assertEqual(first.map_path.read_bytes(), original)

    def test_reader_rejects_truncation_inside_terrain(self):
        with tempfile.TemporaryDirectory() as temp:
            result = maze.build_map("ese_damaged", set(), Path(temp))
            data = gzip.decompress(result.map_path.read_bytes())
            result.map_path.write_bytes(gzip.compress(data[:-1]))
            with self.assertRaises(ValueError):
                read_map(result.map_path)


if __name__ == "__main__":
    unittest.main()
