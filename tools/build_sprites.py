"""Build Gatepath's original pixel-art atlas using the Python standard library."""

import argparse
import json
from pathlib import Path
import struct
import zlib


SIZE = 32
COLUMNS = 4
ROOT = Path(__file__).resolve().parents[1]
INK = "0a1119"


class Sprite:
    def __init__(self, width=SIZE, height=SIZE):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 4)

    def rect(self, x, y, width, height, color):
        row = (bytes.fromhex(color) + b"\xff") * width
        for dy in range(y, y + height):
            offset = (dy * self.width + x) * 4
            self.pixels[offset:offset + len(row)] = row

    def layers(self, *rectangles):
        for rectangle in rectangles:
            self.rect(*rectangle)

    def blit(self, image, x, y):
        for dy in range(image.height):
            source = dy * image.width * 4
            target = ((y + dy) * self.width + x) * 4
            length = image.width * 4
            self.pixels[target:target + length] = image.pixels[source:source + length]

    def mirror(self):
        flipped = Sprite(self.width, self.height)
        for y in range(self.height):
            for x in range(self.width):
                source = (y * self.width + x) * 4
                target = (y * self.width + self.width - x - 1) * 4
                flipped.pixels[target:target + 4] = self.pixels[source:source + 4]
        return flipped


def floor():
    sprite = Sprite()
    sprite.layers(
        (0, 0, 32, 32, "263641"),
        (1, 1, 30, 30, "314651"),
        (2, 2, 28, 1, "465d62"),
        (2, 3, 1, 26, "3b5159"),
        (3, 29, 27, 1, "21343f"),
        (29, 4, 1, 25, "293c47"),
        (6, 7, 7, 1, "3a5057"),
        (6, 8, 2, 1, "3a5057"),
        (20, 20, 5, 1, "3a5057"),
        (23, 21, 2, 1, "3a5057"),
        (8, 24, 2, 1, "293d48"),
        (16, 12, 3, 1, "3a5057"),
        (13, 13, 4, 1, "2b404c"),
        (11, 16, 1, 1, "243742"),
        (25, 10, 1, 1, "263b45"),
    )
    return sprite


def wall():
    sprite = Sprite()
    sprite.rect(0, 0, 32, 32, "0e1822")
    bricks = ((1, 1, 18, 9), (21, 1, 10, 9), (0, 12, 10, 9),
              (12, 12, 20, 9), (1, 23, 19, 8), (22, 23, 9, 8))
    for x, y, width, height in bricks:
        sprite.layers(
            (x, y, width, height, "192831"),
            (x + 1, y + 1, width - 2, 1, "233540"),
            (x + 1, y + 2, 1, height - 3, "1e2e38"),
            (x + 1, y + height - 2, width - 2, 1, "14212b"),
        )
    sprite.layers(
        (4, 5, 3, 1, "23313a"), (15, 7, 3, 1, "13232b"),
        (25, 5, 2, 1, "23313a"), (22, 16, 5, 1, "23313a"),
        (5, 17, 3, 1, "13232b"), (10, 26, 6, 1, "23313a"),
        (26, 27, 3, 1, "13232b"),
    )
    return sprite


def start():
    sprite = Sprite()
    sprite.layers(
        (7, 12, 18, 8, "192934"), (10, 9, 12, 14, "192934"),
        (10, 11, 12, 1, "658493"), (10, 20, 12, 1, "658493"),
        (8, 13, 1, 6, "658493"), (23, 13, 1, 6, "658493"),
        (9, 12, 1, 1, "658493"), (22, 12, 1, 1, "658493"),
        (9, 19, 1, 1, "658493"), (22, 19, 1, 1, "658493"),
        (13, 14, 6, 4, "314956"), (15, 15, 2, 2, "9bb1ba"),
    )
    return sprite


def exit_frame():
    sprite = Sprite()
    sprite.layers(
        (5, 9, 22, 18, INK), (8, 5, 16, 22, INK), (11, 3, 10, 23, INK),
        (7, 10, 18, 15, "444160"), (10, 7, 12, 18, "565177"),
        (12, 5, 8, 3, "a799ce"), (9, 8, 14, 2, "a799ce"),
        (8, 10, 3, 14, "b2a3d3"), (21, 10, 3, 14, "8874b3"),
        (11, 11, 10, 12, "28283e"), (13, 9, 6, 2, "2c2b44"),
        (12, 22, 8, 2, "7865a9"), (6, 25, 20, 2, "777192"),
        (9, 27, 14, 1, "35324c"), (14, 14, 4, 6, "bdafde"),
        (13, 15, 6, 4, "bdafde"), (15, 15, 2, 4, "eee6ff"),
    )
    return sprite


def switch(on=False):
    sprite = Sprite()
    edge, light, plate = ("28796b", "a7e6be", "77c9a8") if on else ("80532d", "ffe5a1", "edbf72")
    sprite.layers(
        (4, 8, 24, 18, INK), (7, 5, 18, 24, INK),
        (6, 9, 20, 15, edge), (8, 7, 16, 19, edge),
        (8, 9, 16, 14, plate), (10, 7, 12, 2, light),
        (8, 9, 1, 13, light), (23, 9, 1, 13, edge), (9, 23, 14, 2, edge),
        (10, 10, 12, 12, light), (11, 11, 10, 10, plate),
        (8, 8, 2, 2, "344247"), (22, 8, 2, 2, "344247"),
        (8, 22, 2, 2, "344247"), (22, 22, 2, 2, "344247"),
    )
    if on:
        sprite.layers((9, 11, 14, 10, "75c6a6"), (12, 15, 3, 2, "edffdb"),
                      (14, 17, 3, 2, "edffdb"), (16, 15, 3, 2, "edffdb"),
                      (18, 13, 3, 2, "edffdb"))
    return sprite


def gate(opened=False):
    sprite = Sprite()
    metal, face, shine = ("2b625e", "6caca0", "bbedd0") if opened else ("704a35", "c38d56", "f4ce8a")
    sprite.layers(
        (4, 2, 7, 28, INK), (21, 2, 7, 28, INK),
        (5, 3, 5, 26, metal), (22, 3, 5, 26, metal),
        (6, 4, 3, 24, face), (23, 4, 3, 24, face),
        (6, 5, 1, 22, shine), (24, 5, 1, 22, shine),
        (5, 3, 5, 4, face), (22, 3, 5, 4, face),
        (5, 25, 5, 4, face), (22, 25, 5, 4, face),
        (7, 4, 1, 1, shine), (24, 4, 1, 1, shine),
    )
    if opened:
        sprite.layers((10, 4, 2, 4, face), (20, 4, 2, 4, face),
                      (10, 24, 2, 4, face), (20, 24, 2, 4, face))
    else:
        sprite.layers(
            (10, 7, 12, 18, "805432"), (11, 9, 1, 14, shine),
            (15, 8, 2, 16, face), (20, 8, 1, 15, face),
            (9, 10, 14, 3, metal), (9, 20, 14, 3, metal),
            (10, 11, 12, 1, shine), (10, 20, 12, 1, face),
            (10, 13, 12, 7, face), (12, 13, 8, 7, shine),
        )
    return sprite


def explorer(direction):
    if direction == "west":
        return explorer("east").mirror()
    sprite = Sprite()
    sprite.layers(
        (7, 25, 18, 3, "1b2d39"),
        (8, 18, 16, 7, INK), (6, 19, 4, 5, INK), (22, 19, 4, 5, INK),
        (9, 23, 6, 6, INK), (17, 23, 6, 6, INK),
        (10, 25, 4, 2, "78909a"), (18, 25, 4, 2, "78909a"),
        (10, 27, 4, 1, "243e4b"), (18, 27, 4, 1, "243e4b"),
        (9, 18, 14, 6, "386874"), (10, 19, 12, 3, "63b5ac"),
        (7, 20, 3, 3, "81cbc0"), (22, 20, 3, 3, "81cbc0"),
        (10, 23, 12, 2, "1f414b"),
        (7, 7, 18, 11, INK), (9, 5, 14, 15, INK), (12, 3, 8, 16, INK),
        (9, 8, 14, 9, "457e86"), (10, 6, 12, 12, "86d3c5"),
        (12, 5, 8, 2, "bdeedd"), (10, 7, 2, 8, "a9e8d4"),
        (22, 8, 1, 8, "3f8290"), (12, 17, 8, 2, "4a9698"),
    )
    if direction == "south":
        sprite.layers(
            (10, 10, 12, 6, "13303c"), (12, 9, 8, 1, "3d6973"),
            (12, 12, 2, 2, "e5f8e5"), (18, 12, 2, 2, "e5f8e5"),
            (12, 15, 8, 1, "477680"), (14, 20, 4, 2, "edbd74"),
        )
    elif direction == "north":
        sprite.layers(
            (13, 8, 6, 7, "63ada8"), (14, 8, 4, 1, "d1f2de"),
            (12, 18, 8, 6, "233d4c"), (13, 19, 6, 4, "497585"),
            (14, 19, 4, 1, "edbd74"),
        )
    else:
        sprite.layers(
            (15, 9, 8, 6, "14323d"), (22, 10, 2, 4, "14323d"),
            (20, 11, 3, 2, "e1f9e5"), (16, 14, 6, 1, "5a8991"),
            (9, 11, 4, 4, "457e86"), (10, 12, 2, 2, "d1f2de"),
            (10, 19, 3, 4, "edbd74"), (16, 20, 5, 2, "a6d9be"),
        )
    return sprite


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(sprite):
    header = struct.pack(">2I5B", sprite.width, sprite.height, 8, 6, 0, 0, 0)
    stride = sprite.width * 4
    rows = b"".join(b"\x00" + sprite.pixels[i:i + stride]
                    for i in range(0, len(sprite.pixels), stride))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def build(output):
    tiles = [
        ("floor", floor()), ("wall", wall()), ("start", start()), ("exit", exit_frame()),
        ("switch", switch()), ("activated", switch(on=True)), ("gate", gate()), ("opened", gate(opened=True)),
        *[(f"player-{direction}", explorer(direction)) for direction in ("north", "east", "south", "west")],
    ]
    rows = (len(tiles) + COLUMNS - 1) // COLUMNS
    atlas = Sprite(COLUMNS * SIZE, rows * SIZE)
    frames = {}
    css = [
        "/* Generated by tools/build_sprites.py. */",
        ":root {",
        '  --atlas-image: url("/sprites.png");',
        f"  --atlas-size: {COLUMNS * 100}% {rows * 100}%;",
    ]
    for index, (name, tile) in enumerate(tiles):
        row, column = divmod(index, COLUMNS)
        x, y = column * SIZE, row * SIZE
        atlas.blit(tile, x, y)
        frames[name] = {"x": x, "y": y, "width": SIZE, "height": SIZE}
        css.append(f"  --atlas-{name}: {column * 100 / (COLUMNS - 1):.8g}% {row * 100 / (rows - 1):.8g}%;")
    css.append("}")
    for name, _ in tiles[2:]:
        css.append(f'[data-sprite="{name}"] {{ --object-sprite: var(--atlas-{name}); }}')
    manifest = {
        "image": "sprites.png", "tile_size": SIZE, "width": atlas.width, "height": atlas.height,
        "frames": frames,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "sprites.png").write_bytes(png(atlas))
    (output / "sprites.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (output / "sprites.css").write_text("\n".join(css) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "www")
    build(parser.parse_args().output)
