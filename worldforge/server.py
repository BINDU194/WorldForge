from __future__ import annotations

import json
import mimetypes
import random
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import RLock
from typing import Any
from urllib.parse import unquote, urlsplit

from .simulator import ACTIONS, SimulationState, StepResult, WorldConfig, WorldModel

_WEB_ROOT = Path(__file__).resolve().parent / "web"
_MAX_REQUEST_BYTES = 4096
_MAX_ROLLOUT_ACTIONS = 100


class SimulationSession:
    def __init__(self, slip_probability: float = 0.1) -> None:
        self.lock = RLock()
        self._base_config = replace(WorldConfig(), slip_probability=slip_probability)
        self.model = WorldModel(self._base_config)
        self.rng = random.Random()
        self.state = self.model.initial_state()
        self.history: list[StepResult] = []

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            config = self.model.config
            return {
                "world": {
                    "width": config.width,
                    "height": config.height,
                    "start": config.start,
                    "goal": config.goal,
                    "walls": sorted(config.walls),
                    "slip_probability": config.slip_probability,
                },
                "state": asdict(self.state),
                "history": [asdict(result) for result in self.history[-20:]],
                "suggested_actions": self.model.shortest_path(self.state.position),
            }

    def reset(self, payload: dict[str, Any]) -> dict[str, Any]:
        slip = payload.get("slip_probability", self.model.config.slip_probability)
        if isinstance(slip, bool) or not isinstance(slip, (int, float)):
            raise ValueError("slip_probability must be a number between 0 and 1")
        seed = payload.get("seed")
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
            raise ValueError("seed must be an integer")

        config = replace(self._base_config, slip_probability=float(slip))
        with self.lock:
            self.model = WorldModel(config)
            self.rng = random.Random(seed)
            self.state = self.model.initial_state()
            self.history.clear()
            return self.snapshot()

    def step(self, action: str) -> dict[str, Any]:
        with self.lock:
            state, result = self.model.step(self.state, action, self.rng)
            self.state = state
            self.history.append(result)
            return self.snapshot()

    def rollout(self, actions: list[str]) -> dict[str, Any]:
        if len(actions) > _MAX_ROLLOUT_ACTIONS:
            raise ValueError(f"a rollout can contain at most {_MAX_ROLLOUT_ACTIONS} actions")
        if any(not isinstance(action, str) or action not in ACTIONS for action in actions):
            raise ValueError(f"actions must be selected from {', '.join(ACTIONS)}")

        with self.lock:
            for action in actions:
                self.state, result = self.model.step(self.state, action, self.rng)
                self.history.append(result)
                if self.state.done:
                    break
            return self.snapshot()


def make_handler(session: SimulationSession) -> type[BaseHTTPRequestHandler]:
    class WorldForgeHandler(BaseHTTPRequestHandler):
        server_version = "WorldForge/0.1"

        def do_GET(self) -> None:
            path = urlsplit(self.path).path
            if path == "/api/state":
                self._send_json(200, session.snapshot())
                return
            self._serve_static(path)

        def do_POST(self) -> None:
            path = urlsplit(self.path).path
            try:
                payload = self._read_json()
                if path == "/api/reset":
                    response = session.reset(payload)
                elif path == "/api/step":
                    action = payload.get("action")
                    if not isinstance(action, str):
                        raise ValueError("action must be a string")
                    response = session.step(action)
                elif path == "/api/rollout":
                    actions = payload.get("actions")
                    if not isinstance(actions, list):
                        raise ValueError("actions must be a list")
                    response = session.rollout(actions)
                else:
                    self._send_json(404, {"error": "not found"})
                    return
            except ValueError as error:
                self._send_json(400, {"error": str(error)})
                return
            self._send_json(200, response)

        def _read_json(self) -> dict[str, Any]:
            try:
                content_length = int(self.headers.get("Content-Length", "0"))
            except ValueError as error:
                raise ValueError("invalid Content-Length") from error
            if content_length < 0 or content_length > _MAX_REQUEST_BYTES:
                raise ValueError(f"request body must be at most {_MAX_REQUEST_BYTES} bytes")
            if content_length == 0:
                return {}
            try:
                payload = json.loads(self.rfile.read(content_length))
            except (json.JSONDecodeError, UnicodeDecodeError) as error:
                raise ValueError("request body must contain valid JSON") from error
            if not isinstance(payload, dict):
                raise ValueError("request body must be a JSON object")
            return payload

        def _serve_static(self, request_path: str) -> None:
            relative_path = unquote(request_path).lstrip("/") or "index.html"
            root = _WEB_ROOT.resolve()
            target = (root / relative_path).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                self._send_json(404, {"error": "not found"})
                return
            if not target.is_file():
                self._send_json(404, {"error": "not found"})
                return
            content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            content = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            super().log_message(format, *args)

    return WorldForgeHandler


def serve(host: str = "127.0.0.1", port: int = 8000, slip_probability: float = 0.1) -> None:
    session = SimulationSession(slip_probability)
    handler = make_handler(session)
    with ThreadingHTTPServer((host, port), handler) as server:
        print(f"WorldForge is running at http://{host}:{port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nWorldForge server stopped.")
