"""
ears.py - getting the user's words in (speech, or typing in TEXT_MODE).
"""
from maybell import config, termux, ui


def listen() -> str:
    """Block until the user says (or types) something. Returns raw text, or ""."""
    if config.TEXT_MODE:
        try:
            return input("You (type): ")
        except EOFError:          # Ctrl-D / end of piped input
            return "exit"

    ui.show_status("Listening...")
    result = termux.run(["termux-speech-to-text"], timeout=config.LISTEN_TIMEOUT)
    return result.stdout.strip() if result.ok else ""
