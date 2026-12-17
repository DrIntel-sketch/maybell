"""
effects.py - the "thinking" experience: spinner + heartbeat hum + haptics.

TWO IMPROVEMENTS OVER THE OLD VERSION
    1. The old code played effects while SPEAKING, with hard-coded sleeps
       (every reply took 4+ seconds). Effects belong while Maybell is THINKING
       - that's when you wait. Now `with Thinking():` wraps think().
    2. A grace period: if the answer arrives within THINKING_DELAY seconds
       (almost always), nothing flashes. Effects appear only for slow work,
       like a Wikipedia lookup.

KEY IDEAS
    * Context manager (`with`): __enter__ runs at the start of the block,
      __exit__ ALWAYS runs at the end, even after an error. Perfect for
      "start effects ... guarantee they stop".
    * threading.Event replaces the old `is_thinking` global. It is a safe
      on/off flag between threads, and `event.wait(t)` is a sleep that wakes up
      instantly when the flag is set.
    * One thread drives spinner + vibration + audio, instead of three
      threads to keep in sync.
"""
from __future__ import annotations

import math
import os
import random
import struct
import threading
import time
import wave
from pathlib import Path

from maybell import config, termux, ui

SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
PHRASES = [
    f"{ui.MAGENTA}Hmm...{ui.RESET}",
    f"{ui.CYAN}Taking that in...{ui.RESET}",
    f"{ui.YELLOW}Processing...{ui.RESET}",
    f"{ui.GREEN}Thinking...{ui.RESET}",
]
TICK = 0.08            # redraw the spinner every 80 ms
DUB_OFFSET = 0.16      # the second "dub" thump comes 0.16 s after the first


# ====================================================================
# Generating the heartbeat sound file (pure Python, no libraries)
# ====================================================================
def _hum_samples() -> list[int]:
    """Build the waveform as a list of 16-bit integers.

    Sound is just numbers: a speaker cone moves according to a sample value,
    22,050 times per second. A sine wave of N Hz sounds like a pure tone;
    we stack three (180/270/360 Hz) for a warm chord, then multiply by an
    "envelope" that pulses twice per beat (lub-dub) over a quiet constant bed.
    """
    rate = config.HUM_SAMPLE_RATE
    beat = config.BEAT_SECONDS
    total = int(rate * beat * config.HUM_BEATS)
    samples = []
    for i in range(total):
        t = i / rate
        pos = (t % beat) / beat                                 # 0..1 inside this beat
        lub = math.exp(-((pos - 0.18) ** 2) / 0.006)            # bump centred at 18%
        dub = 0.65 * math.exp(-((pos - 0.36) ** 2) / 0.008)     # softer bump at 36%
        envelope = 0.22 + lub + dub                             # 0.22 = ambient bed
        tone = (
            0.7 * math.sin(2 * math.pi * 180 * t)
            + 0.4 * math.sin(2 * math.pi * 270 * t)
            + 0.2 * math.sin(2 * math.pi * 360 * t)
        )
        samples.append(int(max(-32767, min(32767, tone * envelope * 2600))))
    return samples


def ensure_hum_file(path: Path = config.HUM_FILE) -> None:
    """Create the wav once; reuse it forever after."""
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = _hum_samples()
    tmp = path.with_suffix(".tmp")           # write-then-swap, as in memory.py
    with wave.open(str(tmp), "wb") as wav:
        wav.setnchannels(1)                  # mono
        wav.setsampwidth(2)                  # 2 bytes = 16-bit samples
        wav.setframerate(config.HUM_SAMPLE_RATE)
        # Pack ALL samples in one call ("<h" = little-endian 16-bit int).
        # Much faster than the old one-write-per-sample loop.
        wav.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    os.replace(tmp, path)


# ====================================================================
# The thinking effect
# ====================================================================
class Thinking:
    """Use as:   with Thinking():  reply = think(...)"""

    def __init__(
        self,
        delay: float = config.THINKING_DELAY,
        min_seconds: float = config.THINKING_MIN_SECONDS,
    ) -> None:
        self._delay = delay
        self._min_seconds = min_seconds
        self._started_at = 0.0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def __enter__(self) -> "Thinking":
        if config.TEXT_MODE:                 # no spinner over a typing prompt
            return self
        self._stop.clear()
        self._started_at = time.monotonic()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if self._thread is not None:
            remaining = self._min_seconds - (time.monotonic() - self._started_at)
            if remaining > 0:
                time.sleep(remaining)
            self._stop.set()                 # tell the thread to finish...
            self._thread.join()              # ...and wait until it has
            self._thread = None
        return False                         # False = don't swallow exceptions

    def _run(self) -> None:
        # Wait out the grace period. wait() returns True if stop was set first,
        # meaning the work finished quickly: show nothing at all.
        if self._stop.wait(self._delay):
            return

        phrase = random.choice(PHRASES)
        audio = None
        audio_unavailable = False
        beat_start = time.monotonic()        # monotonic = a clock that never jumps
        lub_done = dub_done = False
        frame = 0
        try:
            while True:
                into_beat = time.monotonic() - beat_start
                if into_beat >= config.BEAT_SECONDS:   # a new beat begins
                    beat_start += config.BEAT_SECONDS
                    into_beat -= config.BEAT_SECONDS
                    lub_done = dub_done = False

                # Haptics: a firm pulse at the beat start, a softer one after.
                if not lub_done:
                    termux.spawn(["termux-vibrate", "-d", "30"])
                    lub_done = True
                elif not dub_done and into_beat >= DUB_OFFSET:
                    termux.spawn(["termux-vibrate", "-d", "20"])
                    dub_done = True

                # Audio: (re)start the hum whenever the previous play finished.
                if not audio_unavailable and (audio is None or audio.poll() is not None):
                    audio = termux.spawn(["play-audio", str(config.HUM_FILE)])
                    audio_unavailable = audio is None   # not installed: stop trying

                ui.show_spinner(SPINNER[frame % len(SPINNER)], phrase)
                frame += 1

                if self._stop.wait(TICK):    # sleep one tick, or wake early on stop
                    break
        finally:
            # `finally` runs no matter how we leave: always silence + tidy up.
            if audio is not None and audio.poll() is None:
                audio.terminate()
            ui.clear_line()
