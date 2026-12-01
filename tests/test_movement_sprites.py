import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.build_movement_sprites import DIRECTIONS, build, pose
from tools.build_sprites import SIZE, explorer


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "movement"


class MovementSpriteTests(unittest.TestCase):
    def test_atlas_and_manifest_are_reproducible(self):
        with TemporaryDirectory() as directory:
            build(Path(directory))
            for name in ("explorer-movement.png", "explorer-movement.json"):
                self.assertEqual((Path(directory) / name).read_bytes(),
                                 (ASSETS / name).read_bytes(), name)

    def test_each_direction_has_aligned_distinct_frames_and_timings(self):
        manifest = json.loads((ASSETS / "explorer-movement.json").read_text())
        self.assertEqual(manifest["pivot"], {"x": 16, "y": 16})
        self.assertEqual((manifest["width"], manifest["height"]), (224, 128))
        self.assertEqual(len(manifest["frames"]), 28)
        for row, direction in enumerate(DIRECTIONS):
            column = 0
            for clip, durations, loop, next_clip in (
                ("idle", [None], False, None),
                ("walk", [100, 80, 100, 80], True, None),
                ("blocked", [60, 100], False, "idle"),
            ):
                with self.subTest(direction=direction, clip=clip):
                    animation = manifest["animations"][direction][clip]
                    self.assertEqual(animation["loop"], loop)
                    self.assertEqual(animation["next"], next_clip)
                    self.assertEqual([frame["duration_ms"] for frame in animation["frames"]],
                                     durations)
                    rendered = []
                    for phase, frame in enumerate(animation["frames"]):
                        self.assertEqual(manifest["frames"][frame["frame"]],
                                         {"x": column * SIZE, "y": row * SIZE,
                                          "width": SIZE, "height": SIZE})
                        column += 1
                        pixels = pose(direction, clip, phase).pixels
                        self.assertEqual(len(pixels), SIZE * SIZE * 4)
                        self.assertEqual(set(pixels[3::4]), {0, 255})
                        rendered.append(bytes(pixels))
                    self.assertEqual(len(set(rendered)), len(durations))
                    if clip == "idle":
                        self.assertEqual(rendered[0], explorer(direction).pixels)
