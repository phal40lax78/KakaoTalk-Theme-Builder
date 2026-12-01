"""The passcode slots' Hexcore: hexcore1_a (the launcher's saturated violet crystal) with its violet
matched to the theme's accent, rim #7A5BC4 (docs/kakao-anomaly.md, section 4), so a checked slot
is the same violet as the pattern line. Only the violet pixels move
(hue 230..310): the gold seams and the pale glass patch keep their colour. The median hue and
saturation of the violet are moved to the rim's; value is lifted a little, not to the rim's, so the
facets keep their depth. Writes hexcore2_a.png into themes/anomaly/src/.
Run: python -I tools/anomaly_hexcore.py"""
import os
import colorsys
import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "themes", "anomaly", "src")
IN, OUT = "hexcore1_a.png", "hexcore2_a.png"
RIM = (0x7A, 0x5B, 0xC4)
VIOLET = (230, 310)     # hue degrees that count as the crystal's violet
V_LIFT = 1.12           # value gain on the violet; the rim's own value would blow the highlights


def main():
    im = Image.open(os.path.join(SRC, IN)).convert("RGBA")
    rgba = np.asarray(im, np.float32)
    hsv = np.asarray(im.convert("RGB").convert("HSV"), np.float32)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    on = (rgba[..., 3] > 128) & (h >= VIOLET[0]) & (h <= VIOLET[1]) & (s > 0.25)
    rim_h, rim_s, _ = colorsys.rgb_to_hsv(*(c / 255 for c in RIM))
    dh = rim_h * 360 - np.median(h[on])
    ks = rim_s / np.median(s[on])
    print("violet px %.0f%%  hue %+.1f deg  sat x%.2f  value x%.2f" % (100 * on.mean(), dh, ks, V_LIFT))
    h2 = np.where(on, (h + dh) % 360, h)
    s2 = np.where(on, np.clip(s * ks, 0, 1), s)
    v2 = np.where(on, np.clip(v * V_LIFT, 0, 1), v)
    out = np.stack([h2 * 255 / 360, s2 * 255, v2 * 255], -1)
    rgb = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "HSV").convert("RGB")
    res = np.concatenate([np.asarray(rgb, np.uint8), rgba[..., 3:4].astype(np.uint8)], -1)
    path = os.path.join(SRC, OUT)
    Image.fromarray(res, "RGBA").save(path)
    print(path)


if __name__ == "__main__":
    main()
