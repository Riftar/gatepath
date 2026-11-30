"""Write a deterministic fixture with known puzzle settings."""

import json
from pathlib import Path


def main():
    scenarios = [
        {"seed": 42, "rooms": 5, "difficulty": "easy"},
        {"seed": 42, "rooms": 5, "difficulty": "hard"},
        {"seed": 3, "rooms": 3, "difficulty": "easy"},
        {"seed": 27, "rooms": 8, "difficulty": "hard"},
    ]
    Path(__file__).with_name("scenarios.json").write_text(
        json.dumps(scenarios, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
