"""Shared test setup: build a Context that touches no real files or phone."""
import tempfile
from pathlib import Path

from maybell.context import Context
from maybell.memory import Memory
from maybell.timers import TimerManager


def make_context():
    tmp = tempfile.mkdtemp()
    fired = []
    ctx = Context(
        memory=Memory(Path(tmp) / "memory.json"),
        timers=TimerManager(on_fire=fired.append),
    )
    return ctx, fired
