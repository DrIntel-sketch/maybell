"""
apps.py - open an Android app by name: "open youtube".
"""
from __future__ import annotations

import re
from difflib import get_close_matches

from maybell import config, termux
from maybell.registry import skill


def find_app(spoken: str) -> str | None:
    """Map what was heard to a known app name, tolerating small mishearings."""
    spoken = re.sub(r"^the ", "", spoken.strip())      # "the youtube app"
    spoken = re.sub(r" app$", "", spoken)
    if spoken in config.APPS:
        return spoken
    # difflib fuzzy matching: "you tube" / "youtub" still finds "youtube".
    close = get_close_matches(spoken, config.APPS.keys(), n=1, cutoff=0.7)
    return close[0] if close else None


@skill(r"^(?:open|launch) (?P<app>.+)$")
def open_app(match, ctx):
    spoken = match.group("app")
    name = find_app(spoken)
    if name is None:
        return f"I don't know how to open {spoken} yet. You can add it in config dot py."
    result = termux.run([
        "am", "start",
        "-a", "android.intent.action.MAIN",
        "-c", "android.intent.category.LAUNCHER",
        "-p", config.APPS[name],
    ])
    # `am` can exit 0 yet print "Error: ..." so we check both.
    if result.ok and "Error" not in result.stdout + result.stderr:
        return f"Opening {name}."
    return f"I couldn't open {name}."
