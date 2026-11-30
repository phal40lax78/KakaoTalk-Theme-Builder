"""The anomaly bubble pane with the ground's cell membrane on its rim (docs/kakao-anomaly.md, section 3).
Reads src/you8_a.png, the pane with its points drawn out, and darkens its outermost RIM source px to the
indigo of the ground's cell walls with a pale highlight line just inside, so at phone scale the
bubble has the same thin dark edge and inner gleam as the cells around it; the shape, bands and
padding are unchanged. Writes src/you8_b.png.
Run: python -I tools/anomaly_bubble.py"""
import os
import numpy as np
from PIL import Image, ImageFilter

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "themes", "anomaly", "src")
PANE = "you8_a.png"                      # tools/anomaly_point.py's output
MEMBRANE = (105, 125, 175)                 # the ground's darkest cell-wall tone
GLEAM = (242, 246, 250)
GLEAM_MIX = 0.6                            # how far the gleam line goes toward GLEAM
RIM, GLEAM_W = 10, 8                       # source px: 1.6 and 1.3 px on the phone at scale 0.16
HALO = 1.0                                 # the pane's soft dark halo, alpha gain
HALO_TINT = (120, 128, 150)                # its colour: a dim blue-grey, not the membrane
OUT = "you8_b.png"


def inward_distance(opaque, n):
    """Chebyshev distance into the opaque mask, capped at n (successive 3x3 erosions)."""
    d = np.zeros(opaque.shape, np.int32)
    m = Image.fromarray(opaque.astype(np.uint8) * 255)
    for _ in range(n):
        m = m.filter(ImageFilter.MinFilter(3))
        d += np.asarray(m) > 0
    return d


def main():
    im = Image.open(os.path.join(SRC, PANE)).convert("RGBA")
    a = np.asarray(im, np.float32)
    opaque = a[..., 3] > 200
    d = inward_distance(opaque, RIM + GLEAM_W)
    out = a.copy()
    soft = np.clip((RIM - d) / 2.0, 0, 1) * opaque                   # the membrane, fading at its inner side
    out[..., :3] = out[..., :3] * (1 - soft[..., None]) + np.array(MEMBRANE, np.float32) * soft[..., None]
    g = ((d >= RIM) & (d < RIM + GLEAM_W)) * GLEAM_MIX
    out[..., :3] = out[..., :3] * (1 - g[..., None]) + np.array(GLEAM, np.float32) * g[..., None]
    halo = ~opaque
    out[..., 3] = np.where(halo, np.clip(out[..., 3] * HALO, 0, 255), out[..., 3])
    out[..., :3] = np.where(halo[..., None], np.array(HALO_TINT, np.float32), out[..., :3])
    path = os.path.join(SRC, OUT)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(path)
    print(path)


if __name__ == "__main__":
    main()
