# WorldForge draft roadmap

**Status: planned, not verified as completed**

This draft maps the requested December 10–30, 2026 window onto the supplied
project brief. Those dates have passed. The entries below are planning targets,
not a record that the work happened on those dates and not evidence of Git
activity. The verified implementation in this repository is recorded separately
as of December 31, 2026 in [PROJECT_PROGRESS.md](PROJECT_PROGRESS.md).

| Target date | Planned stage | Intended outcome | Status |
| --- | --- | --- | --- |
| Dec 10 | Requirements and success criteria | Define action control, frame coherence, and latency goals | Planned |
| Dec 11 | System architecture | Map the tokenizer, action-conditioned model, streaming service, and UI | Planned |
| Dec 12 | Data selection | Choose an action-labeled video or robotics dataset and check its use terms | Planned |
| Dec 13 | Action schema | Specify discrete/continuous action labels and frame alignment | Planned |
| Dec 14 | Video preprocessing | Build a reproducible frame sampling and preprocessing pipeline | Planned |
| Dec 15 | VAE evaluation | Select a compatible pretrained video encoder and assess reconstructions | Planned |
| Dec 16 | Latent encoding | Encode sample clips and validate latent shapes and timestamps | Planned |
| Dec 17 | Dataset packaging | Save aligned latent-window and action training examples | Planned |
| Dec 18 | DiT design | Define the compact denoiser, context window, and noise schedule | Planned |
| Dec 19 | Action conditioning | Add action embeddings and temporal/positional embeddings | Planned |
| Dec 20 | Denoiser implementation | Implement the conditional transformer forward pass | Planned |
| Dec 21 | Training and sampling | Add a training loop and one-step latent prediction path | Planned |
| Dec 22 | Streaming sandbox | Build a browser canvas and Python signaling/video-loop prototype | Planned |
| Dec 23 | Action DataChannel | Route keyboard actions to the simulation loop and measure delivery latency | Planned |
| Dec 24 | Controllability audit | Compare left/right actions with repeatable, direction-sensitive outcomes | Planned |
| Dec 25 | Coherence audit | Evaluate object persistence over at least 30 autoregressive frames | Planned |
| Dec 26 | Few-step distillation | Explore reducing denoising from many steps to a small inference budget | Planned |
| Dec 27 | Rollout stabilization | Test history-noise augmentation against long-rollout drift | Planned |
| Dec 28 | Agent-facing API | Add a headless, Gym-compatible interface for policy rollouts | Planned |
| Dec 29 | Playground evaluation | Add comparison views and live latency/FPS measurements | Planned |
| Dec 30 | Verification and handoff | Run tests, document limitations, and prepare a review package | Planned |

Update an entry to completed only when that work has actually been performed
and can be supported by the project artifacts or records.
