"""Make the 4 winter chime sounds used by Winter Cheer Buddy.

Each chime is a few soft "bell" notes. A bell sound is a mix of sine waves
(a main note plus a few higher "sparkle" tones) that fade away over time.

Run from the app folder:
    python tools/make_chimes.py
It writes WAV files into winter_cheer_buddy/sounds/.
"""

import wave
from pathlib import Path

import numpy as np

RATE = 22050  # samples per second (plenty for chimes, keeps files small)
OUT_DIR = Path(__file__).resolve().parent.parent / "winter_cheer_buddy" / "sounds"

# Note name -> frequency in Hz
NOTES = {
    "C5": 523.25, "E5": 659.25, "G5": 783.99, "A5": 880.00,
    "C6": 1046.50, "D6": 1174.66, "E6": 1318.51, "G6": 1567.98, "C7": 2093.00,
}


def bell(freq: float, length: float, loud: float = 1.0) -> np.ndarray:
    """One bell note that rings and fades."""
    t = np.arange(int(RATE * length)) / RATE
    # Main tone + bell-like overtones, each fading at its own speed.
    tone = (
        1.00 * np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.0)
        + 0.45 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-t * 6.0)
        + 0.20 * np.sin(2 * np.pi * freq * 5.40 * t) * np.exp(-t * 10.0)
    )
    attack = np.minimum(t / 0.004, 1.0)  # tiny fade-in so there's no click
    return loud * tone * attack


def melody(notes: list[tuple[str, float, float]], tail: float = 1.2) -> np.ndarray:
    """notes = [(name, start_time_s, loudness), ...]"""
    total = max(start for _, start, _ in notes) + tail
    out = np.zeros(int(RATE * total))
    for name, start, loud in notes:
        note = bell(NOTES[name], tail, loud)
        i = int(RATE * start)
        out[i : i + len(note)] += note[: len(out) - i]
    out /= np.max(np.abs(out))  # normalize
    fade = np.minimum((len(out) - np.arange(len(out))) / (RATE * 0.05), 1.0)
    return out * fade * 0.7  # leave some headroom


CHIMES = {
    # Rising "hel-lo!" greeting
    "wave": melody([("G5", 0.00, 0.9), ("C6", 0.18, 0.9), ("E6", 0.36, 1.0)]),
    # Quick happy sparkly arpeggio, twice
    "dance": melody(
        [("C6", 0.00, 0.8), ("E6", 0.11, 0.8), ("G6", 0.22, 0.9), ("C7", 0.33, 1.0),
         ("G6", 0.55, 0.7), ("C7", 0.66, 1.0)]
    ),
    # Little "ba-dum-ting!" for the punchline
    "joke": melody([("E6", 0.00, 0.8), ("D6", 0.15, 0.8), ("G6", 0.40, 1.0), ("C7", 0.40, 0.6)]),
    # Soft, slow, falling lullaby
    "sleepy": melody(
        [("G5", 0.00, 0.6), ("E5", 0.45, 0.55), ("C5", 0.90, 0.5)], tail=1.6
    ) * 0.6,
}


def save(name: str, samples: np.ndarray) -> None:
    path = OUT_DIR / f"chime_{name}.wav"
    pcm = (samples * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(pcm.tobytes())
    print(f"wrote {path.name} ({len(pcm) / RATE:.1f}s)")


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, samples in CHIMES.items():
        save(name, samples)
