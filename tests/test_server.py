from __future__ import annotations

import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from worldforge.server import SimulationSession, make_handler


class WorldForgeServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(SimulationSession()))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method: str, path: str, payload: object | None = None) -> tuple[int, dict]:
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        body = None if payload is None else json.dumps(payload)
        headers = {"Content-Type": "application/json"} if body is not None else {}
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        result = json.loads(response.read())
        connection.close()
        return response.status, result

    def setUp(self) -> None:
        status, _ = self.request(
            "POST",
            "/api/reset",
            {"slip_probability": 0, "seed": 1},
        )
        self.assertEqual(status, 200)

    def test_serves_playground_and_initial_state(self) -> None:
        page_status, page = self.get_text("/")
        self.assertEqual(page_status, 200)
        html = page
        self.assertIn("WorldForge", html)

        styles_status, styles = self.get_text("/styles.css")
        self.assertEqual(styles_status, 200)
        self.assertIn("color-scheme: light", styles)

        script_status, script = self.get_text("/app.js")
        self.assertEqual(script_status, 200)
        self.assertIn("/api/step", script)

        status, payload = self.request("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(payload["state"]["position"], [0, 0])
        self.assertTrue(payload["suggested_actions"])

    def test_step_and_reset_update_the_session(self) -> None:
        status, stepped = self.request("POST", "/api/step", {"action": "east"})
        self.assertEqual(status, 200)
        self.assertEqual(stepped["state"]["position"], [1, 0])
        self.assertEqual(len(stepped["history"]), 1)

        status, reset = self.request("POST", "/api/reset", {"slip_probability": 0, "seed": 7})
        self.assertEqual(status, 200)
        self.assertEqual(reset["state"]["position"], [0, 0])
        self.assertEqual(reset["history"], [])
        self.assertEqual(reset["world"]["slip_probability"], 0)

    def test_invalid_action_does_not_mutate_state(self) -> None:
        status, error = self.request("POST", "/api/step", {"action": "jump"})
        self.assertEqual(status, 400)
        self.assertIn("unknown action", error["error"])
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["state"]["step"], 0)

    def test_invalid_rollout_is_rejected_before_any_step(self) -> None:
        status, error = self.request("POST", "/api/rollout", {"actions": ["east", "jump"]})
        self.assertEqual(status, 400)
        self.assertIn("actions must be selected", error["error"])
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["state"]["step"], 0)

    def test_reset_validates_slip_probability(self) -> None:
        status, error = self.request("POST", "/api/reset", {"slip_probability": 2})
        self.assertEqual(status, 400)
        self.assertIn("between 0 and 1", error["error"])

    def get_text(self, path: str) -> tuple[int, str]:
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request("GET", path)
        response = connection.getresponse()
        text = response.read().decode("utf-8")
        connection.close()
        return response.status, text


if __name__ == "__main__":
    unittest.main()
