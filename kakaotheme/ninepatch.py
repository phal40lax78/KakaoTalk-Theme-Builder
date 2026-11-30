"""Cuts the theme's bubble 9-patches out of its generated pane (the manifest's `bubble`).

One pane serves both sides: me_01 = me_02 = you_01 = you_02. The pane's own
outline is the tail. It is read at `scale`, trimmed to its alpha, and gets one
stretch band per axis (`x`, `y`, source px) in the run that is flat on both
opposite sides; the padding is the body's edge (`edge`, source px) plus `inset`.
Before that the body's interior is replaced by a left-to-right gradient (`grad`: from `inset` px
inside the edge, feathered over `feather` px; the swing of the line fitted to the pane's own column
colours, times `gain`) that runs only in the outer fixed cells and is flat from the first x band to
the last: Android copies the fixed cells and stretches only the bands, so a textured interior shows
a seam between the two in a tall bubble, while a gradient that only runs along x is the same in
every row and survives any vertical stretch; and across the x bands and the cell between them any
slope shows, since the bands stretch flatter and the cell does not (a streak there read as a
column, a straight slope as a faint centre stripe), so there the fill is one colour. Only the rim
keeps the glass.

Outputs, in the build's cut/ folder:
  <name>.png     RGBA source (for the preview renderer)
  <name>.9.png   the same with the 1 px 9-patch border: top/left stretch marks, right/bottom padding
  cut.json       bands and padding per file"""
import json, os
import numpy as np
from PIL import Image
from . import contract


def gradient(im, h):
    """The body's interior blended to a left-to-right gradient, the same in every row: the pane's own
    end-to-end drift (a line fitted to its interior column means), eased in over the outer fixed cells
    and flat from the first x band to the last. Outside the interior (the rim, the thorns) the pane keeps
    its own detail and only takes the gradient's shift, so the tint runs on into the points."""
    a = np.array(im).astype(float)
    l, t, r, b = h["edge"]
    f = h["grad"]
    i = f["inset"]
    cols = a[t + i:b - i, :, :3].mean(0)                      # (W, 3) column means over the interior rows
    lb, rb = l + i, r - i
    bx = np.arange(lb, rb)
    body = cols[lb:rb]
    dx = bx - bx.mean()
    slope = (dx[:, None] * (body - body.mean(0))).sum(0) / (dx * dx).sum()
    half = slope * f["gain"] * (rb - lb) / 2                  # half the swing, per channel
    x1, x2 = min(s for s, _ in h["x"]), max(e for _, e in h["x"])
    x = np.arange(cols.shape[0], dtype=float)
    g = np.where(x < x1, (x - x1) / (x1 - lb), np.where(x > x2, (x - x2) / (rb - x2), 0.0))
    u = np.clip(np.abs(g), 0, 1)
    g = np.sign(g) * u * u * (3 - 2 * u)                      # eased, so no kink where the flat run starts
    prof = np.clip(body.mean(0) + g[:, None] * half, 0, 255)
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    d = np.minimum(np.minimum(xs - l, r - xs), np.minimum(ys - t, b - ys))
    w = np.clip((d - i) / f["feather"], 0, 1)
    w = w * w * (3 - 2 * w)
    shift = (g[:, None] * half)[xs]                           # the gradient as a per-column offset
    outer = np.clip(a[..., :3] + shift, 0, 255)
    a[..., :3] = outer * (1 - w[..., None]) + prof[xs] * w[..., None]
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def cut_pane(h):
    im = Image.open(h["file"]).convert("RGBA")
    if "grad" in h:
        im = gradient(im, h)
    sc = h["scale"]
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    a = np.array(im)[..., 3]
    ys, xs = np.nonzero(a > 2)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    im = im.crop((x0, y0, x1, y1))
    W, H = im.size
    l, t, r, b = h["edge"]
    meta = {
        "x": [[round(a_ * sc) - x0, round(b_ * sc) - x0] for a_, b_ in h["x"]],
        "y": [[round(a_ * sc) - y0, round(b_ * sc) - y0] for a_, b_ in h["y"]],
        "pad": {"l": round(l * sc) + h["inset"] - x0, "t": round(t * sc) + h["inset"] - y0,
                "r": W - (round(r * sc) - h["inset"] - x0), "b": H - (round(b * sc) - h["inset"] - y0)},
        "size": [W, H],
    }
    return im, meta


def write_nine(im, meta, path):
    """Android 9-patch source: 1 px border. Top row = x stretch, left column = y stretch,
    right column = y padding, bottom row = x padding, all in opaque black."""
    W, H = im.size
    nine = Image.new("RGBA", (W + 2, H + 2), (0, 0, 0, 0))
    nine.paste(im, (1, 1))
    px = nine.load()
    for a, b in meta["x"]:
        for x in range(a, b):
            px[x + 1, 0] = (0, 0, 0, 255)
    for a, b in meta["y"]:
        for y in range(a, b):
            px[0, y + 1] = (0, 0, 0, 255)
    p = meta["pad"]
    for x in range(p["l"], W - p["r"]):
        px[x + 1, H + 1] = (0, 0, 0, 255)
    for y in range(p["t"], H - p["b"]):
        px[W + 1, y + 1] = (0, 0, 0, 255)
    nine.save(path)


def run(theme, out):
    """Cuts the pane and writes the four bubble files and cut.json into `out`."""
    os.makedirs(out, exist_ok=True)
    im, m = cut_pane(theme["bubble"])
    for name in contract.BUBBLE_FILES:
        im.save(os.path.join(out, name + ".png"))
        write_nine(im, m, os.path.join(out, name + ".9.png"))
    print(im.size, m)
    with open(os.path.join(out, "cut.json"), "w", encoding="utf-8") as f:
        json.dump({name: m for name in contract.BUBBLE_FILES}, f, indent=1, default=int)
