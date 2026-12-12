"""Winter Cheer Buddy: a friendly winter helper for Reachy Mini.

A kid-friendly web page (port 8042) has 4 big buttons. Each button asks
Reachy Mini to do a smooth head + antenna move.

How it works:
- The web page sends POST /action/<name>.
- The web server puts the action into a queue.
- The run() loop is the ONLY place that moves the robot. It takes actions
  from the queue one at a time and plays them with goto_target(), which
  glides smoothly from pose to pose.
"""

import queue
import random
import threading

import numpy as np
from reachy_mini import ReachyMini, ReachyMiniApp
from reachy_mini.utils import create_head_pose

WINTER_JOKES = [
    "What do snowmen eat for breakfast? Frosted Flakes! ❄️",
    "What do you call a snowman with a six-pack? An abdominal snowman! ⛄",
    "Why did the snowman call his dog Frost? Because Frost bites! 🐶",
    "What falls but never gets hurt? Snow! 🌨️",
    "What do you call an old snowman? Water! 💧",
    "How do you know when a snowman is upset? He has a meltdown! 😅",
    "What is a snowman's favorite game? Freeze tag! 🏃",
    "What did one snowflake say to the other? You're one of a kind! ✨",
    "Where do snowmen keep their money? In a snow bank! 🏦",
    "What do penguins wear on their heads? Ice caps! 🐧",
]

ACTIONS = {
    "wave": "Waving hello! 👋",
    "dance": "Doing a happy dance! 💃",
    "joke": "Telling a winter joke! ❄️",
    "sleepy": "Doing a cozy sleepy nod... 😴",
}


def deg(*values: float) -> np.ndarray:
    """Antenna angles in degrees -> radians, as [right, left]."""
    return np.deg2rad(np.array(values, dtype=np.float64))


class WinterCheerBuddy(ReachyMiniApp):
    # Keep the host 0.0.0.0 so the page also opens from other devices on the network.
    custom_app_url: str | None = "http://0.0.0.0:8042"
    # "local" connects cleanly to our simulator (no WebRTC needed).
    request_media_backend: str | None = "local"

    # ---------- Moves (each one is a short list of smooth goto_target steps) ----------

    def neutral(self, mini: ReachyMini, duration: float = 0.8) -> None:
        """Calm, centered pose with antennas up."""
        mini.goto_target(
            head=create_head_pose(), antennas=deg(0, 0), duration=duration, method="minjerk"
        )

    def wave_hello(self, mini: ReachyMini) -> None:
        # Look up a little and perk up the antennas.
        mini.goto_target(
            head=create_head_pose(pitch=-10, degrees=True),
            antennas=deg(-20, 20),
            duration=0.6,
        )
        # Tilt side to side while the antennas wave like little arms.
        for _ in range(3):
            mini.goto_target(
                head=create_head_pose(roll=15, yaw=10, pitch=-8, degrees=True),
                antennas=deg(-60, 10),
                duration=0.45,
                method="ease_in_out",
            )
            mini.goto_target(
                head=create_head_pose(roll=-15, yaw=-10, pitch=-8, degrees=True),
                antennas=deg(-10, 60),
                duration=0.45,
                method="ease_in_out",
            )
        self.neutral(mini)

    def happy_dance(self, mini: ReachyMini) -> None:
        # A bouncy beat: bob down/up while swaying left and right.
        for i in range(4):
            side = 1 if i % 2 == 0 else -1
            mini.goto_target(
                head=create_head_pose(z=-8, roll=12 * side, yaw=20 * side, mm=True, degrees=True),
                antennas=deg(50, -50),
                duration=0.35,
                method="cartoon",
            )
            mini.goto_target(
                head=create_head_pose(z=8, roll=-5 * side, pitch=-10, mm=True, degrees=True),
                antennas=deg(-50, 50),
                duration=0.35,
                method="cartoon",
            )
        # Big finish: a happy look-around.
        mini.goto_target(
            head=create_head_pose(yaw=30, pitch=-10, degrees=True), antennas=deg(-40, 40), duration=0.5
        )
        mini.goto_target(
            head=create_head_pose(yaw=-30, pitch=-10, degrees=True), antennas=deg(40, -40), duration=0.7
        )
        self.neutral(mini)

    def tell_joke(self, mini: ReachyMini) -> None:
        # Lean in like sharing a secret...
        mini.goto_target(
            head=create_head_pose(x=8, roll=10, pitch=8, mm=True, degrees=True),
            antennas=deg(20, -20),
            duration=0.8,
        )
        mini.goto_target(
            head=create_head_pose(x=8, roll=12, pitch=10, mm=True, degrees=True), duration=0.8
        )
        # ...then giggle! Little quick shakes with wiggly antennas.
        mini.goto_target(head=create_head_pose(pitch=-12, degrees=True), antennas=deg(-30, 30), duration=0.4)
        for _ in range(4):
            mini.goto_target(
                head=create_head_pose(pitch=-12, roll=6, z=4, mm=True, degrees=True),
                antennas=deg(-45, 15),
                duration=0.2,
            )
            mini.goto_target(
                head=create_head_pose(pitch=-12, roll=-6, z=-2, mm=True, degrees=True),
                antennas=deg(-15, 45),
                duration=0.2,
            )
        self.neutral(mini)

    def sleepy_nod(self, mini: ReachyMini) -> None:
        # Antennas droop and the head slowly nods... yawn...
        for depth in (12, 18, 24):
            mini.goto_target(
                head=create_head_pose(pitch=depth, roll=6, degrees=True),
                antennas=deg(70, -70),
                duration=1.4,
                method="ease_in_out",
            )
            mini.goto_target(
                head=create_head_pose(pitch=depth - 10, roll=3, degrees=True),
                antennas=deg(55, -55),
                duration=0.9,
                method="ease_in_out",
            )
        # A cozy little snooze...
        mini.goto_target(
            head=create_head_pose(pitch=28, roll=8, degrees=True),
            antennas=deg(90, -90),
            duration=1.2,
            method="ease_in_out",
        )
        mini.goto_target(head=create_head_pose(pitch=26, roll=6, degrees=True), duration=1.5)
        # Gentle wake-up.
        self.neutral(mini, duration=1.5)

    # ---------- App main loop ----------

    def run(self, reachy_mini: ReachyMini, stop_event: threading.Event) -> None:
        actions: queue.Queue[str] = queue.Queue(maxsize=1)
        state = {"busy": False, "doing": "Ready to play! ⛄"}
        moves = {
            "wave": self.wave_hello,
            "dance": self.happy_dance,
            "joke": self.tell_joke,
            "sleepy": self.sleepy_nod,
        }

        # The web server starts before run(), so the page may load before these
        # routes exist. main.js retries /status until it works.
        assert self.settings_app is not None

        @self.settings_app.get("/status")
        def get_status() -> dict:
            return state

        @self.settings_app.post("/action/{name}")
        def do_action(name: str) -> dict:
            if name not in ACTIONS:
                return {"ok": False, "message": "I don't know that one yet! 🤔"}
            if state["busy"]:
                return {"ok": False, "message": "Reachy is busy, wait a sec! ⏳"}
            try:
                actions.put_nowait(name)
            except queue.Full:
                return {"ok": False, "message": "Reachy is busy, wait a sec! ⏳"}
            state["busy"] = True
            state["doing"] = ACTIONS[name]
            reply = {"ok": True, "message": ACTIONS[name]}
            if name == "joke":
                reply["joke"] = random.choice(WINTER_JOKES)
            return reply

        self.neutral(reachy_mini, duration=1.0)

        while not stop_event.is_set():
            try:
                name = actions.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                moves[name](reachy_mini)
            except Exception as e:  # keep the app alive if one move fails
                self.logger.warning(f"Move '{name}' failed: {e}")
            finally:
                state["busy"] = False
                state["doing"] = "Ready to play! ⛄"

        # Leave Reachy in a calm pose when the app stops.
        self.neutral(reachy_mini, duration=1.0)


if __name__ == "__main__":
    app = WinterCheerBuddy()
    try:
        app.wrapped_run()
    except KeyboardInterrupt:
        app.stop()
