from __future__ import annotations

import argparse
import json
import random
from collections.abc import Sequence
from dataclasses import replace

from .simulator import ACTIONS, WorldModel


def _goal_directed_actions(model: WorldModel, limit: int, seed: int | None) -> list[str]:
    planned_path = model.shortest_path()
    if planned_path:
        return planned_path[:limit]

    rng = random.Random(seed)
    state = model.initial_state()
    actions: list[str] = []
    for _ in range(limit):
        if state.done:
            break
        x, y = state.position
        goal_x, goal_y = model.config.goal
        action = "east" if x < goal_x else "west" if x > goal_x else (
            "south" if y < goal_y else "north" if y > goal_y else "wait"
        )
        actions.append(action)
        state, _ = model.step(state, action, rng)
    return actions


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="worldforge", description="Run the WorldForge simulator.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    simulate = subparsers.add_parser("simulate", help="sample a world-model trajectory")
    simulate.add_argument("--seed", type=int, default=None, help="seed the stochastic dynamics")
    simulate.add_argument("--steps", type=int, default=12, help="steps to generate when --actions is omitted")
    simulate.add_argument("--slip", type=float, default=0.1, help="probability of a movement action slipping")
    simulate.add_argument("--actions", nargs="+", choices=ACTIONS, help="explicit action sequence")
    serve = subparsers.add_parser("serve", help="run the interactive local simulator")
    serve.add_argument("--host", default="127.0.0.1", help="interface to bind (default: localhost)")
    serve.add_argument("--port", type=int, default=8000, help="HTTP port (default: 8000)")
    serve.add_argument("--slip", type=float, default=0.1, help="probability of a movement action slipping")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            if not 1 <= args.port <= 65535:
                parser.error("--port must be between 1 and 65535")
            from .server import serve

            serve(args.host, args.port, args.slip)
            return 0
        if args.steps < 0:
            parser.error("--steps must be non-negative")
        model = WorldModel(replace(WorldModel().config, slip_probability=args.slip))
    except ValueError as error:
        parser.error(str(error))

    actions = args.actions or _goal_directed_actions(model, args.steps, args.seed)
    trajectory = model.rollout(actions, seed=args.seed)
    print(
        json.dumps(
            {
                "world": {
                    "width": model.config.width,
                    "height": model.config.height,
                    "start": model.config.start,
                    "goal": model.config.goal,
                    "walls": sorted(model.config.walls),
                    "slip_probability": model.config.slip_probability,
                },
                "initial_state": model.initial_state().__dict__,
                "trajectory": [
                    {
                        "step": result.state.step,
                        "action": result.action,
                        "realized_action": result.realized_action,
                        "position": result.state.position,
                        "reward": result.reward,
                        "blocked": result.blocked,
                        "done": result.state.done,
                    }
                    for result in trajectory
                ],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
