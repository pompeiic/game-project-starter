"""Find UI pictures that will look soft: smaller than the size they are drawn at on a 4K screen.

    python check_icons.py icons.json
    python check_icons.py --self-test

icons.json lists each picture with the size it is drawn at on a 1920 x 1080 screen:
    {"ArtSource/UI/sword.png": 64, "ArtSource/UI/banner.png": [480, 120]}
Paths are relative to the JSON file. A 4K screen draws everything twice as large.
"""

import json
import struct
import sys
import tempfile
from pathlib import Path


def size(path):
    head = Path(path).read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    return struct.unpack(">II", head[16:24])


def check(listing, scale=2):
    listing = Path(listing)
    problems = []
    entries = json.loads(listing.read_text("utf-8-sig"))
    for name, drawn in entries.items():
        w, h = drawn if isinstance(drawn, list) else (drawn, drawn)
        try:
            have = size(listing.parent / name)
        except (OSError, ValueError, struct.error) as e:
            problems.append(f"{name}: {e}")
            continue
        if have[0] < w * scale or have[1] < h * scale:
            problems.append(f"{name}: {have[0]} x {have[1]}, needs {w * scale} x {h * scale}")
    return len(entries), problems


def self_test():
    with tempfile.TemporaryDirectory() as d:
        png = lambda n: b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", n, n)
        (Path(d) / "good.png").write_bytes(png(128))
        (Path(d) / "small.png").write_bytes(png(100))
        listing = Path(d) / "icons.json"
        listing.write_text('{"good.png": 64, "small.png": 64, "gone.png": 8}')
        count, problems = check(listing)
        assert count == 3 and len(problems) == 2 and "needs 128 x 128" in problems[0]
    print("PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 2:
        count, problems = check(sys.argv[1])
        print("\n".join("FIX " + p for p in problems) or f"{count} pictures are large enough for 4K")
        sys.exit(1 if problems or not count else 0)
    else:
        sys.exit(__doc__)
