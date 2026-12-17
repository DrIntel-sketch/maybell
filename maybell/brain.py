"""
brain.py - turns raw heard text into a Reply.

It does only two jobs: clean the text (normalize) and ask the registry.
All actual abilities live in skills/. This file should stay tiny forever.
"""
from __future__ import annotations

import re

# Importing the skills package runs each skill file, and every `@skill`
# decorator inside registers itself. We import it "for the side effect",
# hence the noqa (tells linters "unused import is intentional").
from maybell import skills  # noqa: F401
from maybell.context import Context
from maybell.registry import Reply, dispatch


def normalize(raw: str) -> str:
    """Make speech-to-text output predictable so patterns can be simple.

    "  Hey Maybell,   What's the TIME?! "  ->  "what's the time"
    """
    text = raw.lower()
    text = re.sub(r"\s+", " ", text).strip(" .,!?;")
    # Drop a leading wake word: "hey maybell, open youtube" -> "open youtube"
    text = re.sub(r"^(?:(?:hey|hi|ok|okay) )?maybell\b[ ,]*", "", text)
    return text or "hello"  # they only said her name -> treat as a greeting


def think(raw: str, ctx: Context) -> Reply:
    command = normalize(raw)
    reply = dispatch(command, ctx)
    if reply is not None:
        return reply
    return Reply(
        f"Sorry {ctx.memory.user_name}, I didn't understand that. "
        "Try asking me the time, a timer, the battery, or what something is."
    )
