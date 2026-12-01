"""The lock screen's ground: the top square of bg1_c (data/history/src/, the first pass of the full
ground, the sphere seen through haze), chosen over a cell-wall square because a vague pattern keeps
the eye on the digits (docs/kakao-anomaly.md, section 2). The top square holds the faded sphere and
the thread at the top right; below it the pass runs to plain haze. Writes lock2_a.png, 1520 px
square RGB, into themes/anomaly/src/; the builder scales it to 1440.
Run: python -I tools/anomaly_lock.py"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, "data", "history", "src", "bg1_c.png")
OUT = os.path.join(ROOT, "themes", "anomaly", "src", "lock2_a.png")


def main():
    im = Image.open(IN).convert("RGB")
    w = im.width
    im.crop((0, 0, w, w)).save(OUT)
    print(OUT, "%dx%d" % (w, w))


if __name__ == "__main__":
    main()
