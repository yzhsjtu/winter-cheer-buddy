# Local Reachy Mini Setup
- Robot: Simulation (`reachy-mini-daemon --sim --scene minimal`, already running on `http://127.0.0.1:8000`)
- Python environment: `/workspace/reachy-winter-preview/.venv/bin/python` (Python 3.12 with `reachy-mini` 1.16.0 and `mujoco` 3.3.0 installed)
- OS: Linux (x86_64)
- Package manager: `uv`
- Resources folder: `/workspace/reachy-winter-preview/research`

# Session notes
- App: `winter_cheer_buddy/` (Python app, made with reachy-mini-app-assistant, no --publish). UI on port 8042.
- Run: `cd winter_cheer_buddy && /workspace/reachy-winter-preview/.venv/bin/python -m winter_cheer_buddy.main`
- Heads-up: the shared .venv has an older editable install of `winter_cheer_buddy` pointing at `/workspace/reachy-winter-preview/apps/winter_cheer_buddy`. Run with `-m` from the app folder (as above) to use this one.
