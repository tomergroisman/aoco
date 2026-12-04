# aoco

An interactive Advent of Code helper for downloading puzzle input and running Python solutions locally. It records answers in the project; it does **not** submit them to Advent of Code.

## Install

Requires Python 3.12 or newer. From this repository:

```sh
python -m pip install .
```

## Get started

Run `aoco` from the directory where you want to keep your solutions. On first run, enter the challenge year and your Advent of Code session cookie value. Find the `session` cookie in your browser's developer tools while signed in to [Advent of Code](https://adventofcode.com/). Treat it like a password: `.storage` contains it in plain text, so keep that file private and out of version control.

Choose a day from the menu, or run `aoco --day 5` to select it directly. The first run creates `template.py` and `days/day5/`, downloads `input.txt`, and creates `input.test.txt` and `solution.py`. Put example input in `input.test.txt` and implement `part_1` and `part_2` in the solution. The last non-empty line printed to stdout is the answer; stdout and stderr stream under OUTPUT while the solution runs; the final answer is shown separately after it exits. ANSI colors remain visible, and only the answer text is recorded. Print the answer last, after any diagnostic output. The CLI runs the test input first, then the real input when you confirm. Confirming a real-input result records it locally and advances to the next part. Changes to the solution or either input file stop a running solution and rerun the current stage, including while the confirmation is displayed. If the solution fails, its output and traceback stay visible until you edit a watched file. Declining waits for an edit; press Ctrl+C to quit.

Run `aoco --init` to update the session and year. Existing templates and day files are preserved. Use a separate project directory for each year; recorded answers are scoped to the project directory, not the configured year.
