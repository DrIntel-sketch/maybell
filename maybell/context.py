"""
context.py - the "toolbox" handed to every skill.

WHY: Skills need Maybell's memory, timers, etc. Options:
    1. global variables   -> hidden coupling, impossible to test.   (the old code)
    2. import singletons  -> same problem, nicer disguise.
    3. pass a Context in  -> explicit. A skill's inputs are visible in its signature.

When you add a feature that needs a new shared thing (a database, a settings
object...), add one field here and every skill can use it.
"""
from dataclasses import dataclass

from maybell.memory import Memory
from maybell.timers import TimerManager


@dataclass
class Context:
    memory: Memory
    timers: TimerManager
