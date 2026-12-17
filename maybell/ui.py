"""
ui.py - everything that PRINTS to the terminal (colours, labels, spinner).

WHY: if three modules each define their own colour codes, the look drifts.
One module owns "how Maybell looks"; others just call these functions.
"""
CYAN = "\033[96m"
MAGENTA = "\033[95m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
BOLD = "\033[1m"
RESET = "\033[0m"
# These are ANSI escape codes: special character sequences terminals read as
# "switch to this colour". RESET switches back to normal.


def show_status(text: str) -> None:
    print(f"\n{YELLOW}[{text}]{RESET}")


def show_user(text: str) -> None:
    print(f"{BOLD}{CYAN}You:{RESET} {text}")


def show_assistant(text: str) -> None:
    print(f"{BOLD}{GREEN}Maybell:{RESET} {text}")


def show_spinner(frame: str, phrase: str) -> None:
    # "\r" = carriage return: jump to the start of the line and overwrite it.
    # That is how a one-line animation works. flush=True forces it onto the
    # screen immediately instead of waiting in Python's output buffer.
    print(f"\r{BOLD}{CYAN}[{frame}]{RESET} {phrase}          ", end="", flush=True)


def clear_line() -> None:
    print("\r" + " " * 50 + "\r", end="", flush=True)
