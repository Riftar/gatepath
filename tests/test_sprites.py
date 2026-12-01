import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
import zlib

from tools.build_sprites import build


WWW = Path(__file__).resolve().parents[1] / "www"


class SpriteTests(unittest.TestCase):
    def test_artwork_and_mappings_regenerate_byte_for_byte(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            build(output)
            for name in ("sprites.png", "sprites.css", "sprites.json"):
                self.assertEqual((output / name).read_bytes(), (WWW / name).read_bytes(), name)

    def test_frames_are_aligned_and_object_backgrounds_are_transparent(self):
        manifest = json.loads((WWW / "sprites.json").read_text())
        data = (WWW / "sprites.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (128, 96))
        self.assertEqual((width, height), (manifest["width"], manifest["height"]))
        self.assertEqual(data[24:26], b"\x08\x06")

        chunks = []
        offset = 8
        while offset < len(data):
            length, kind = struct.unpack(">I4s", data[offset:offset + 8])
            if kind == b"IDAT":
                chunks.append(data[offset + 8:offset + 8 + length])
            offset += 12 + length
        scanlines = zlib.decompress(b"".join(chunks))
        stride = width * 4 + 1
        self.assertEqual(len(scanlines), stride * height)
        self.assertEqual(set(scanlines[::stride]), {0})

        frames = manifest["frames"]
        size = manifest["tile_size"]
        self.assertEqual(size, 32)
        self.assertEqual({(frame["x"], frame["y"]) for frame in frames.values()},
                         {(x, y) for y in range(0, height, size) for x in range(0, width, size)})
        for name, frame in frames.items():
            self.assertEqual((frame["width"], frame["height"]), (size, size))
            alpha = {
                scanlines[y * stride + 1 + x * 4 + 3]
                for y in range(frame["y"], frame["y"] + size)
                for x in range(frame["x"], frame["x"] + size)
            }
            self.assertEqual(alpha, {255} if name in ("floor", "wall") else {0, 255}, name)
