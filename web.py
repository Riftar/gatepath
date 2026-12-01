"""Serve Gatepath's offline puzzle board on localhost."""

import argparse
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from level import MOVES, advance, generate, render, shortest_route, won


ROOT = Path(__file__).resolve().parent
MOVEMENT_ASSETS = {
    f"/assets/movement/{name}": ROOT / "assets" / "movement" / name
    for name in ("explorer-movement.png", "explorer-movement.json")
}
ASSETS = {
    "/", "/app.js", "/styles.css", "/tokens.css", "/sprites.css", "/sprites.png", "/sprites.json",
    *MOVEMENT_ASSETS,
}
DEFAULTS = {"seed": 42, "rooms": 5, "difficulty": "easy"}
MAX_SAFE_INTEGER = (1 << 53) - 1


def settings(values):
    numeric = {}
    for key in ("seed", "rooms"):
        value = values.get(key, DEFAULTS[key])
        if type(value) not in (int, str):
            raise ValueError(f"{key} must be an integer.")
        try:
            numeric[key] = int(value)
        except ValueError:
            raise ValueError(f"{key} must be an integer.") from None
    seed, rooms = numeric["seed"], numeric["rooms"]
    difficulty = values.get("difficulty", DEFAULTS["difficulty"])
    if not -MAX_SAFE_INTEGER <= seed <= MAX_SAFE_INTEGER:
        raise ValueError("Seed is outside the range supported by the browser.")
    return seed, rooms, difficulty


@lru_cache(maxsize=64)
def puzzle(seed, rooms, difficulty):
    level = generate(seed, rooms, difficulty)
    route = shortest_route(level)
    if route is None:
        raise RuntimeError("Generated level has no solution.")
    return level, route


def snapshot(level, route, state, moves):
    return {
        "tiles": render(level, state).splitlines(),
        "state": state,
        "moves": moves,
        "shortest_moves": len(route),
        "gates": [bool(state[2] & (1 << index)) for index in range(len(level.gates))],
        "won": won(level, state),
    }


def valid_state(level, value):
    if not isinstance(value, list) or len(value) != 3 or any(type(item) is not int for item in value):
        raise ValueError("Expected a player state with three integers.")
    x, y, switches = value
    if not (0 <= y < len(level.rows) and 0 <= x < len(level.rows[y])
            and 0 <= switches <= level.all_on and level.rows[y][x] != "#"):
        raise ValueError("Player state is outside the puzzle.")
    position = (x, y)
    if position in level.gates and not switches & (1 << level.gates.index(position)):
        raise ValueError("The player cannot stand on a locked gate.")
    if position in level.switches and not switches & (1 << level.switches.index(position)):
        raise ValueError("The switch under the player must be on.")
    return x, y, switches


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "www"), **kwargs)

    def translate_path(self, path):
        asset = MOVEMENT_ASSETS.get(urlsplit(path).path)
        return str(asset) if asset is not None else super().translate_path(path)

    def send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in ASSETS:
            super().do_GET()
            return
        if url.path != "/api/level":
            self.send_error(404)
            return

        values = {key: candidates[-1] for key, candidates in parse_qs(url.query, keep_blank_values=True).items()}
        try:
            seed, rooms, difficulty = settings(values)
            level, route = puzzle(seed, rooms, difficulty)
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        identity = {"seed": seed, "rooms": rooms, "difficulty": difficulty}
        if values.get("view") == "export":
            result = {**identity, "tiles": render(level).splitlines(), "shortest_moves": len(route)}
        elif values.get("view") == "solution":
            result = {"solution": route}
        else:
            result = {**identity, **snapshot(level, route, level.initial, 0)}
        self.send_json(200, result)

    def do_HEAD(self):
        if urlsplit(self.path).path in ASSETS:
            super().do_HEAD()
        else:
            self.send_error(404)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/move":
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Send an application/json move."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError("A move must fit within 4 KiB.")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected a move object.")
            level, route = puzzle(*settings(data))
            state = valid_state(level, data.get("state"))
            moves = data.get("moves")
            key = data.get("key")
            if type(moves) is not int or not 0 <= moves < MAX_SAFE_INTEGER:
                raise ValueError("Move count must be a nonnegative integer.")
            if not isinstance(key, str) or key not in MOVES:
                raise ValueError("Use W, A, S, or D to move.")
            following = state if won(level, state) else advance(level, state, key)
        except (TypeError, ValueError, RecursionError) as error:
            detail = "The move is nested too deeply." if isinstance(error, RecursionError) else str(error)
            self.send_json(400, {"error": detail})
            return
        self.send_json(200, snapshot(level, route, following, moves + (following != state)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8042)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Gatepath is ready at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
