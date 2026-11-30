# Gatepath

Generate and play an original switch-and-gate puzzle in your terminal. Pick a seed, room count, and difficulty. Gatepath builds a level and checks the shortest legal route using breadth-first search over player positions and activated switches.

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
