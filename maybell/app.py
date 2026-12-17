"""
app.py - the MAIN LOOP: wires every part together and runs the conversation.

This file is deliberately the only place that knows about ALL the others
("composition root"). Everything else depends on few things. Read run() top to
bottom and you understand the entire life of the program.
"""
import logging
import time

from maybell import config, ears, effects, mouth, ui
from maybell.brain import think
from maybell.context import Context
from maybell.memory import Memory
from maybell.timers import TimerManager


def setup_logging() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=config.LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def run() -> None:
    setup_logging()
    print(f"{ui.CYAN}Waking up {config.ASSISTANT_NAME}...{ui.RESET}")

    # 1. Build the pieces.
    memory = Memory(config.MEMORY_FILE, config.DEFAULT_USER_NAME)
    timers = TimerManager(on_fire=mouth.announce)   # timers will speak via announce()
    ctx = Context(memory=memory, timers=timers)

    # 2. Warm things up (create the hum file, wake the speech engine).
    effects.ensure_hum_file()
    mouth.warm_up()
    mouth.speak(f"Hey {memory.user_name}! I'm ready.")

    # 3. The loop: listen -> think -> speak, until a reply says "end".
    try:
        while True:
            command = ears.listen()
            if not command.strip():
                time.sleep(0.5)    # heard nothing; don't spin the CPU
                continue
            if not config.TEXT_MODE:
                ui.show_user(command)   # in text mode you just typed it yourself

            with effects.Thinking():          # spinner only if this is slow
                reply = think(command, ctx)

            mouth.speak(reply.text)
            if reply.end_session:
                break
    except KeyboardInterrupt:
        print()   # Ctrl-C: leave quietly instead of dumping a traceback
    finally:
        timers.cancel_all()   # `finally` always runs: tidy up however we exit
