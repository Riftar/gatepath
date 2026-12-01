"""Build the explorer's directional movement atlas with the standard library."""

import argparse
import json
from pathlib import Path

if __package__:
    from .build_sprites import INK, ROOT, SIZE, Sprite, explorer, png
else:
    from build_sprites import INK, ROOT, SIZE, Sprite, explorer, png


DIRECTIONS = ("north", "east", "south", "west")
CLIPS = {
    "idle": ((None,), False),
    "walk": ((100, 80, 100, 80), True),
    "blocked": ((60, 100), False),
}


def copy_opaque(source, target, *, start, stop, dx=0, dy=0):
    for y in range(start, stop):
        for x in range(SIZE):
            source_offset = (y * SIZE + x) * 4
            if source.pixels[source_offset + 3]:
                tx, ty = x + dx, y + dy
                if not (0 <= tx < SIZE and 0 <= ty < SIZE):
                    raise ValueError("Explorer pose extends outside its frame.")
                target_offset = (ty * SIZE + tx) * 4
                target.pixels[target_offset:target_offset + 4] = source.pixels[
                    source_offset:source_offset + 4
                ]


def boot(sprite, x, y, lit):
    sprite.layers(
        (x, y, 5, 6, INK),
        (x + 1, y + 2, 3, 3, "78909a" if lit else "4e6875"),
        (x + 1, y + 4, 3, 1, "243e4b"),
    )


def walk(direction, phase, source):
    sprite = Sprite()
    # Plant one foot on each contact frame, then lift the trailing foot.
    left_y, right_y, bob = ((25, 22, 0), (24, 20, -1),
                           (22, 25, 0), (20, 24, -1))[phase]
    feet = [(10, left_y, True), (18, right_y, True)]
    if direction == "east":
        feet = (
            [(9, 24, False), (19, 25, True)], [(13, 22, False), (16, 24, True)],
            [(19, 24, False), (9, 25, True)], [(16, 22, False), (12, 24, True)],
        )[phase]
    sprite.rect(7, 25, 18, 3, "1b2d39")
    copy_opaque(source, sprite, start=0, stop=24, dy=bob)
    for x, y, lit in feet:
        boot(sprite, x, y, lit)
    return sprite


def blocked(direction, phase, source):
    sprite = Sprite()
    dx, dy = {"north": (0, -1), "east": (1, 0), "south": (0, 1)}[direction]
    distance = 2 if phase == 0 else -1
    # The boots stay on the same tile while the upper body leans and recoils.
    copy_opaque(source, sprite, start=24, stop=SIZE)
    copy_opaque(source, sprite, start=0, stop=24, dx=dx * distance, dy=dy * distance)
    if phase == 0:
        impact = {
            "north": ((9, 2, 2, 1), (15, 0, 2, 2), (21, 2, 2, 1)),
            "east": ((28, 8, 2, 1), (30, 12, 2, 1), (28, 16, 2, 1)),
            "south": ((5, 27, 2, 1), (15, 30, 2, 2), (25, 27, 2, 1)),
        }
        sprite.layers(*(rectangle + ("ffe5a1",) for rectangle in impact[direction]))
    return sprite


def pose(direction, clip, phase):
    source = explorer(direction)
    if clip == "idle":
        return source
    if direction == "west":
        return pose("east", clip, phase).mirror()
    if clip == "walk":
        return walk(direction, phase, source)
    return blocked(direction, phase, source)


def build(output):
    columns = sum(len(timings) for timings, _ in CLIPS.values())
    atlas = Sprite(columns * SIZE, len(DIRECTIONS) * SIZE)
    frames = {}
    animations = {}
    for row, direction in enumerate(DIRECTIONS):
        animations[direction] = {}
        column = 0
        for clip, (timings, loop) in CLIPS.items():
            sequence = []
            for phase, timing in enumerate(timings):
                name = f"{direction}-{clip}-{phase + 1}"
                x, y = column * SIZE, row * SIZE
                atlas.blit(pose(direction, clip, phase), x, y)
                frames[name] = {"x": x, "y": y, "width": SIZE, "height": SIZE}
                sequence.append({"frame": name, "duration_ms": timing})
                column += 1
            animations[direction][clip] = {
                "frames": sequence, "loop": loop, "next": "idle" if clip == "blocked" else None,
            }

    manifest = {
        "version": 1,
        "image": "explorer-movement.png",
        "width": atlas.width,
        "height": atlas.height,
        "tile_size": SIZE,
        "pivot": {"x": SIZE // 2, "y": SIZE // 2},
        "frames": frames,
        "animations": animations,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / manifest["image"]).write_bytes(png(atlas))
    (output / "explorer-movement.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "assets" / "movement")
    build(parser.parse_args().output)
