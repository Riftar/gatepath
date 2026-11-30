"""Generate, validate, export, or play a Gatepath puzzle."""

import argparse
import json

from level import MOVES, advance, generate, render, shortest_route, won


def play(level):
    state = level.initial
    turns = 0
    print("Move with WASD. Enter one move or a sequence. Q quits.")
    print("Step onto a switch (a-g) to open its numbered gate. Reach E.")
    print(render(level, state))
    while True:
        try:
            commands = input("Move> ").lower().replace(" ", "")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if commands == "q":
            return
        if not commands or any(key not in MOVES for key in commands):
            print("Enter W, A, S, D, or Q.")
            continue
        for key in commands:
            following = advance(level, state, key)
            turns += following != state
            state = following
            if won(level, state):
                print(render(level, state))
                print(f"Puzzle solved in {turns} moves.")
                return
        print(render(level, state))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    for name in ("generate", "play"):
        command = subcommands.add_parser(name)
        command.add_argument("--seed", type=int, default=42)
        command.add_argument("--rooms", type=int, choices=range(3, 9), default=5)
        command.add_argument("--difficulty", choices=("easy", "hard"), default="easy")
    command = subcommands.choices["generate"]
    command.add_argument("--json", action="store_true", help="export tiles and settings")
    command.add_argument("--show-solution", action="store_true")

    args = parser.parse_args()
    level = generate(args.seed, args.rooms, args.difficulty)
    if args.command == "play":
        play(level)
        return
    route = shortest_route(level)
    if route is None:
        parser.exit(1, "Generated level is unsolvable.\n")

    if args.json:
        data = {
            "seed": args.seed,
            "rooms": args.rooms,
            "difficulty": args.difficulty,
            "tiles": render(level).splitlines(),
            "shortest_moves": len(route),
        }
        if args.show_solution:
            data["solution"] = route
        print(json.dumps(data, indent=2))
    else:
        print(render(level))
        print(f"Shortest route: {len(route)} moves.")
        if args.show_solution:
            print(route)


if __name__ == "__main__":
    main()
