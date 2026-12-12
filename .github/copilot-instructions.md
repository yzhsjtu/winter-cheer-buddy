# Winter Break Kids Class Rules for Reachy Mini App
- Always build a **Python** Reachy Mini app (with a local web UI in `static/` served on port `8042`), NOT a Hugging Face JS Space.
- Use `/workspace/reachy-winter-preview/.venv/bin/python` and `/workspace/reachy-winter-preview/.venv/bin/reachy-mini-app-assistant` (without `--publish`).
- IMPORTANT for our local simulator: set `request_media_backend = "local"` on the `ReachyMiniApp` subclass so it connects cleanly without WebRTC errors.
- Do NOT use camera, microphone, or physical antenna press inputs (simulation only).
- We publish code to GitHub using VS Code Source Control buttons (do NOT run `hf auth` or `--publish` to Hugging Face).
- Keep explanations short, warm, and kid-friendly (ages 7 to 12).
- When the user already answered setup questions in their prompt, do not stall asking Lite vs Wireless; write `plan.md` briefly and proceed when asked.
