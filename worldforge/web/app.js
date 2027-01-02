const canvas = document.querySelector("#world-canvas");
const context = canvas.getContext("2d");
const elements = {
  actionLog: document.querySelector("#action-log"),
  episodeStatus: document.querySelector("#episode-status"),
  errorMessage: document.querySelector("#error-message"),
  position: document.querySelector("#position-label"),
  reward: document.querySelector("#reward-total"),
  rollout: document.querySelector("#rollout-button"),
  reset: document.querySelector("#reset-button"),
  slip: document.querySelector("#slip-range"),
  slipValue: document.querySelector("#slip-value"),
  steps: document.querySelector("#step-count"),
  traceCount: document.querySelector("#trace-count"),
};

let simulation;
let busy = false;

async function request(path, payload) {
  const response = await fetch(path, {
    method: payload === undefined ? "GET" : "POST",
    headers: payload === undefined ? {} : { "Content-Type": "application/json" },
    body: payload === undefined ? undefined : JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `Request failed (${response.status})`);
  return result;
}

function setBusy(value) {
  busy = value;
  document.querySelectorAll(".action-button").forEach((button) => { button.disabled = value; });
  elements.reset.disabled = value;
  elements.rollout.disabled = value;
}

function setError(error) {
  elements.errorMessage.textContent = error ? error.message : "";
  elements.errorMessage.hidden = !error;
}

function roundedRect(x, y, width, height, radius) {
  context.beginPath();
  context.roundRect(x, y, width, height, radius);
}

function drawWorld() {
  if (!simulation) return;
  const { world, state } = simulation;
  const cell = 58;
  const padding = 24;
  const ratio = window.devicePixelRatio || 1;
  const width = world.width * cell + padding * 2;
  const height = world.height * cell + padding * 2;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  context.clearRect(0, 0, width, height);
  context.fillStyle = "#f9fafb";
  context.fillRect(0, 0, width, height);

  for (let y = 0; y < world.height; y += 1) {
    for (let x = 0; x < world.width; x += 1) {
      const left = padding + x * cell + 4;
      const top = padding + y * cell + 4;
      const wall = world.walls.some(([wallX, wallY]) => wallX === x && wallY === y);
      roundedRect(left, top, cell - 8, cell - 8, 9);
      context.fillStyle = wall ? "#536675" : "#ffffff";
      context.fill();
      if (!wall) {
        context.strokeStyle = "#e9edf0";
        context.lineWidth = 1;
        context.stroke();
      } else {
        context.fillStyle = "rgba(255,255,255,.22)";
        context.fillRect(left + 10, top + 10, cell - 28, 3);
      }
    }
  }

  const [goalX, goalY] = world.goal;
  const goalLeft = padding + goalX * cell;
  const goalTop = padding + goalY * cell;
  context.fillStyle = "#e8f3d8";
  context.beginPath();
  context.arc(goalLeft + cell / 2, goalTop + cell / 2, 17, 0, Math.PI * 2);
  context.fill();
  context.fillStyle = "#83b937";
  context.beginPath();
  context.arc(goalLeft + cell / 2, goalTop + cell / 2, 8, 0, Math.PI * 2);
  context.fill();

  const [agentX, agentY] = state.position;
  const agentLeft = padding + agentX * cell;
  const agentTop = padding + agentY * cell;
  context.shadowColor = "rgba(237,77,115,.24)";
  context.shadowBlur = 14;
  context.fillStyle = "#ed4d73";
  context.beginPath();
  context.arc(agentLeft + cell / 2, agentTop + cell / 2, 15, 0, Math.PI * 2);
  context.fill();
  context.shadowBlur = 0;
  context.fillStyle = "#ffffff";
  context.beginPath();
  context.arc(agentLeft + cell / 2, agentTop + cell / 2, 4, 0, Math.PI * 2);
  context.fill();

  canvas.style.aspectRatio = `${width} / ${height}`;
  elements.position.textContent = `Position: ${agentX}, ${agentY}`;
}

function render() {
  if (!simulation) return;
  drawWorld();
  const history = simulation.history;
  const reward = history.reduce((total, step) => total + step.reward, 0);
  elements.steps.textContent = simulation.state.step;
  elements.reward.textContent = reward.toFixed(2);
  elements.traceCount.textContent = history.length;
  elements.episodeStatus.textContent = simulation.state.done ? "Goal reached" : "Ready";
  elements.episodeStatus.classList.toggle("complete", simulation.state.done);
  elements.actionLog.replaceChildren();
  if (history.length === 0) {
    const empty = document.createElement("li");
    empty.className = "empty-log";
    empty.textContent = "Your sampled actions will appear here.";
    elements.actionLog.append(empty);
  } else {
    history.slice().reverse().slice(0, 8).forEach((entry) => {
      const item = document.createElement("li");
      const action = document.createElement("b");
      action.textContent = `#${entry.state.step} ${entry.action}`;
      const outcome = document.createElement("span");
      outcome.textContent = `${entry.realized_action}${entry.blocked ? " · blocked" : ""} · ${entry.reward > 0 ? "+" : ""}${entry.reward.toFixed(2)}`;
      item.append(action, outcome);
      elements.actionLog.append(item);
    });
  }
}

async function run(operation) {
  if (busy) return;
  setBusy(true);
  setError(null);
  try {
    simulation = await operation();
    render();
  } catch (error) {
    setError(error);
  } finally {
    setBusy(false);
  }
}

function applyAction(action) {
  return run(() => request("/api/step", { action }));
}

document.querySelectorAll(".action-button").forEach((button) => {
  button.addEventListener("click", () => applyAction(button.dataset.action));
});

elements.slip.addEventListener("input", () => {
  elements.slipValue.textContent = `${elements.slip.value}%`;
});

elements.reset.addEventListener("click", () => run(() => request("/api/reset", {
  slip_probability: Number(elements.slip.value) / 100,
})));

elements.rollout.addEventListener("click", () => {
  const actions = simulation.suggested_actions || [];
  if (actions.length === 0) {
    setError(new Error(simulation.state.done ? "The episode is complete. Reset to plan a new rollout." : "No path to the goal is available."));
    return;
  }
  run(() => request("/api/rollout", { actions }));
});

window.addEventListener("keydown", (event) => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.target instanceof HTMLElement && ["INPUT", "TEXTAREA", "BUTTON"].includes(event.target.tagName)) return;
  const keys = {
    ArrowUp: "north", w: "north", W: "north",
    ArrowDown: "south", s: "south", S: "south",
    ArrowLeft: "west", a: "west", A: "west",
    ArrowRight: "east", d: "east", D: "east",
    " ": "wait",
  };
  const action = keys[event.key];
  if (action) {
    event.preventDefault();
    applyAction(action);
  }
});

window.addEventListener("resize", drawWorld);

request("/api/state")
  .then((state) => {
    simulation = state;
    elements.slip.value = Math.round(state.world.slip_probability * 100);
    elements.slipValue.textContent = `${elements.slip.value}%`;
    render();
  })
  .catch(setError);
