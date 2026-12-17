"""
mouth.py - getting Maybell's words out (speech, or printing in TEXT_MODE).
"""
import threading
from maybell import config, effects, termux, ui


def _tts(text: str) -> None:
    """Speak and WAIT until finished (termux-tts-speak blocks until it's done)."""
    # We feed the text through stdin ("input_text") instead of as an argument:
    # no problems with text starting with "-" or very long text.
    termux.run(
        ["termux-tts-speak", "-r", str(config.SPEECH_RATE)],
        input_text=text,
        timeout=120,
    )


def warm_up() -> None:
    """The first TTS call is slow while Android loads the engine. Pay that cost
    at startup (silently) instead of on the first real answer."""
    if not config.TEXT_MODE:
        termux.run(["termux-tts-speak"], input_text=" ", timeout=30)


def speak(text: str) -> None:
    ui.show_assistant(text)       # print first so the text appears as she talks
    if config.TEXT_MODE:
        return

    # Start speaking on a background thread, because _tts() blocks until done.
    speaker = threading.Thread(target=_tts, args=(text,))
    speaker.start()

    # Meanwhile, show the effects while the speech engine wakes up.
    with effects.Thinking(delay=0.0, min_seconds=0.0):
        speaker.join(timeout=config.TTS_STARTUP_SECONDS)

    speaker.join()                # now wait for the rest of the speech

def announce(text: str) -> None:
    """For things that happen BY THEMSELVES (timers). Runs on a background
    thread: speak, plus a notification and a long buzz so you notice even if
    the phone is in your pocket."""
    print()  # the main loop may be sitting at a prompt; start a fresh line
    ui.show_assistant(text)
    if config.TEXT_MODE:
        return
    termux.run(["termux-notification", "--title", config.ASSISTANT_NAME, "--content", text])
    termux.run(["termux-vibrate", "-d", "600"])
    _tts(text)
