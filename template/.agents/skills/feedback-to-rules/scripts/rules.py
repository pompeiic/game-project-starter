"""Look up, check and calibrate the rules made from the director's feedback.

    python rules.py for motion docs/director-rules.md
    python rules.py check docs/director-rules.md
    python rules.py repeats docs/requests.md docs/director-rules.md
    python rules.py limit --bad 36 --good 20 18
    python rules.py --self-test
"""

import re
import sys
from pathlib import Path

STATES = ("Measured", "By eye", "Paused")
ROW_MAX, AREA_MAX = 600, 10
AGAIN = re.compile(r"\basked (again|repeatedly|twice)\b|\brepeated (since|from|through|on|and|\d)", re.I)


def cells(text, count):
    """Numbered table rows with the right number of columns, and the numbers of the broken ones."""
    good, bad = [], []
    for line in text.splitlines():
        if re.match(r"\|\s*\d+\s*\|", line):
            row = [c.strip() for c in line.strip().strip("|").split("|")]
            (good if len(row) == count else bad).append(row)
    return good, [row[0] for row in bad]


def problems(text):
    rows, broken = cells(text, 7)
    out = [f"{no}: needs 7 columns and no vertical bar in the text" for no in broken]
    seen, areas = set(), {}
    for no, area, rule, source, check, proof, state in rows:
        if no in seen:
            out.append(f"{no}: number used twice")
        seen.add(no)
        size = len(rule) + len(check) + len(proof)
        if size > ROW_MAX:
            out.append(f"{no}: {size} characters. Keep the rule, one check and one proof, and move the cases to docs/rules/{no}.md")
        if state != "Paused":
            areas[area.lower()] = areas.get(area.lower(), 0) + 1
        if state not in STATES:
            out.append(f"{no}: unknown state '{state}'")
        if not (area and rule and source and proof):
            out.append(f"{no}: area, rule, from or proof is empty")
        if state != "Paused" and not check:
            out.append(f"{no}: nothing checks this rule")
        if state == "Measured" and "`" not in check:
            out.append(f"{no}: Measured needs the command in backticks")
        if state == "Measured" and not ("caught" in proof and "passed" in proof):
            out.append(f"{no}: Measured needs proof that it caught the rejected version and passed an approved one")
    out += [f"{area}: {n} active rules, at most {AREA_MAX}. Merge similar ones or pause those that caught nothing" for area, n in areas.items() if n > AREA_MAX]
    return out


def repeats(requests, rules):
    """Wishes the director repeated that no rule covers and nobody marked as 'No rule'."""
    covered = set()
    for row in cells(rules, 7)[0]:
        covered |= set(re.findall(r"\d+", re.sub(r"\d{4}-\d{2}-\d{2}", "", row[3])))
    for line in re.findall(r"^No rule:(.*)$", rules, re.M):
        covered |= set(re.findall(r"\d+", line))
    return [r for r in cells(requests, 5)[0] if AGAIN.search(r[4]) and r[3] != "Dropped" and r[0] not in covered]


def limit(bad, good):
    """A limit between rejected and approved values, or None when they overlap."""
    if min(bad) > max(good):
        return "at most", (min(bad) + max(good)) / 2
    if max(bad) < min(good):
        return "at least", (max(bad) + min(good)) / 2
    return None


def numbers(args, name):
    values = []
    for a in args[args.index(name) + 1:]:
        if a.startswith("--"):
            break
        values.append(float(a))
    if not values:
        raise ValueError(name)
    return values


def read(path):
    return Path(path).read_text("utf-8-sig")


def main(args):
    if args[0] == "for" and len(args) == 3:
        text = read(args[2])
        rows = [r for r in cells(text, 7)[0] if r[1].lower() in (args[1].lower(), "all") and r[6] != "Paused"]
        for no, _, rule, _, check, _, state in rows:
            print(f"- {no} [{state}] {rule}\n    {check}")
        areas = sorted({r[1] for r in cells(text, 7)[0]})
        print(f"{len(rows)} rules for {args[1]}. Areas in the file: {', '.join(areas) or 'none yet'}")
        return 0
    if args[0] == "check" and len(args) == 2:
        text = read(args[1])
        rows, found = cells(text, 7)[0], problems(text)
        print(f"{len(rows)} rules, {sum(r[6] == 'Measured' for r in rows)} measured")
        for p in found:
            print("FIX " + p)
        return 1 if found else 0
    if args[0] == "repeats" and len(args) == 3:
        rows = repeats(read(args[1]), read(args[2]) if Path(args[2]).is_file() else "")
        print(f"{len(rows)} repeated wishes without a rule")
        for no, _, wish, state, note in rows:
            print(f"- {no} [{state}] {wish} ({note})")
        return 0
    if args[0] == "limit" and "--bad" in args and "--good" in args:
        bad, good = numbers(args, "--bad"), numbers(args, "--good")
        found = limit(bad, good)
        if not found:
            print("No limit fits: rejected and approved values overlap. Measure something else or make it a By eye rule.")
            return 1
        print(f"{found[0]} {found[1]:g}")
        if len(bad) + len(good) < 5:
            print("Few samples: a first guess. Add later verdicts and run this again.")
        return 0
    sys.exit(__doc__)


def self_test():
    row = "| {} | motion | Feet stay put | {} | {} | {} | {} |\n"
    fine = row.format(1, "40, 52", "`feet.py`", "caught v3, passed v5", "Measured")
    assert not problems(fine)
    assert len(problems(row.format(1, "40", "feet", "looks fine", "Measured"))) == 2
    assert len(problems(row.format(1, "40", "", "x", "Sure"))) == 2
    assert problems(fine + fine) == ["1: number used twice"]
    assert "docs/rules/1.md" in problems(row.format(1, "40", "x" * 700, "x", "By eye"))[0]
    assert "motion: 11" in problems("".join(row.format(i, "40", "a", "x", "By eye") for i in range(11)))[0]
    ask = "| {} | 2026-01-30 | Feet | Open | {} |\n"
    wishes = (ask.format(40, "Asked again 2026-01-31") + ask.format(41, "Repeated 23 Jan") + ask.format(42, "Check repeated hits")
              + ask.format(43, "asked repeatedly") + ask.format(20, "asked twice"))
    assert [r[0] for r in repeats(wishes, "No rule: 43\n" + fine)] == ["41", "20"]
    assert [r[0] for r in repeats(wishes, row.format(1, "2026-01-20", "a.png", "x", "By eye"))] == ["40", "41", "43", "20"]
    assert limit([36], [20, 18]) == ("at most", 28) and limit([24], [61, 56]) == ("at least", 40)
    assert limit([36, 29], [20, 30]) is None
    print("PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) > 1:
        sys.exit(main(sys.argv[1:]))
    else:
        sys.exit(__doc__)
