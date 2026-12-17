"""
timers.py - a small SERVICE that runs countdowns in the background.

SERVICE vs SKILL
    A skill (skills/reminders.py) understands language: "set a timer for 5 min".
    This service does the mechanics: count down, then fire. Keeping them apart
    means the clock logic knows nothing about speech, and the speech logic
    knows nothing about threads.

KEY IDEAS
    * threading.Timer runs a function after N seconds on its OWN thread, so the
      main loop keeps listening meanwhile.
    * Several threads touch `_timers`, so every access is guarded by a Lock.
      A lock lets only one thread through at a time (prevents corrupted data).
    * We do NOT call the (slow, speaking) callback while holding the lock,
      otherwise one ringing timer would freeze all others.
    * Timers live in memory: quitting Maybell cancels them (see README).
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Callable

log = logging.getLogger(__name__)


@dataclass
class _Entry:
    message: str          # what to announce when it fires
    ends_at: float        # time.monotonic() value when it fires
    timer: threading.Timer


class TimerManager:
    def __init__(self, on_fire: Callable[[str], None]) -> None:
        # Dependency injection: we are TOLD what to do on firing instead of
        # hard-coding "speak it". Tests pass a list.append; the app passes
        # mouth.announce. Same class, different behaviour, no edits.
        self._on_fire = on_fire
        self._lock = threading.Lock()
        self._timers: dict[int, _Entry] = {}
        self._next_id = 1

    def start(self, seconds: float, message: str) -> int:
        with self._lock:                       # "with" releases the lock for us
            timer_id = self._next_id
            self._next_id += 1
            timer = threading.Timer(seconds, self._fire, args=(timer_id,))
            timer.daemon = True                # daemon thread dies with the program
            self._timers[timer_id] = _Entry(message, time.monotonic() + seconds, timer)
            timer.start()
        return timer_id

    def _fire(self, timer_id: int) -> None:
        with self._lock:
            entry = self._timers.pop(timer_id, None)
        if entry is None:
            return                             # it was cancelled just in time
        try:
            self._on_fire(entry.message)       # outside the lock, on purpose
        except Exception:
            # A crash inside a background thread would die silently. Log it.
            log.exception("Timer callback failed")

    def cancel_all(self) -> int:
        with self._lock:
            entries = list(self._timers.values())
            self._timers.clear()
        for entry in entries:
            entry.timer.cancel()
        return len(entries)

    def remaining(self) -> list[tuple[str, float]]:
        """(message, seconds left) for each active timer, soonest first."""
        now = time.monotonic()
        with self._lock:
            items = [(e.message, max(0.0, e.ends_at - now)) for e in self._timers.values()]
        return sorted(items, key=lambda item: item[1])
