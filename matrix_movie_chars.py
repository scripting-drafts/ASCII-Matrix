#!/usr/bin/env python3
"""
random_ascii_matrix_live.py — real-time mutating ASCII "matrix rain" in the terminal.

Usage:
    python random_ascii_matrix_live.py           # run with defaults
    python random_ascii_matrix_live.py --speed 30 --density 0.02 --seed 42

Controls:
    - Press any key (or Ctrl-C) to quit.
"""
from __future__ import annotations
import curses
import random
import string
import time
import argparse


def run_matrix(stdscr, speed: float, density: float, seed: int | None):
    if seed is not None:
        random.seed(seed)

    curses.curs_set(0)      # hide cursor
    stdscr.nodelay(True)    # non-blocking input
    stdscr.timeout(0)

    curses.start_color()
    curses.use_default_colors()
    # pair 1: dim green, pair 2: bright/white for heads
    curses.init_pair(1, curses.COLOR_GREEN, -1)
    curses.init_pair(2, curses.COLOR_WHITE, -1)

    charset = string.ascii_letters + string.digits + string.punctuation

    # Column state: head row or None, tail length
    rows, cols = stdscr.getmaxyx()
    drops = [None] * cols
    tails = [0] * cols

    frame_delay = max(0.001, 1.0 / max(1.0, speed))

    try:
        while True:
            # handle resize
            new_rows, new_cols = stdscr.getmaxyx()
            if new_cols != cols:
                cols = new_cols
                drops = [None] * cols
                tails = [0] * cols
            rows = new_rows

            for x in range(cols):
                # spawn new drop?
                if drops[x] is None:
                    if random.random() < density:
                        drops[x] = 0
                        tails[x] = random.randint(3, max(3, rows // 3))
                else:
                    head = drops[x]
                    # draw head (bright)
                    if 0 <= head < rows:
                        ch = random.choice(charset)
                        try:
                            stdscr.addstr(head, x, ch, curses.color_pair(2))
                        except curses.error:
                            pass

                    # draw tail (dim green), each tail character is re-randomized every frame for flicker
                    for i in range(1, tails[x]):
                        y = head - i
                        if 0 <= y < rows:
                            ch = random.choice(charset)
                            try:
                                stdscr.addstr(y, x, ch, curses.color_pair(1))
                            except curses.error:
                                pass

                    # clear char beyond tail
                    tail_end = head - tails[x]
                    if 0 <= tail_end < rows:
                        try:
                            stdscr.addstr(tail_end, x, ' ')
                        except curses.error:
                            pass

                    drops[x] += 1
                    # stop this drop when it moves past screen + a little buffer
                    if drops[x] - tails[x] > rows + 5:
                        drops[x] = None

            stdscr.refresh()
            time.sleep(frame_delay)

            # exit on any key
            try:
                c = stdscr.getch()
                if c != -1:
                    break
            except KeyboardInterrupt:
                break

    finally:
        curses.curs_set(1)


def main(argv=None):
    p = argparse.ArgumentParser(description="Real-time mutating ASCII matrix rain")
    p.add_argument("--speed", "-s", type=float, default=25.0,
                   help="Approximate frames per second (higher is faster). Default 25.")
    p.add_argument("--density", "-d", type=float, default=0.02,
                   help="Probability per column per frame to start a new drop (0..1). Default 0.02")
    p.add_argument("--seed", type=int, default=None, help="Optional RNG seed for reproducible behavior")
    args = p.parse_args(argv)

    try:
        curses.wrapper(run_matrix, args.speed, args.density, args.seed)
    except Exception as e:
        # If curses fails (rare on some systems), print error so user sees it.
        print("Exiting matrix: ", e)


if __name__ == "__main__":
    main()