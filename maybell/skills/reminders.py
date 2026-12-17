"""
reminders.py - FEATURE 1: timers and reminders.

    "set a timer for 5 minutes"            "remind me to call mum in 10 minutes"
    "how long is left on my timer"         "cancel my timers"

TWO LAYERS
    parse_duration()/format_duration()  pure functions: text <-> seconds.
                                        No side effects -> trivial to test.
    the @skill functions                glue: call the parser, then ask
                                        ctx.timers (the service) to do the work.
Separating "pure logic" from "side effects" is the single best habit for
writing code you can test.
"""
from __future__ import annotations

import re

from maybell import config
from maybell.registry import Priority, skill

# --------------------------------------------------------------------------
# Parsing "1 hour 30 minutes" into seconds
# --------------------------------------------------------------------------
NUMBER_WORDS = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fifteen": 15,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
}
UNIT_SECONDS = {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600, "hr": 3600}

# Build the "number" part of the regex from the dict so there is ONE source of
# truth. Longest words first so "fifteen" isn't cut short by "five"-like prefixes.
_WORDS = "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))
_DURATION = re.compile(
    rf"\b(?P<num>\d+(?:\.\d+)?|{_WORDS})\s*(?P<unit>seconds?|secs?|minutes?|mins?|hours?|hrs?)\b"
)
_HALF_HOUR = re.compile(r"\bhalf (?:an )?hour\b")


def parse_duration(text: str) -> float | None:
    """'1 hour 30 minutes' -> 5400.0   |   'half an hour' -> 1800.0   |   no time -> None"""
    total = 0.0
    if _HALF_HOUR.search(text):
        total += 1800
        text = _HALF_HOUR.sub("", text)   # remove it so "an hour" isn't counted again
    for m in _DURATION.finditer(text):    # finditer = every non-overlapping match
        raw = m.group("num")
        number = NUMBER_WORDS[raw] if raw in NUMBER_WORDS else float(raw)
        unit = m.group("unit").rstrip("s")   # "minutes" -> "minute"
        total += number * UNIT_SECONDS[unit]
    return total if total > 0 else None


def format_duration(seconds: float) -> str:
    """5400 -> '1 hour and 30 minutes'. Written for the VOICE, not for display."""
    seconds = int(round(seconds))
    hours, rest = divmod(seconds, 3600)   # divmod gives (quotient, remainder)
    minutes, secs = divmod(rest, 60)
    parts = []
    for value, word in ((hours, "hour"), (minutes, "minute"), (secs, "second")):
        if value:
            parts.append(f"{value} {word}{'' if value == 1 else 's'}")
    if not parts:
        return "0 seconds"
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _check_range(seconds: float) -> str | None:
    """Return an error sentence if the duration is unusable, else None."""
    if seconds > config.MAX_TIMER_SECONDS:
        return "That is longer than I can keep track of. The maximum is 24 hours."
    return None


# --------------------------------------------------------------------------
# Skills. Order matters (same priority = definition order): cancel and list
# are checked BEFORE the general "timer" skill so "cancel my timer" doesn't
# create a timer.
# --------------------------------------------------------------------------
@skill(r"\b(?:cancel|stop|clear|delete|remove)\b.*\b(?:timers?|reminders?)\b",
       priority=Priority.HIGH)
def cancel_timers(match, ctx):
    count = ctx.timers.cancel_all()
    if count == 0:
        return "You don't have any timers running."
    return f"Cancelled {count} timer{'' if count == 1 else 's'}."


@skill(r"\b(?:how long|how much time|what|which|list|any)\b.*\b(?:timers?|reminders?)\b"
       r"|\b(?:timers?|reminders?)\b.*\b(?:left|running|active)\b",
       priority=Priority.HIGH)
def list_timers(match, ctx):
    active = ctx.timers.remaining()
    if not active:
        return "You don't have any timers running."
    soonest = format_duration(active[0][1])
    if len(active) == 1:
        return f"You have one timer. It rings in {soonest}."
    return f"You have {len(active)} timers. The next one rings in {soonest}."


@skill(r"\btimer\b", priority=Priority.HIGH)
def set_timer(match, ctx):
    seconds = parse_duration(match.string)   # match.string = the whole command
    if seconds is None:
        return "How long should the timer be? For example: set a timer for 5 minutes."
    problem = _check_range(seconds)
    if problem:
        return problem
    nice = format_duration(seconds)
    ctx.timers.start(seconds, f"Your {nice} timer is done.")
    return f"Okay, timer set for {nice}."


# `.+` is GREEDY: it grabs as much as possible, then backtracks. So in
# "remind me to turn in the report in 5 minutes" the LAST " in " splits
# what/when, which is exactly what we want.
@skill(r"^remind me (?:to |about |that )?(?P<what>.+)\s+(?:in|after)\s+(?P<when>.+)$",
       priority=Priority.HIGH)
def set_reminder(match, ctx):
    seconds = parse_duration(match.group("when"))
    if seconds is None:
        return "When should I remind you? For example: remind me to stretch in 20 minutes."
    problem = _check_range(seconds)
    if problem:
        return problem
    what = match.group("what").strip()
    ctx.timers.start(seconds, f"Reminder: {what}.")
    return f"Okay, I will remind you to {what} in {format_duration(seconds)}."
