#!/usr/bin/env python3
"""
random_ascii_mutate.py — real-time mutating ASCII grid (in-place changes, no falling).

Usage:
    python random_ascii_mutate.py            # defaults to full terminal size
    python random_ascii_mutate.py --rows 24 --cols 80 --fps 20 --rate 0.02
Options:
    --rows N        : force N rows (default = terminal height)
    --cols N        : force N cols (default = terminal width)
    --fps F         : frames per second (default 20)
    --rate R        : per-cell mutation probability per frame (0..1). Default 0.02
    --seed S        : optional RNG seed for reproducible behavior
    --charset TEXT  : characters to use (default: printable letters/digits/punct)
Controls:
    q or Ctrl-C     : quit
Example:
    python random_ascii_matrix.py --rows 22 --cols 81 --fps 50 --rate 0.1 --seed 42
"""
from __future__ import annotations
import argparse
import curses
import random
import string
import time
from typing import List


def init_grid(rows: int, cols: int, charset: str) -> List[List[str]]:
    return [[random.choice(charset) for _ in range(cols)] for _ in range(rows)]


def resize_grid(grid: List[List[str]], rows: int, cols: int, charset: str) -> List[List[str]]:
    # Preserve top-left content where possible; fill new cells randomly.
    new = []
    for r in range(rows):
        row = []
        for c in range(cols):
            if r < len(grid) and c < len(grid[0]):
                row.append(grid[r][c])
            else:
                row.append(random.choice(charset))
        new.append(row)
    return new


def run(stdscr, rows_arg, cols_arg, fps, rate, seed, charset):
    if seed is not None:
        random.seed(seed)

    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(0)
    curses.use_default_colors()

    rows_term, cols_term = stdscr.getmaxyx()
    rows = rows_arg or rows_term
    cols = cols_arg or cols_term

    grid = init_grid(rows, cols, charset)
    frame_delay = max(0.001, 1.0 / max(1.0, fps))

    try:
        while True:
            # handle terminal resize
            new_rows, new_cols = stdscr.getmaxyx()
            target_rows = rows_arg or new_rows
            target_cols = cols_arg or new_cols
            if (target_rows, target_cols) != (rows, cols):
                rows, cols = target_rows, target_cols
                grid = resize_grid(grid, rows, cols, charset)
                stdscr.clear()

            # mutate cells in-place
            for r in range(rows):
                # optimize making a single addstr per row where possible
                row_changed = False
                row_chars = list(grid[r])  # copy
                for c in range(cols):
                    if random.random() < rate:
                        row_chars[c] = random.choice(charset)
                        grid[r][c] = row_chars[c]
                        row_changed = True
                if row_changed:
                    try:
                        # write the whole row to avoid many small writes
                        stdscr.addstr(r, 0, ''.join(row_chars)[:cols])
                    except curses.error:
                        # writing to the bottom-right sometimes raises; ignore
                        pass

            stdscr.refresh()

            # exit if user pressed 'q' or any key if you prefer
            t0 = time.time()
            while time.time() - t0 < frame_delay:
                try:
                    ch = stdscr.getch()
                    if ch != -1:
                        if ch in (ord('q'), ord('Q')):
                            return
                    # small sleep to avoid busy loop
                    time.sleep(0.005)
                except KeyboardInterrupt:
                    return

    finally:
        curses.curs_set(1)


def main(argv=None):
    p = argparse.ArgumentParser(description="Real-time in-place mutating ASCII grid")
    p.add_argument("--rows", type=int, default=0, help="Number of rows (0 = terminal height)")
    p.add_argument("--cols", type=int, default=0, help="Number of columns (0 = terminal width)")
    p.add_argument("--fps", type=float, default=20.0, help="Frames per second")
    p.add_argument("--rate", type=float, default=0.02, help="Per-cell mutation probability per frame (0..1)")
    p.add_argument("--seed", type=int, default=None, help="Random seed (optional)")
    p.add_argument("--charset", type=str, default=(string.ascii_letters + string.digits + string.punctuation),
                   help="Characters to use (pass a string; default = letters+digits+punctuation)")
    args = p.parse_args(argv)

    if not (0.0 <= args.rate <= 1.0):
        p.error("rate must be between 0 and 1")

    try:
        curses.wrapper(run, args.rows, args.cols, args.fps, args.rate, args.seed, args.charset)
    except Exception as e:
        # If curses fails to initialize, print an error for the user.
        print("Exiting:", e)


if __name__ == "__main__":
    main()