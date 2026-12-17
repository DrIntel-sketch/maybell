# Maybell

A voice assistant that runs on your Android phone inside [Termux](https://termux.dev).
Pure Python standard library. No pip installs.

## Features

- **Timers & reminders** - "set a timer for 5 minutes", "remind me to call mum in 10 minutes"
- **Phone control** - "what's my battery", "turn on the flashlight", "wifi status"
- **Knowledge lookup** - "what is gravity?" (your own offline answers first, then Wikipedia)
- Also: notes & memory, spoken maths, open apps, time/date, jokes

## Install (Termux)

```bash
pkg install python termux-api play-audio unzip
# Also install the "Termux:API" app from F-Droid and grant microphone permission.
unzip maybell.zip && cd maybell
python main.py
```

Say "goodbye" to quit.

## Develop on a laptop (no phone needed)

```bash
MAYBELL_TEXT_MODE=1 python main.py     # type instead of speak
python -m unittest                     # run the tests
```

## How it works

```
 ears.listen() ──► brain.think() ──► mouth.speak()      (app.py loops these)
                      │
                registry.dispatch()   first matching skill wins
                      │
        skills/  basics · notes · reminders · device · apps · calculator · lookup
                      │ use
              Context (memory, timers)        termux.py (all OS calls)
```

| File | Job |
|---|---|
| `config.py` | all settings and paths |
| `termux.py` | the only place that runs OS commands |
| `registry.py` | `@skill` decorator + dispatcher |
| `brain.py` | clean text, ask the registry |
| `skills/*.py` | one file per ability |
| `timers.py`, `memory.py` | background services / storage |
| `effects.py` | spinner + heartbeat hum + haptics while thinking |
| `app.py` | main loop wiring everything together |

## Add a skill in 3 steps

1. Create `maybell/skills/myskill.py`:
   ```python
   from maybell.registry import skill

   @skill(r"\bwhat's my lucky number\b")
   def lucky(match, ctx):
       return f"Your lucky number is 7, {ctx.memory.user_name}."
   ```
2. Add `myskill` to the import list in `maybell/skills/__init__.py`.
3. Add a test in `tests/`.

Return `None` from a handler to say "not for me" and let the next skill try.
Priorities: `FIRST` (0) < `HIGH` (20) < `NORMAL` (50) < `FALLBACK` (90); lower runs first.

## Known limitations
- Wikipedia asks API users to identify themselves. Set your own with
  `export MAYBELL_USER_AGENT="Maybell/1.0 (https://github.com/your-name)"`
- Timers live in memory; quitting Maybell cancels them.
- Reminders support "in 10 minutes", not clock times like "at 5 pm".
- Maybell can hear her own timer announcement if the mic is open.
- Wikipedia lookups send your topic to Wikipedia.

## Roadmap ideas

Persistent timers, clock-time reminders, wake word, a "help" skill, weather.

## License

MIT
