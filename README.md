# WorldForge

**WorldForge: Action-Conditioned Generative World Model Simulator**

WorldForge is an interactive, local prototype for exploring how an action
changes a simulated world. It includes a stochastic 2D grid-world dynamics
baseline, an HTTP API, and a light-theme browser playground.

> **Current scope:** this is a procedural simulator baseline, not a trained
> video diffusion model. It does not yet implement a video dataset or VAE,
> Action-Conditioned Diffusion Transformer, WebRTC streaming, or a React
> frontend. Those remain future work for the assigned project.

## Requirements

- Python 3.10 or newer
- No third-party Python packages

## Run the interactive simulator

From this directory:

```powershell
python -m worldforge serve
```

Open <http://127.0.0.1:8000>. Use the on-screen controls or arrow/WASD keys to
move, adjust the slip probability, reset the episode, and sample a rollout.
The server listens on localhost by default.

```powershell
python -m worldforge serve --port 8080 --slip 0.15
```

## Run a JSON simulation

```powershell
python -m worldforge simulate --seed 7 --steps 8
python -m worldforge simulate --actions east east south wait
```

Actions are `north`, `south`, `east`, `west`, and `wait`. A seeded run is
repeatable. Movement can slip to a different cardinal direction; walls and
world boundaries block movement. Reaching the goal ends the episode and yields
a reward of `1.0`; other valid steps yield `-0.01`.

## HTTP API

The local server exposes:

- `GET /api/state` — world configuration, current state, and recent actions.
- `POST /api/step` — step with `{"action":"east"}`.
- `POST /api/rollout` — sample an action list, for example
  `{"actions":["east","south"]}`.
- `POST /api/reset` — reset the episode; optionally pass
  `{"slip_probability":0.15,"seed":7}`.

The state response includes `suggested_actions`, a shortest deterministic route
around walls from the current position to the goal. The browser rollout control
and command-line rollout fallback use this route.

Invalid actions and malformed requests return a JSON error with an appropriate
HTTP status.

## Test

```powershell
python -m unittest discover -s tests -v
```

## Project progress

The source files in this repository were created on **December 31, 2026**.
Earlier completion dates should only be added when supported by actual project
work or existing records. Git commit dates reflect when commits are genuinely
created; they are not backdated.

See [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md) for the dated implementation
record and [PROJECT_TIMELINE.md](PROJECT_TIMELINE.md) for the requested
Dec 10–30 draft roadmap and the Dec 5–28 overdue task breakdown. Neither
roadmap is a completion history.
