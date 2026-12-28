"""Check the director's list and show what is still open.

    python requests.py docs/requests.md
    python requests.py --self-test
"""

import re
import sys
from datetime import date
from pathlib import Path

STATES = ("Open", "Working", "Try it", "Done", "Dropped")
OLD_DAYS = 7


def parse(text):
    """Rows as (number, asked, wish, state, note), plus problems in plain words."""
    rows, problems, seen = [], [], set()
    for line in text.splitlines():
        if not re.match(r"\|\s*\d+\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        no = cells[0]
        if len(cells) != 5:
            problems.append(f"{no}: needs 5 columns and no vertical bar in the text")
            continue
        _, asked, wish, state, note = cells
        if no in seen:
            problems.append(f"{no}: number used twice")
        seen.add(no)
        try:
            asked = date.fromisoformat(asked)
        except ValueError:
            problems.append(f"{no}: write the date as YYYY-MM-DD")
            asked = None
        if state not in STATES:
            problems.append(f"{no}: unknown state '{state}'")
        if not wish or not note:
            problems.append(f"{no}: wish or status is empty")
        rows.append((no, asked, wish, state, note))
    if not re.search(r"^Chats read up to: \d{4}-\d{2}-\d{2}", text, re.M):
        problems.append("the line 'Chats read up to: YYYY-MM-DD HH:MM' is missing")
    return rows, problems


def main(path):
    rows, problems = parse(Path(path).read_text("utf-8-sig"))
    still = [r for r in rows if r[3] in ("Open", "Working", "Try it")]
    print(f"{len(still)} of {len(rows)} wishes are not finished")
    for no, asked, wish, state, note in sorted(still, key=lambda r: r[1] or date.min):
        age = (date.today() - asked).days if asked else 0
        mark = f"  waiting {age} days" if age > OLD_DAYS else ""
        print(f"- {no} [{state}] {wish} ({note}){mark}")
    for p in problems:
        print("FIX " + p)
    return 1 if problems else 0


def self_test():
    head = "Chats read up to: 2026-01-31 18:00\n\n| No | Asked | Wish | State | Where it stands |\n|---|---|---|---|---|\n"
    rows, problems = parse(head + "| 1 | 2026-01-30 | Boats turn earlier | Try it | harbor |\n")
    assert len(rows) == 1 and not problems
    bad = "| 1 | 30.1. | Boats | Almost | |\n| 1 | 2026-01-30 | a | b | c | Open |\n"
    assert len(parse(bad)[1]) == 5
    print("PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 2:
        sys.exit(main(sys.argv[1]))
    else:
        sys.exit(__doc__)
