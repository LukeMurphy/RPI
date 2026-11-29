#!/usr/bin/env python3
"""Print each key pressed, reading straight from the terminal (stdin).

Standard library only. Captures keys only while THIS terminal is focused.
Unix/macOS (uses termios). Stop with Ctrl+C.
"""
import sys
import termios
import tty

# Common escape sequences -> readable names
ESCAPES = {
    "\x1b[A": "up", "\x1b[B": "down", "\x1b[C": "right", "\x1b[D": "left",
    "\x1b[H": "home", "\x1b[F": "end",
    "\x1b[3~": "delete", "\x1b[5~": "pageup", "\x1b[6~": "pagedown",
    "\x7f": "backspace", "\r": "enter", "\n": "enter", "\t": "tab",
    " ": "space", "\x1b": "esc",
}


def read_key(stdin):
    ch = stdin.read(1)
    if ch == "\x1b":  # might be the start of an escape sequence
        seq = ch
        # Arrow/nav keys send a few more bytes; grab them (non-blocking-ish)
        seq += stdin.read(1)
        if seq[-1] == "[":
            seq += stdin.read(1)
            while seq[-1] not in "ABCDHF~":
                seq += stdin.read(1)
        return ESCAPES.get(seq, seq)
    if ch in ESCAPES:
        return ESCAPES[ch]
    if ch == "\x03":  # Ctrl+C
        raise KeyboardInterrupt
    if len(ch) == 1 and ord(ch) < 27:  # other control chars: Ctrl+A..Z
        return f"ctrl+{chr(ord(ch) + 96)}"
    return ch


def main():
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        while True:
            print(read_key(sys.stdin), flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


if __name__ == "__main__":
    main()
