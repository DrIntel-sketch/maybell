"""
basics.py - small everyday skills: goodbye, greetings, time, date, jokes, dice.

READING THE PATTERNS
    r"..."   raw string: backslashes are kept for the regex engine.
    \b       a "word boundary". It stops a pattern matching INSIDE a longer
             word: r"\btime\b" matches "what time" but not "sometimes", and
             r"\bbye\b" will not fire on "maybe". The old substring checks
             had exactly that bug.
    ^ and $  start and end of the sentence (used to demand an exact phrase).
    (a|b)    "a or b".   (?:...) is a group we don't need to capture.
"""
import datetime
import random

from maybell.registry import Priority, Reply, skill

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs!",
    "I tried to catch some fog earlier. I mist.",
    "Why did the phone go to school? Because it wanted to be a smart phone!",
    "What do you call a fake noodle? An impasta!",
]


@skill(r"\b(bye|goodbye|good night|go to sleep|exit|quit|shut down|stop listening)\b",
       priority=Priority.FIRST)
def goodbye(match, ctx):
    # end_session=True is how a skill tells the main loop to stop.
    # Note: plain "stop" is NOT here any more, so "stop the timer" works.
    return Reply(f"Catch you later, {ctx.memory.user_name}!", end_session=True)


@skill(r"^(hi|hello|hey|yo)( there| maybell)?$")
def greeting(match, ctx):
    name = ctx.memory.user_name
    return random.choice([
        f"Hey {name}! What's on your mind?",
        f"Hello {name}! Ready whenever you are.",
        "Yo! How can I help?",
    ])


@skill(r"\bhow are you\b")
def how_are_you(match, ctx):
    return f"I am running super fast and feeling sharp today, {ctx.memory.user_name}! How about you?"


@skill(r"\b(who|what) are you\b")
def who_are_you(match, ctx):
    return "I am Maybell, your voice assistant, running right inside Termux on your phone."


@skill(r"\b(what time|the time|time is it)\b")
def current_time(match, ctx):
    now = datetime.datetime.now()
    # %I = hour 01-12, %M = minutes, %p = AM/PM. lstrip("0") turns "03:05 PM"
    # into "3:05 PM", which the voice reads more naturally.
    return f"It is currently {now.strftime('%I:%M %p').lstrip('0')}."


@skill(r"\b(the date|what day|today)\b")
def current_date(match, ctx):
    now = datetime.datetime.now()
    return f"Today is {now:%A, %B} {now.day}, {now.year}."


@skill(r"\bjoke\b")
def tell_joke(match, ctx):
    return random.choice(JOKES)


@skill(r"\b(flip a coin|coin flip)\b")
def flip_coin(match, ctx):
    return f"It landed on {random.choice(['Heads', 'Tails'])}!"


@skill(r"\broll a (die|dice)\b")
def roll_die(match, ctx):
    return f"You rolled a {random.randint(1, 6)}!"
