"""Whether the X screen shows the world map: grab the screen (Pillow's ImageGrab of DISPLAY) every
two seconds until the map's water colour covers SHARE of it or LIMIT seconds have passed, then save
the last grab. Run by the AppImage's own Python (which carries Pillow) from scripts/smoke-appimage.

  python -I mapdrawn.py PNG [--limit S] [--share F]

Exit code 0: the map is on the screen; 3: it was not within the limit; 1: the screen could not be grabbed.
"""

import argparse
import os
import sys
import time

from PIL import ImageGrab

WATER = (169, 205, 227)  # the light map's water (the page's map style)
SLACK = 4


def water_share(image) -> float:
    rgb = image.convert("RGB")
    pixels = rgb.get_flattened_data() if hasattr(rgb, "get_flattened_data") else rgb.getdata()
    near = sum(1 for p in pixels if all(abs(c - w) <= SLACK for c, w in zip(p, WATER, strict=True)))
    return near / max(1, len(pixels))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("png")
    parser.add_argument("--limit", type=float, default=60.0)
    parser.add_argument("--share", type=float, default=0.03)
    args = parser.parse_args()
    start = time.monotonic()
    while True:
        try:
            image = ImageGrab.grab(xdisplay=os.environ.get("DISPLAY"))
        except OSError as e:
            print(f"mapdrawn: the screen could not be grabbed: {e}")
            return 1
        share = water_share(image)
        elapsed = time.monotonic() - start
        if share >= args.share or elapsed >= args.limit:
            image.save(args.png)
            drawn = share >= args.share
            said = "the map is on the screen" if drawn else "the map is not on the screen"
            print(f"mapdrawn: {said} after {elapsed:.0f} s: the water colour covers {share:.1%} of it")
            return 0 if drawn else 3
        time.sleep(2)


if __name__ == "__main__":
    sys.exit(main())
