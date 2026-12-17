"""
memory.py - what Maybell remembers between runs (your name and your notes).

KEY IDEAS
    * A class owns its data. Nobody else touches the JSON file or the dict;
      they call methods like `add_note()`. If you later switch from a JSON file
      to SQLite, only this file changes.
    * Saving is ATOMIC: write to a temp file, then swap it in. If the phone dies
      mid-write you keep the old good file instead of a half-written broken one.
    * A corrupt file must never crash startup.
"""
from __future__ import annotations

import copy
import json
import logging
import os
from pathlib import Path

# Each module gets its own logger named after itself. Messages go to the log
# file set up in app.py - far better than print() for things you debug later.
log = logging.getLogger(__name__)


class Memory:
    def __init__(self, path: Path, default_name: str = "Boss") -> None:
        self._path = Path(path)
        # The leading underscore is a convention: "private, don't touch from outside".
        self._defaults = {"user_name": default_name, "notes": []}
        self._data = self._load()

    # ------------------------------------------------------------ loading
    def _load(self) -> dict:
        # deepcopy so edits to our data never change the defaults template.
        data = copy.deepcopy(self._defaults)
        if not self._path.exists():
            return data
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                raise ValueError("memory file is not a JSON object")
            data.update(loaded)  # saved values override defaults; new keys survive
            if not isinstance(data["notes"], list):
                data["notes"] = []
        except (OSError, ValueError) as exc:  # JSONDecodeError is a ValueError
            # Don't crash and don't silently delete: keep the bad file aside.
            log.warning("Memory file unreadable (%s); starting fresh.", exc)
            try:
                os.replace(self._path, self._path.with_suffix(".corrupt"))
            except OSError:
                pass
            return copy.deepcopy(self._defaults)
        return data

    # ------------------------------------------------------------ saving
    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        os.replace(tmp, self._path)  # atomic swap: all-or-nothing

    # ------------------------------------------------------------ public API
    @property
    def user_name(self) -> str:
        return self._data["user_name"]

    @user_name.setter
    def user_name(self, value: str) -> None:
        # A property setter lets callers write `memory.user_name = "Ada"` and
        # we still get to save automatically.
        self._data["user_name"] = value
        self.save()

    @property
    def notes(self) -> list[str]:
        return list(self._data["notes"])  # a copy, so callers can't mutate ours

    def add_note(self, note: str) -> None:
        self._data["notes"].append(note)
        self.save()

    def clear_notes(self) -> None:
        self._data["notes"] = []
        self.save()
