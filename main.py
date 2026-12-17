"""Entry point:  python main.py"""
from maybell.app import run

# This guard means: only run when executed directly, NOT when imported.
# (The old script ran everything on import - impossible to test.)
if __name__ == "__main__":
    run()
