"""Look at effect or animation films the same way every time. Needs ffmpeg, numpy and Pillow.

    python film.py contact clip.mp4 --hit 2.8 --out contact.jpg        every frame around a hit
    python film.py sheet clip.mp4 --every 0.25 --out sheet.jpg         the whole arc
    python film.py compare old.mp4 new.mp4 ref.mp4 --at 1 2.8 --out c.jpg   one row per film
    python film.py pops clip.mp4                                       parts that jump for a single frame

A calm film has no pops. Shake and flashes also count as pops, so look at the frame before you fix it.
Sheets are for composition and timing. Whether it flows, only playback shows.
"""

import argparse
import subprocess
import sys

import numpy as np

FPS = 30


def load(path, width=640):
    size = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout.strip().split(",")
    h = int(round(width * int(size[1]) / int(size[0]) / 2) * 2)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={width}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, width, 3)


def tiles(rows, out, columns):
    from PIL import Image, ImageDraw

    w, h = rows[0][1].shape[1], max(f.shape[0] for _, f in rows)
    page = Image.new("RGB", (w * columns, h * -(-len(rows) // columns)))
    for i, (label, frame) in enumerate(rows):
        picture = Image.fromarray(frame)
        ImageDraw.Draw(picture).text((8, 6), label, fill="white", stroke_width=2, stroke_fill="black")
        page.paste(picture, (i % columns * w, i // columns * h))
    page.save(out, quality=90)
    print(out, page.size)


def pops(frames, block=32, least=0.035, ratio=3.0):
    """Blocks that differ from both neighbours while those agree with each other."""
    f = frames.astype(np.float32).mean(3) / 255
    n, h, w = f.shape
    f = f[:, : h // block * block, : w // block * block]
    cell = lambda a: np.abs(a).reshape(len(a), h // block, block, w // block, block).mean((2, 4))  # noqa: E731
    step, skip = cell(np.diff(f, axis=0)), cell(f[2:] - f[:-2])
    odd = np.minimum(step[:-1], step[1:])
    bad = (odd > least) & (odd > ratio * skip)
    return [(i + 1, int(bad[i].sum())) for i in range(n - 2) if bad[i].sum() >= 3]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("mode", choices=["contact", "sheet", "compare", "pops"])
    a.add_argument("files", nargs="+")
    a.add_argument("--hit", type=float)
    a.add_argument("--at", type=float, nargs="+")
    a.add_argument("--every", type=float, default=0.25)
    a.add_argument("--columns", type=int)
    a.add_argument("--out")
    q = a.parse_args()
    if q.mode != "pops" and not q.out:
        a.error("--out is needed")
    if q.mode == "contact" and q.hit is None or q.mode == "compare" and not q.at:
        a.error("contact needs --hit, compare needs --at")
    if q.mode == "pops":
        found = 0
        for p in q.files:
            for i, blocks in pops(load(p)):
                print(f"{p}  frame {i}  {i / FPS:.2f} s  {blocks} blocks")
                found += 1
        print(f"{found} frames jump")
        return 1 if found else 0
    rows, columns = [], q.columns
    for p in q.files:
        frames = load(p)
        if q.mode == "contact":
            hit = round(q.hit * FPS)
            pick = [i for i in range(hit - 5, hit + 10) if 0 <= i < len(frames)]
        else:
            pick = [min(len(frames) - 1, round(t * FPS)) for t in (q.at or np.arange(0, len(frames) / FPS, q.every))]
        rows += [(f"{p.replace(chr(92), '/').rsplit('/', 1)[-1]}  {i / FPS:.2f} s", frames[i]) for i in pick]
        columns = columns or (len(pick) if q.mode == "compare" else 3 if q.mode == "contact" else 4)
    tiles(rows, q.out, columns)
    return 0


def self_test():
    calm = np.zeros((9, 128, 128, 3), np.uint8) + 90
    blink = calm.copy()
    blink[4, :96, :96] = 230
    assert not pops(calm) and [i for i, _ in pops(blink)] == [4]
    print("PASS")


if __name__ == "__main__":
    sys.exit(self_test() if sys.argv[1:] == ["--self-test"] else main())
