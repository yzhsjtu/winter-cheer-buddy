"""Winter Cheer Buddy: a friendly winter helper for Reachy Mini.

A kid-friendly web page (port 8042) has 4 big buttons. Each button makes
Reachy Mini play a cheerful winter chime and do a smooth head + antenna dance.

How it works:
- The web page sends POST /action/<name>.
- The web server puts the action into a queue.
- The run() loop is the ONLY place that moves the robot. It takes one action
  at a time, starts its chime (the sound plays in the background), then plays
  the move step by step with goto_target(), which glides smoothly between poses.
- After every step it updates a "live status" that the web page shows in its
  Live Status badge (GET /status).
"""

import queue
import random
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from reachy_mini import ReachyMini, ReachyMiniApp
from reachy_mini.utils import create_head_pose

SOUNDS_DIR = Path(__file__).resolve().parent / "sounds"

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


@dataclass
class Step:
    """One smooth glide: where the head and antennas go, and how long it takes."""

    label: str  # what the Live Status badge says during this step
    head: dict  # create_head_pose() arguments (degrees, and mm for x/y/z)
    antennas: tuple[float, float] | None  # (right, left) in degrees, None = keep
    duration: float
    method: str = "minjerk"


def S(label, antennas=None, duration=0.5, method="minjerk", **head) -> Step:
    return Step(label, head, antennas, duration, method)


HOME = S("Back to cozy center", antennas=(0, 0), duration=0.8)


def wave_steps() -> list[Step]:
    steps = [S("Perking up to say hi", antennas=(-20, 20), duration=0.6, pitch=-10)]
    for _ in range(3):
        steps.append(S("Waving to the right 👋", (-60, 10), 0.45, "ease_in_out", roll=15, yaw=10, pitch=-8))
        steps.append(S("Waving to the left 👋", (-10, 60), 0.45, "ease_in_out", roll=-15, yaw=-10, pitch=-8))
    return steps + [HOME]


def dance_steps() -> list[Step]:
    steps = []
    for i in range(4):
        side = 1 if i % 2 == 0 else -1
        where = "right" if side > 0 else "left"
        steps.append(S(f"Bouncing down to the {where} 🎶", (50, -50), 0.35, "cartoon", z=-8, roll=12 * side, yaw=20 * side))
        steps.append(S("Hopping up! 🎶", (-50, 50), 0.35, "cartoon", z=8, roll=-5 * side, pitch=-10))
    steps.append(S("Big finish: look right! ✨", (-40, 40), 0.5, yaw=30, pitch=-10))
    steps.append(S("Big finish: look left! ✨", (40, -40), 0.7, yaw=-30, pitch=-10))
    return steps + [HOME]


def joke_steps() -> list[Step]:
    steps = [
        S("Leaning in to share a secret… 🤫", (20, -20), 0.8, x=8, roll=10, pitch=8),
        S("Getting ready for the punchline…", None, 0.8, x=8, roll=12, pitch=10),
        S("Ha! Looking up to laugh 😆", (-30, 30), 0.4, pitch=-12),
    ]
    for _ in range(4):
        steps.append(S("Giggling! 🤭", (-45, 15), 0.2, pitch=-12, roll=6, z=4))
        steps.append(S("Giggling! 🤭", (-15, 45), 0.2, pitch=-12, roll=-6, z=-2))
    return steps + [HOME]


def sleepy_steps() -> list[Step]:
    steps = []
    for n, depth in enumerate((12, 18, 24), start=1):
        steps.append(S(f"Sleepy nod {n}… yawn 🥱", (70, -70), 1.4, "ease_in_out", pitch=depth, roll=6))
        steps.append(S("Trying to stay awake…", (55, -55), 0.9, "ease_in_out", pitch=depth - 10, roll=3))
    steps.append(S("Snoozing… zzz 💤", (90, -90), 1.2, "ease_in_out", pitch=28, roll=8))
    steps.append(S("Snoozing… zzz 💤", None, 1.5, pitch=26, roll=6))
    steps.append(S("Gently waking up ☀️", (0, 0), 1.5))
    return steps


class ShuffleBag:
    """Picks items in a random order with no repeats until every item has
    had a turn - like drawing names from a hat, then refilling the hat.
    When the hat is refilled, the next pick is never the same as the last one."""

    def __init__(self, items: list) -> None:
        self.items = list(items)
        self.bag: list = []
        self.last = None

    def next(self):
        if not self.bag:
            self.bag = random.sample(self.items, len(self.items))
            if len(self.bag) > 1 and self.bag[-1] == self.last:
                # The bag is used from the end, so swap to avoid a back-to-back repeat.
                self.bag[0], self.bag[-1] = self.bag[-1], self.bag[0]
        self.last = self.bag.pop()
        return self.last

    @property
    def played(self) -> int:
        """How many items have played in the current round."""
        return len(self.items) - len(self.bag)


ACTIONS = {
    # name: (what the badge says, emoji, how to build the steps)
    "wave": ("Waving hello", "👋", wave_steps),
    "dance": ("Doing a happy dance", "💃", dance_steps),
    "joke": ("Telling a winter joke", "❄️", joke_steps),
    "sleepy": ("Doing a cozy sleepy nod", "😴", sleepy_steps),
}

IDLE = {
    "busy": False,
    "action": None,
    "title": "Ready to play!",
    "emoji": "⛄",
    "step": "Waiting for a button press",
    "step_index": 0,
    "step_count": 0,
    "chime": False,
}


class WinterCheerBuddy(ReachyMiniApp):
    # Keep the host 0.0.0.0 so the page also opens from other devices on the network.
    custom_app_url: str | None = "http://0.0.0.0:8042"
    # "local" connects cleanly to our simulator (no WebRTC needed).
    request_media_backend: str | None = "local"

    def play_chime(self, mini: ReachyMini, name: str) -> bool:
        """Start the chime for this action. Returns True if it started.

        play_sound() returns right away and the sound plays in the background,
        so Reachy can move while the chime rings. If there's no speaker, we
        just skip the sound - the moves still work.
        """
        try:
            mini.media.play_sound(str(SOUNDS_DIR / f"chime_{name}.wav"))
            return True
        except Exception as e:
            self.logger.warning(f"Could not play chime '{name}': {e}")
            return False

    def play_steps(self, mini: ReachyMini, steps: list[Step], status: dict, stop_event: threading.Event) -> None:
        status["step_count"] = len(steps)
        for i, step in enumerate(steps, start=1):
            if stop_event.is_set():
                return
            status["step"] = step.label
            status["step_index"] = i
            mini.goto_target(
                head=create_head_pose(**step.head, mm=True, degrees=True),
                antennas=None if step.antennas is None else np.deg2rad(step.antennas),
                duration=step.duration,
                method=step.method,
            )

    def go_home(self, mini: ReachyMini, duration: float = 1.0) -> None:
        mini.goto_target(head=create_head_pose(), antennas=np.zeros(2), duration=duration)

    # ---------- App main loop ----------

    def run(self, reachy_mini: ReachyMini, stop_event: threading.Event) -> None:
        actions: queue.Queue[str] = queue.Queue()
        lock = threading.Lock()  # so two quick taps can't both start a move
        status = dict(IDLE, step="Waking up…")
        status["busy"] = True
        started = time.time()
        # Surprise Me picks moves from one hat, and every joke (from Surprise Me
        # or the joke button) comes from another, so nothing repeats too soon.
        surprise_moves = ShuffleBag(list(ACTIONS))
        jokes = ShuffleBag(WINTER_JOKES)

        # The web server starts before run(), so the page may load before these
        # routes exist. main.js keeps retrying /status until it works.
        assert self.settings_app is not None

        @self.settings_app.get("/status")
        def get_status() -> dict:
            return dict(status, uptime_s=round(time.time() - started))

        @self.settings_app.post("/action/{name}")
        def do_action(name: str) -> dict:
            surprise = name == "surprise"
            if name not in ACTIONS and not surprise:
                return {"ok": False, "message": "I don't know that one yet! 🤔"}
            with lock:
                if status["busy"]:
                    return {"ok": False, "message": "Reachy is busy, wait a sec! ⏳"}
                reply: dict = {"ok": True}
                if surprise:
                    name = surprise_moves.next()
                    title, emoji, _ = ACTIONS[name]
                    count = f"{surprise_moves.played} of {len(ACTIONS)}"
                    title = f"Surprise {count}: {title}"
                    emoji = f"🎁{emoji}"
                    reply["surprise"] = {"move": name, "round": count}
                else:
                    title, emoji, _ = ACTIONS[name]
                if surprise or name == "joke":
                    reply["joke"] = jokes.next()
                status.update(
                    busy=True, action=name, title=title, emoji=emoji,
                    step="Getting ready…", step_index=0, step_count=0, chime=False,
                )
                actions.put(name)
            reply["message"] = f"{title}! {emoji}"
            return reply

        self.go_home(reachy_mini)
        status.update(IDLE)

        while not stop_event.is_set():
            try:
                name = actions.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                status["chime"] = self.play_chime(reachy_mini, name)
                self.play_steps(reachy_mini, ACTIONS[name][2](), status, stop_event)
            except Exception as e:  # keep the app alive if one move fails
                self.logger.warning(f"Move '{name}' failed: {e}")
            finally:
                with lock:
                    status.update(IDLE)

        # Leave Reachy in a calm pose when the app stops.
        status.update(IDLE, busy=True, title="Saying goodbye", emoji="👋", step="Going back to center")
        self.go_home(reachy_mini)


if __name__ == "__main__":
    app = WinterCheerBuddy()
    try:
        app.wrapped_run()
    except KeyboardInterrupt:
        app.stop()
