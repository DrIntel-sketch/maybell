"""
config.py - every setting, path and constant lives here.

WHY THIS FILE EXISTS
    If the speech rate is hard-coded in three files, changing it means hunting.
    Here, changing behaviour = editing ONE place. Other modules do
    `from maybell import config` and read e.g. `config.SPEECH_RATE`.

This file only DEFINES values. It never performs actions (except a couple of
cheap checks about the environment).
"""
from __future__ import annotations  # lets us write `X | None` on older Pythons

import os
import shutil
from pathlib import Path

# ---------------------------------------------------------------- identity
ASSISTANT_NAME = "Maybell"
DEFAULT_USER_NAME = "Boss"

# ---------------------------------------------------------------- paths
# pathlib.Path is the modern way to handle file paths: `a / "b"` joins them,
# and it works on every OS. Plain strings with "/" glued together are fragile.
#
# User data (memory, generated sound, logs) lives in ~/.maybell, NOT in the code
# folder. Reason: code gets updated/deleted/pushed to GitHub; user data must not.
# You can relocate it with:  export MAYBELL_HOME=/some/other/folder
DATA_DIR = Path(os.environ.get("MAYBELL_HOME", Path.home() / ".maybell"))
MEMORY_FILE = DATA_DIR / "memory.json"
HUM_FILE = DATA_DIR / "thinking_hum.wav"
LOG_FILE = DATA_DIR / "maybell.log"

# __file__ is the path of THIS file; .parent is its folder (the package folder).
PACKAGE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = PACKAGE_DIR / "data" / "knowledge.json"

# ---------------------------------------------------------------- run mode
# TEXT_MODE = type commands instead of speaking, print instead of talking, no
# vibration. It turns on automatically when Termux's tools are missing (i.e. you
# are on a laptop), or manually:  MAYBELL_TEXT_MODE=1 python main.py
# This is what lets you develop and test Maybell without a phone.
TEXT_MODE = (
    os.environ.get("MAYBELL_TEXT_MODE") == "1"
    or shutil.which("termux-tts-speak") is None
)

# ---------------------------------------------------------------- voice
SPEECH_RATE = 1.15          # 1.0 = normal speed
LISTEN_TIMEOUT = 30         # seconds to wait for you to speak before giving up
THINKING_DELAY = 0.0        # seconds to wait before showing the effect (0 = at once)
THINKING_MIN_SECONDS = 1.5  # once started, keep it going at least this long
TTS_STARTUP_SECONDS = 1.2   # how long the effect plays while Android's speech engine wakes up

# ---------------------------------------------------------------- hum sound
BEAT_SECONDS = 0.85         # length of one "lub-dub" heartbeat
HUM_BEATS = 8               # beats in the generated wav file (~6.8 s)
HUM_SAMPLE_RATE = 22050

# ---------------------------------------------------------------- apps
# spoken name -> Android package name. Find a package with:  pm list packages | grep name
APPS = {
    "youtube": "com.google.android.youtube",
    "settings": "com.android.settings",
    "chrome": "com.android.chrome",
    "whatsapp": "com.whatsapp",
    "play store": "com.android.vending",
}

# ---------------------------------------------------------------- timers
MAX_TIMER_SECONDS = 24 * 60 * 60   # refuse timers longer than a day (see README)

# ---------------------------------------------------------------- network
WIKI_API_URL = "https://en.wikipedia.org/w/api.php"
NETWORK_TIMEOUT = 5          # seconds; never let the internet freeze Maybell
# Wikipedia asks API users to identify themselves. Put your GitHub URL here.
USER_AGENT = os.environ.get(
    "MAYBELL_USER_AGENT",
    "Maybell/1.0 (https://github.com/YOUR_NAME/maybell)",
)

MAX_ANSWER_CHARS = 400       # keep spoken answers short
