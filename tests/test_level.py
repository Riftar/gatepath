import json
from pathlib import Path
import subprocess
import sys
import unittest

from level import Level, advance, generate, render, shortest_route, won


ROOT = Path(__file__).resolve().parents[1]


class LevelTests(unittest.TestCase):
    def test_shortest_route_known_on_three_cell_floor(self):
        level = Level(("#####", "#...#", "#####"), (1, 1), (3, 1), (), ())
        self.assertEqual(shortest_route(level), "dd")

    def test_blocked_goal_returns_no_route(self):
        level = Level(("#####", "#.#.#", "#####"), (1, 1), (3, 1), (), ())
        self.assertIsNone(shortest_route(level))

    def test_closed_gate_opens_only_after_matching_switch(self):
        level = generate(42)
        x, y = level.gates[1]
        self.assertEqual(advance(level, (x - 1, y, 1), "d"), (x - 1, y, 1))
        self.assertEqual(advance(level, (x - 1, y, 3), "d"), (x, y, 3))

    def test_generated_routes_solve_and_visit_each_switch_in_sequence(self):
        fixtures = json.loads((ROOT / "fixtures/scenarios.json").read_text())
        for settings in fixtures:
            with self.subTest(settings=settings):
                level = generate(**settings)
                self.assertEqual(level, generate(**settings))
                self.assertEqual(len(level.gates), settings["rooms"] - 1)
                self.assertEqual(len(set(level.switches)), len(level.switches))
                route = shortest_route(level)
                self.assertIsNotNone(route)
                state = level.initial
                changed = []
                for move in route:
                    following = advance(level, state, move)
                    self.assertNotEqual(following, state)
                    if following[2] != state[2]:
                        changed.append(following[:2])
                    state = following
                self.assertEqual(changed, list(level.switches))
                self.assertTrue(won(level, state))

    def test_hard_mode_increases_route_length_across_seeds(self):
        boards = set()
        for seed in range(16):
            easy = generate(seed, 3, "easy")
            hard = generate(seed, 3, "hard")
            self.assertGreater(len(shortest_route(hard)), len(shortest_route(easy)))
            boards.add(render(easy))
        self.assertEqual(len(boards), 16)

    def test_cli_exports_and_accepts_a_solution_in_interactive_mode(self):
        settings = ["--seed", "42", "--rooms", "3"]
        args = [sys.executable, "gatepath.py"]
        result = subprocess.check_output(
            args + ["generate", *settings, "--json", "--show-solution"], cwd=ROOT,
            text=True,
        )
        result = json.loads(result)
        self.assertEqual(result["shortest_moves"], len(result["solution"]))
        self.assertIn("S", result["tiles"][6])
        game = subprocess.run(
            args + ["play", *settings], cwd=ROOT, text=True, check=True,
            input=result["solution"] + "\n", capture_output=True,
        )
        self.assertIn(f"Puzzle solved in {result['shortest_moves']} moves.", game.stdout)
