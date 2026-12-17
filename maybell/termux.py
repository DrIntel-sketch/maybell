"""
termux.py - the ONLY place Maybell talks to the operating system.

WHY: Every `termux-...` command (battery, torch, speech...) is an external
program. If skills called `subprocess` directly we would repeat error handling
everywhere, and tests could never run on a laptop. Funnel it all through here:

    * errors are handled once (callers never need try/except)
    * tests can replace `termux.run` with a fake
    * if Android changes something, we fix ONE file

This idea is called a "boundary" or "adapter": isolate the messy outside world
behind a small, clean interface.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class CommandResult:
    """What came back from running a command. `frozen` = cannot be modified."""
    returncode: int
    stdout: str = ""
    stderr: str = ""

    @property
    def ok(self) -> bool:
        # By Unix convention, exit code 0 means success.
        return self.returncode == 0


def run(cmd: list[str], *, input_text: str | None = None, timeout: float = 10) -> CommandResult:
    """Run a command, wait for it, and NEVER raise. Always returns a result.

    The bare `*` means everything after it must be passed by keyword:
    run(cmd, timeout=5) is allowed, run(cmd, "x", 5) is not. It prevents
    mixing up arguments.
    """
    try:
        done = subprocess.run(
            cmd,
            input=input_text,
            capture_output=True,   # grab stdout/stderr instead of printing them
            text=True,             # give us str, not bytes
            encoding="utf-8",
            errors="replace",
            timeout=timeout,       # kill it if it hangs
        )
    except FileNotFoundError:
        # The program isn't installed. 127 is the shell's "command not found".
        return CommandResult(127, "", f"command not found: {cmd[0]}")
    except subprocess.TimeoutExpired:
        return CommandResult(124, "", "timed out")  # 124 = GNU `timeout` convention
    return CommandResult(done.returncode, done.stdout, done.stderr)


def run_json(cmd: list[str], *, timeout: float = 10) -> dict | None:
    """Run a command that prints JSON and return it as a dict (None on failure)."""
    result = run(cmd, timeout=timeout)
    if not result.ok:
        return None
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def spawn(cmd: list[str]) -> subprocess.Popen | None:
    """Start a command in the BACKGROUND and return immediately.

    run()   = start and wait  (like calling a function)
    spawn() = start and carry on (like starting a thread). Used for the hum
    and vibration, which must not block.
    """
    try:
        return subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except OSError:  # FileNotFoundError is a kind of OSError
        return None
