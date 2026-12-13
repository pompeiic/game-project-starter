"""Scene identity, immutable local baselines and pixel comparisons."""

import io
import re

from PIL import Image, ImageChops, ImageOps

from quality import digest, now


def pairs(images):
    # Only match a complete before/after marker in the same path, never fuzzy filenames.
    lookup = {name.casefold(): name for name in images}
    rows = []
    for name in images:
        other = re.sub(r"(?i)(^|[/_.-])before(?=$|[/_.-])", r"\1after", name, count=1)
        if other != name and other.casefold() in lookup:
            rows.append((name, lookup[other.casefold()]))
    return rows


def compare(left, right):
    with Image.open(left) as a, Image.open(right) as b:
        if max(a.width * a.height, b.width * b.height) > 18_000_000:
            raise ValueError("Capture too large")
        a = ImageOps.exif_transpose(a).convert("RGBA")
        b = ImageOps.exif_transpose(b).convert("RGBA")
        if a.size != b.size:
            return {
                "size": f"{a.width}×{a.height} → {b.width}×{b.height}",
                "changed": None,
            }, None
        channels = ImageChops.difference(a, b).split()
        mask = channels[0]
        for channel in channels[1:]:
            mask = ImageChops.lighter(mask, channel)
        mask = mask.point([0] * 16 + [255] * 240)
        count = mask.histogram()[255]
        base = ImageOps.grayscale(b).point(lambda x: x * 0.45).convert("RGB")
        base.paste((255, 102, 92), (0, 0, *b.size), mask)
        base.thumbnail((1280, 900))
        blob = io.BytesIO()
        base.save(blob, "PNG")
        return {
            "size": f"{b.width}×{b.height}",
            "pixels": count,
            "changed": round(100 * count / (b.width * b.height), 4),
        }, blob.getvalue()


def snapshot(path, cache, sha, dirty):
    data = path.read_bytes()
    if len(data) > 60_000_000:
        raise ValueError("Capture too large")
    key = digest(data)
    cache.mkdir(parents=True, exist_ok=True)
    file = cache / key
    if not file.exists():
        tmp = file.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(file)
    return {"hash": key, "date": now(), "sha": sha, "dirty": dirty}


def transition(history, capture):
    if history and history[-1]["hash"] == capture["hash"]:
        return False
    history.append(capture)
    return True
