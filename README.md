# Gatepath

Generate and play an original switch-and-gate puzzle in your terminal. Pick a seed, room count, and difficulty. Gatepath builds a level and checks the shortest legal route using breadth-first search over player positions and activated switches.

## Browser UI

Requires Python 3.9 or newer. From this directory, start the loopback server.

```sh
python3 web.py
```

Open [Gatepath](http://127.0.0.1:8042). A puzzle loads automatically.
Set a seed, room count, or difficulty and select **Generate level** to
try another. Move with WASD, the arrow keys, or the direction buttons.
**Restart** resets your current puzzle and **Show solution** reveals
the shortest route from the start. **Export level** downloads the same
level format as the CLI. The URL records the seed and puzzle settings.
Press Ctrl+C in the terminal to stop the server.

Use `python3 web.py --port 8052` to pick a different port.

## Pixel-art sprites

The board uses [a 128 × 96 PNG atlas](www/sprites.png) with twelve
32 × 32 frames. [The frame map](www/sprites.json) lists the pixel
coordinates of the terrain, objects, and explorer directions. The floor
and wall are opaque. Objects and the explorer have transparent backgrounds.

Regenerate the PNG, frame map, and CSS from the original pixel drawings.

```sh
python3 tools/build_sprites.py
```

## Explorer movement assets

The [movement atlas](assets/movement/explorer-movement.png) and
[animation manifest](assets/movement/explorer-movement.json) drive the
explorer's movement in the browser. The 224 × 128 transparent atlas holds 28 frames
on a 32 × 32 grid. Rows are north, east, south, and west. Each row contains
one idle pose, four walk frames, and two blocked-move frames.

The manifest uses top-left pixel coordinates and a shared center pivot at
(16, 16). Idle holds its frame (`duration_ms: null`). Each walk cycle
lasts 360 ms. A blocked move plays once for 160 ms and returns to idle.
The browser plays one walk cycle at double speed between adjacent tiles
(180 ms). A blocked move plays in place and leaves the move count alone.
Reduced-motion mode uses static poses. If the movement assets are unavailable,
the base art still renders.

```sh
python3 tools/build_movement_sprites.py
```

## Quick start

Requires Python 3.9 or newer.

```sh
python3 fixtures/generate.py
python3 -m unittest discover -s tests -v
python3 gatepath.py generate --seed 42 --rooms 5 --difficulty hard
python3 gatepath.py play --seed 42 --rooms 5 --difficulty hard
```

In play mode, enter WASD moves, one at a time or as a sequence. Walk onto switch `a` to open gate `1`, then `b` to open gate `2`, and so on. Reach `E` to finish. Type `q` to quit.

```sh
python3 gatepath.py generate --seed 42 --rooms 5 --difficulty hard --json --show-solution
```

The generator supports 3–8 rooms. Hard mode puts switches deeper inside rooms, which makes the shortest route longer for the same seed and room count. The level format uses a single row of connected rooms with different dimensions and switch positions. `--show-solution` reveals the shortest WASD sequence.

Everything runs locally with Python's standard library. MIT licensed.
