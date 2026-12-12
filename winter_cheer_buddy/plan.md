# Winter Cheer Buddy – Plan

## What we're building
A friendly winter helper app for Reachy Mini (simulation). A kid-friendly web page on
**http://localhost:8042** shows 4 big buttons. Each button makes Reachy move its head
and antennas smoothly:

| Button | What Reachy does |
|---|---|
| 👋 Wave Hello | Tilts head side to side while antennas wave like arms |
| 💃 Happy Dance | Bouncy head wiggles + antennas flapping to a beat |
| ❄️ Tell a Winter Joke | Page shows a random winter joke; Reachy leans in, then "giggles" |
| 😴 Cozy Sleepy Nod | Slow droopy nods, antennas relax down, then a gentle wake-up |

## Technical approach
- Python app made with `reachy-mini-app-assistant` (no `--publish`).
- `request_media_backend = "local"` (clean simulator connection, no WebRTC).
- `custom_app_url = "http://0.0.0.0:8042"` → web UI in `winter_cheer_buddy/static/`.
- Web buttons `POST /action/<name>`; the server puts the action in a queue.
- The main `run()` loop is the **only** place that moves the robot. It uses
  `goto_target()` (smooth `minjerk` / `ease_in_out` / `cartoon` moves, each ≥ 0.3 s).
- One move at a time: if Reachy is busy, the page says "Reachy is busy, wait a sec!".
- `GET /status` lets the page show what Reachy is doing.
- No camera, mic, or antenna-press input (simulation only).
- When the app stops, Reachy returns to a calm neutral pose.

## Questions (answered from the request + class rules)
- Robot type? → **Simulation** (daemon on 127.0.0.1:8000).
- Publish to Hugging Face? → **No**, GitHub via VS Code Source Control.
- Sounds? → **Yes (v2)**: each button plays its own winter chime (`winter_cheer_buddy/sounds/`, made by `tools/make_chimes.py`) via `media.play_sound()`, which runs in the background while Reachy moves.

## v2 additions
- Moves are lists of labelled steps, so the page knows exactly what Reachy is doing.
- **Live Status badge**: Live/Offline dot, current action + step, progress bar, 🔔 while the chime plays. Polls `GET /status` every 0.3 s.

## v3 additions
- **Surprise Me** button: picks a random move + a random joke using a "shuffle bag" (names in a hat), so every move plays once before any repeats, and never twice in a row. Jokes use their own bag, shared with the Joke button.
- Gentler snowflakes: slow fall, soft side-to-side sway, mixed sizes/shapes/softness.
