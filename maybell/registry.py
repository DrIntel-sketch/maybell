"""
registry.py - the MECHANISM that connects spoken commands to skills.

THE BIG IDEA (replaces the old 100-line if-chain)
    A skill = a regex pattern + a handler function. Writing

        @skill(r"\\bjoke\\b")
        def tell_joke(match, ctx): ...

    adds it to a list. dispatch() walks the list and runs the first skill whose
    pattern matches. To add a feature you add a function; you never edit a
    giant if-chain, so you can't accidentally break the other features.

WHAT IS A DECORATOR?
    `@skill(...)` above a function is shorthand for:
        tell_joke = skill(...)(tell_joke)
    i.e. "hand my function to skill(), which records it." Our decorator
    returns the function unchanged, so it still works normally.

PRIORITY
    When two patterns could match the same sentence, the LOWER number wins.
    Ties go to whichever skill was registered first (Python's sort is stable).
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import IntEnum
from typing import Callable

log = logging.getLogger(__name__)


class Priority(IntEnum):
    FIRST = 0       # must always win (e.g. "goodbye")
    HIGH = 20       # specific multi-word features (timers, reminders)
    NORMAL = 50     # most skills
    FALLBACK = 90   # last resort (e.g. Wikipedia lookup)


@dataclass(frozen=True)
class Reply:
    """What a skill answers. `end_session=True` makes the main loop stop."""
    text: str
    end_session: bool = False


# A handler takes (regex match, context) and returns text, a Reply, or None.
# Returning None means "I looked, but this isn't for me" -> try the next skill.
Handler = Callable[..., "str | Reply | None"]


@dataclass(frozen=True)
class Skill:
    name: str
    pattern: re.Pattern
    handler: Handler
    priority: int


_SKILLS: list[Skill] = []


def skill(pattern: str, *, priority: int = Priority.NORMAL):
    """Decorator that registers a function as a skill."""
    compiled = re.compile(pattern)  # compile once now, not on every command

    def decorator(func: Handler) -> Handler:
        _SKILLS.append(Skill(func.__name__, compiled, func, int(priority)))
        _SKILLS.sort(key=lambda s: s.priority)  # stable: keeps registration order on ties
        return func

    return decorator


def registered_skills() -> list[Skill]:
    return list(_SKILLS)


def dispatch(command: str, ctx) -> Reply | None:
    """Find the first skill that wants `command` and return its Reply."""
    for item in _SKILLS:
        match = item.pattern.search(command)
        if match is None:
            continue
        try:
            result = item.handler(match, ctx)
        except Exception:
            # ONE buggy skill must never kill the assistant. Log the full
            # traceback to the log file; tell the user something polite.
            log.exception("Skill %s crashed on %r", item.name, command)
            return Reply("Something went wrong while I was working on that.")
        if result is None:
            continue  # handler declined; keep looking
        return result if isinstance(result, Reply) else Reply(result)
    return None
