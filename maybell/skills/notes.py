"""
notes.py - skills that use MEMORY: your name and your notes.

NOTICE: these functions never open files or touch JSON. They call
`ctx.memory.add_note(...)`. How data is stored is memory.py's business.
"""
from maybell.registry import skill


@skill(r"^my name is (?P<name>.+)$")
def set_name(match, ctx):
    # (?P<name>...) is a NAMED group: read it back with match.group("name").
    name = match.group("name").strip().title()
    ctx.memory.user_name = name          # the setter also saves to disk
    return f"Nice to meet you, {name}! I will remember that."


@skill(r"\b(what is my name|what's my name|who am i)\b")
def get_name(match, ctx):
    return f"You are {ctx.memory.user_name}, my creator!"


@skill(r"^(?:remember(?: that)?|take a note(?: that)?)\s*(?P<note>.*)$")
def add_note(match, ctx):
    note = match.group("note").strip()
    if not note:
        return "What would you like me to remember?"
    ctx.memory.add_note(note)
    return f"Got it, {ctx.memory.user_name}. I saved that to my memory."


@skill(r"\b(my notes|what did i tell you to remember|read (?:my )?notes)\b")
def read_notes(match, ctx):
    notes = ctx.memory.notes
    if not notes:
        return "You haven't asked me to save any notes yet."
    return "Here is what you asked me to remember: " + ". ".join(notes)


@skill(r"\b(clear (?:my )?notes|forget everything)\b")
def clear_notes(match, ctx):
    ctx.memory.clear_notes()
    return "All notes cleared!"
