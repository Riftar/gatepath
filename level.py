"""Seeded puzzle generation and exact route checking."""

from collections import deque
from dataclasses import dataclass
from random import Random
from typing import Optional


Point = tuple[int, int]
State = tuple[int, int, int]
MOVES = {"w": (0, -1), "a": (-1, 0), "s": (0, 1), "d": (1, 0)}


@dataclass(frozen=True)
class Level:
    rows: tuple[str, ...]
    start: Point
    exit: Point
    switches: tuple[Point, ...]
    gates: tuple[Point, ...]

    @property
    def initial(self) -> State:
        return (*self.start, 0)

    @property
    def all_on(self) -> int:
        return (1 << len(self.switches)) - 1


def generate(seed: int, rooms: int = 5, difficulty: str = "easy") -> Level:
    """Carve rooms across a corridor, with one switch before each gate."""
    if not 3 <= rooms <= 8:
        raise ValueError("rooms must be between 3 and 8")
    if difficulty not in ("easy", "hard"):
        raise ValueError("difficulty must be easy or hard")

    rng = Random(seed)
    widths = [rng.randint(7, 10) for _ in range(rooms)]
    grid = [["#"] * (sum(widths) + 3 * (rooms - 1) + 2) for _ in range(13)]
    switches, gates = [], []
    left = 1
    start = (left, 6)

    for index, width in enumerate(widths):
        right = left + width - 1
        top, bottom = rng.randint(1, 3), rng.randint(9, 11)
        upper = rng.choice((True, False))
        switch_x = rng.randrange(left + 2, right)
        for row in grid[top:bottom + 1]:
            row[left:right + 1] = ["."] * width
        if index < rooms - 1:
            grid[6][right + 1:right + 4] = ["."] * 3
            gates.append((right + 2, 6))
            near_y = 5 if upper else 7
            far_y = top if upper else bottom
            switches.append((switch_x, far_y if difficulty == "hard" else near_y))
        left = right + 4

    return Level(tuple("".join(row) for row in grid), start, (right, 6),
                 tuple(switches), tuple(gates))


def advance(level: Level, state: State, key: str) -> State:
    x, y, mask = state
    dx, dy = MOVES[key]
    nx, ny = x + dx, y + dy
    if not (0 <= ny < len(level.rows) and 0 <= nx < len(level.rows[ny])):
        return state
    if level.rows[ny][nx] == "#":
        return state

    position = (nx, ny)
    if position in level.gates:
        gate = level.gates.index(position)
        if not (mask & (1 << gate)):
            return state
    if position in level.switches:
        mask |= 1 << level.switches.index(position)
    return nx, ny, mask


def won(level: Level, state: State) -> bool:
    return state[:2] == level.exit and state[2] == level.all_on


def shortest_route(level: Level) -> Optional[str]:
    """Search floor positions and switch states to find a shortest legal route."""
    queue = deque([level.initial])
    previous = {level.initial: None}
    while queue:
        state = queue.popleft()
        if won(level, state):
            route = []
            while previous[state] is not None:
                state, move = previous[state]
                route.append(move)
            return "".join(reversed(route))
        for move in MOVES:
            following = advance(level, state, move)
            if following not in previous:
                previous[following] = (state, move)
                queue.append(following)
    return None


def render(level: Level, state: Optional[State] = None) -> str:
    grid = [list(row) for row in level.rows]
    mask = state[2] if state is not None else 0
    for index, (x, y) in enumerate(level.switches):
        grid[y][x] = "+" if mask & (1 << index) else chr(ord("a") + index)
    for index, (x, y) in enumerate(level.gates):
        grid[y][x] = "/" if mask & (1 << index) else str(index + 1)
    x, y = level.start
    grid[y][x] = "S"
    x, y = level.exit
    grid[y][x] = "E"
    if state is not None:
        x, y = state[:2]
        grid[y][x] = "@"
    return "\n".join("".join(row) for row in grid)
