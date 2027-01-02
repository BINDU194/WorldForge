from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from typing import Iterable, Literal

Action = Literal["north", "south", "east", "west", "wait"]
ACTIONS: tuple[Action, ...] = ("north", "south", "east", "west", "wait")
_MOVES: dict[Action, tuple[int, int]] = {
    "north": (0, -1),
    "south": (0, 1),
    "east": (1, 0),
    "west": (-1, 0),
    "wait": (0, 0),
}
_CARDINAL_ACTIONS: tuple[Action, ...] = ("north", "south", "east", "west")


@dataclass(frozen=True)
class WorldConfig:
    width: int = 8
    height: int = 6
    start: tuple[int, int] = (0, 0)
    goal: tuple[int, int] = (7, 5)
    walls: frozenset[tuple[int, int]] = frozenset({(3, 1), (3, 2), (3, 3)})
    slip_probability: float = 0.1

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("world width and height must be positive")
        if not 0.0 <= self.slip_probability <= 1.0:
            raise ValueError("slip_probability must be between 0 and 1")
        for name, position in (("start", self.start), ("goal", self.goal)):
            if not self.in_bounds(position):
                raise ValueError(f"{name} position {position} is outside the world")
        if self.start in self.walls:
            raise ValueError("start position cannot be a wall")
        if self.goal in self.walls:
            raise ValueError("goal position cannot be a wall")
        if any(not self.in_bounds(wall) for wall in self.walls):
            raise ValueError("all walls must be inside the world")

    def in_bounds(self, position: tuple[int, int]) -> bool:
        x, y = position
        return 0 <= x < self.width and 0 <= y < self.height


@dataclass(frozen=True)
class SimulationState:
    position: tuple[int, int]
    step: int = 0
    done: bool = False


@dataclass(frozen=True)
class StepResult:
    state: SimulationState
    action: Action
    realized_action: Action
    reward: float
    blocked: bool


class WorldModel:
    """Sample action-conditioned state transitions for a grid world."""

    def __init__(self, config: WorldConfig | None = None) -> None:
        self.config = config or WorldConfig()

    def initial_state(self) -> SimulationState:
        return SimulationState(
            position=self.config.start,
            done=self.config.start == self.config.goal,
        )

    def shortest_path(
        self,
        start: tuple[int, int] | None = None,
    ) -> list[Action]:
        origin = self.config.start if start is None else start
        if not self.config.in_bounds(origin) or origin in self.config.walls:
            return []
        if origin == self.config.goal:
            return []

        queue = deque([origin])
        parent: dict[tuple[int, int], tuple[tuple[int, int], Action] | None] = {
            origin: None
        }

        while queue:
            position = queue.popleft()
            for action in _CARDINAL_ACTIONS:
                dx, dy = _MOVES[action]
                candidate = (position[0] + dx, position[1] + dy)
                if candidate in parent:
                    continue
                if not self.config.in_bounds(candidate) or candidate in self.config.walls:
                    continue
                parent[candidate] = (position, action)
                if candidate == self.config.goal:
                    path: list[Action] = []
                    cursor = candidate
                    while cursor != origin:
                        previous = parent[cursor]
                        if previous is None:
                            break
                        cursor, path_action = previous
                        path.append(path_action)
                    path.reverse()
                    return path
                queue.append(candidate)
        return []

    def step(
        self,
        state: SimulationState,
        action: str,
        rng: random.Random | None = None,
    ) -> tuple[SimulationState, StepResult]:
        if action not in ACTIONS:
            raise ValueError(f"unknown action {action!r}; choose from {', '.join(ACTIONS)}")
        if state.done:
            raise ValueError("cannot step a finished episode")
        if not self.config.in_bounds(state.position) or state.position in self.config.walls:
            raise ValueError("state position must be an open cell inside the world")

        generator = rng if rng is not None else random.Random()
        chosen_action = action
        if action != "wait" and generator.random() < self.config.slip_probability:
            alternatives = tuple(candidate for candidate in _CARDINAL_ACTIONS if candidate != action)
            chosen_action = generator.choice(alternatives)

        dx, dy = _MOVES[chosen_action]
        candidate = (state.position[0] + dx, state.position[1] + dy)
        blocked = (
            not self.config.in_bounds(candidate)
            or candidate in self.config.walls
        )
        position = state.position if blocked else candidate
        done = position == self.config.goal
        next_state = SimulationState(position=position, step=state.step + 1, done=done)
        result = StepResult(
            state=next_state,
            action=action,  # validated against ACTIONS above
            realized_action=chosen_action,
            reward=1.0 if done else -0.01,
            blocked=blocked,
        )
        return next_state, result

    def rollout(
        self,
        actions: Iterable[str],
        seed: int | None = None,
    ) -> list[StepResult]:
        rng = random.Random(seed)
        state = self.initial_state()
        results: list[StepResult] = []
        for action in actions:
            state, result = self.step(state, action, rng)
            results.append(result)
            if state.done:
                break
        return results
