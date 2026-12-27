#!/usr/bin/env python3
"""lines.py: a task's figures file, one item per line (run 7e, item 27).

An AI's file reader cuts a long line short (Claude Code's Read stops at a
few thousand characters), and an AI that could not see a whole file ran
Python to read it, which met an approval screen. So every file a task
hands over is written with each key and each list item on a line of its
own: readable in full with no command. JSON on stdin comes out the same
JSON, only laid out; anything that is not JSON passes through unchanged,
so a figure that failed still says what it says.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True

import names as filenames


def main():
    text = sys.stdin.read()
    try:
        doc = json.loads(text)
    except ValueError:
        sys.stdout.write(text)
        return 0
    print(filenames.json_text(doc, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
