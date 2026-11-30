"""The anomaly grounds: bg12_a (one round sphere low left, haze above) with bg3_a's cell wall laid
into the haze (docs/kakao-anomaly.md, section 2, eleventh pass). The wall is bg3_a minus its own
blur, so only the cell edges and highlights are added and the haze keeps its tone. The sphere
occludes the wall: a circle fitted to its rim, feathered over a few percent of the radius, so the
cells run up to the rim and stop behind it instead of fading out around it, which left a halo;
a faint ghost of the wall stays over the sphere so nothing stops dead. A ramp softens the wall
toward the top. Writes bg11_c (lists) and bg11_d (chat room) into themes/anomaly/src/.
Run: python -I tools/anomaly_ground.py"""
import os
import numpy as np
from PIL import Image, ImageFilter

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "themes", "anomaly", "src")
BASE, WALL = "bg12_a.png", "bg3_a.png"
BLUR = 40                                  # px; what counts as the wall's tone, not its edges
SPHERE = dict(cx=0.465, cy=0.72, r=0.40)   # of width / height / width; rim circle fitted on bg12_a
FADE = (0.96, 1.04)                        # mask 0 inside r*0.96, 1 outside r*1.04
GHOST = 0.15                               # wall strength kept over the sphere
TOP_SOFTEN = 0.3                           # strength at the top edge = 1 - this
OUT = {"c": 0.8, "d": 1.2}                # file suffix -> wall strength


def main():
    base = Image.open(os.path.join(SRC, BASE)).convert("RGB")
    wall = Image.open(os.path.join(SRC, WALL)).convert("RGB").resize(base.size, Image.LANCZOS)
    w, h = base.size
    detail = np.asarray(wall, np.float32) - np.asarray(wall.filter(ImageFilter.GaussianBlur(BLUR)), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = SPHERE["r"] * w
    d = np.hypot(xx - SPHERE["cx"] * w, yy - SPHERE["cy"] * h)
    m = np.clip((d - r * FADE[0]) / (r * (FADE[1] - FADE[0])), 0, 1)
    m = m * m * (3 - 2 * m)
    m = m + GHOST * (1 - m)
    ramp = 1.0 - TOP_SOFTEN * (1.0 - yy / h)
    for suffix, gain in OUT.items():
        out = np.asarray(base, np.float32) + detail * (gain * m * ramp)[..., None]
        path = os.path.join(SRC, f"bg11_{suffix}.png")
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(path)
        print(path)


if __name__ == "__main__":
    main()
