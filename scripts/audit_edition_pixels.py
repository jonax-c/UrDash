"""Read the supervisor's stage screenshots. No HA login or browser required."""

import json
from pathlib import Path
from sys import argv

from PIL import Image


def largest_quiet_patch(image, step=16):
    """Return the largest rectangle without strong local visual edges.

    A histogram per tile column avoids enumerating all rectangle pairs. The
    RGB tolerance ignores faint grain. A quiet patch is a review cue, not a
    quality score: paper, skies and deliberate whitespace can all be quiet.
    """
    cols = image.width // step
    heights = [0] * (cols + 1)
    best = (0, 0, 0, 0)
    for bottom in range(step, image.height + 1, step):
        for col in range(cols):
            x = col * step
            samples = image.crop((x, bottom - step, x + step, bottom)).getextrema()
            quiet = all(high - low < 24 for low, high in samples)
            heights[col] = heights[col] + step if quiet else 0
        stack = []
        for col, height in enumerate(heights):
            start = col
            while stack and stack[-1][1] > height:
                start, h = stack.pop()
                w = (col - start) * step
                if w * h > best[2] * best[3]:
                    best = (start * step, bottom - h, w, h)
            if height and (not stack or stack[-1][1] < height):
                stack.append((start, height))
    return {
        "xywh": best,
        "share": round(best[2] * best[3] / (image.width * image.height), 4),
    }


def inspect(entry, folder):
    path = folder / entry["file"]
    if path.resolve().parent != folder.resolve():
        raise ValueError("Expected a local screenshot in the capture directory")
    with Image.open(path) as png:
        if png.width * png.height > 25000000 or abs(png.width - entry["width"]) > 2:
            raise ValueError("Unexpected capture size")
        image = png.convert("RGB")
    area = entry["geometry"]
    if all(hi - lo < 24 for lo, hi in image.getextrema()):
        raise ValueError(
            "Blank capture, wait for the published stage to finish loading"
        )
    result = {
        "case": entry["case"],
        "width": entry["width"],
        "revision": entry["revision"],
        "page": largest_quiet_patch(image),
        "panels": [],
    }
    for x, y, w, h in area["panelBoxes"]:
        region = image.crop(
            (max(x, 0), max(y, 0), min(x + w, image.width), min(y + h, image.height))
        )
        if not region.width or not region.height:
            raise ValueError("Panel outside screenshot")
        result["panels"].append(largest_quiet_patch(region))
    return result


if __name__ == "__main__":
    index = Path(argv[1])
    data = json.loads(index.read_text())
    if data.get("pageErrors"):
        raise ValueError("Resolve browser errors before interpreting captures")
    print(
        json.dumps([inspect(item, index.parent) for item in data["captures"]], indent=2)
    )
