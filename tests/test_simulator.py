import random
import unittest

from worldforge import SimulationState, WorldConfig, WorldModel


class WorldConfigTests(unittest.TestCase):
    def test_rejects_invalid_world_and_slip_probability(self) -> None:
        with self.assertRaisesRegex(ValueError, "positive"):
            WorldConfig(width=0)
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            WorldConfig(slip_probability=1.1)
        with self.assertRaisesRegex(ValueError, "cannot be a wall"):
            WorldConfig(start=(0, 0), walls=frozenset({(0, 0)}))


class WorldModelTests(unittest.TestCase):
    def test_action_moves_agent_and_counts_step(self) -> None:
        model = WorldModel(WorldConfig(width=3, height=2, start=(0, 0), goal=(2, 1), walls=frozenset(), slip_probability=0))
        state, result = model.step(model.initial_state(), "east", random.Random(3))

        self.assertEqual(state, SimulationState(position=(1, 0), step=1, done=False))
        self.assertEqual(result.realized_action, "east")
        self.assertEqual(result.reward, -0.01)

    def test_walls_and_boundaries_block_motion(self) -> None:
        model = WorldModel(WorldConfig(width=3, height=2, start=(0, 0), goal=(2, 1), walls=frozenset({(1, 0)}), slip_probability=0))
        next_state, result = model.step(model.initial_state(), "east", random.Random(1))

        self.assertEqual(next_state.position, (0, 0))
        self.assertTrue(result.blocked)

    def test_goal_ends_episode_and_rollout_stops(self) -> None:
        model = WorldModel(WorldConfig(width=3, height=1, start=(0, 0), goal=(1, 0), walls=frozenset(), slip_probability=0))

        results = model.rollout(["east", "east"], seed=4)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].reward, 1.0)
        self.assertTrue(results[0].state.done)
        with self.assertRaisesRegex(ValueError, "finished"):
            model.step(results[0].state, "east")

    def test_seed_reproduces_stochastic_rollout(self) -> None:
        model = WorldModel(WorldConfig(width=4, height=4, start=(1, 1), goal=(3, 3), walls=frozenset(), slip_probability=1))
        actions = ["east", "north", "south", "west"]

        self.assertEqual(model.rollout(actions, seed=20), model.rollout(actions, seed=20))

    def test_invalid_action_is_reported(self) -> None:
        model = WorldModel()
        with self.assertRaisesRegex(ValueError, "unknown action"):
            model.step(model.initial_state(), "jump")

    def test_shortest_path_routes_around_walls(self) -> None:
        model = WorldModel(WorldConfig(
            width=3,
            height=3,
            start=(0, 1),
            goal=(2, 1),
            walls=frozenset({(1, 1)}),
            slip_probability=0,
        ))

        path = model.shortest_path()

        self.assertEqual(path, ["north", "east", "east", "south"])

    def test_shortest_path_is_empty_for_unreachable_goal(self) -> None:
        model = WorldModel(WorldConfig(
            width=3,
            height=1,
            start=(0, 0),
            goal=(2, 0),
            walls=frozenset({(1, 0)}),
            slip_probability=0,
        ))

        self.assertEqual(model.shortest_path(), [])


if __name__ == "__main__":
    unittest.main()
