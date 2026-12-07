"""Makes the theme's four bubble 9-patches (the manifest's `bubble`), in one of three forms:
  old (no `style`)  cut from a generated pane, below
  "fit"             one picture of the user's, trimmed to its alpha and scaled to `height` px; the stretch
                    bands (`x`, `y`) and the text box (`pad`) are fractions of the trimmed picture
  "drawn"           drawn here, 4x supersampled: a rounded body with a border, and, as KakaoTalk's own
                    bubbles have, a tail curling up and out of the top outer corner of the first bubble
                    of a group (_01, when `tail`); fills and borders come from the palette per side
                    (`me`, `you`)
The old form: one pane serves both sides: me_01 = me_02 = you_01 = you_02. The pane's own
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
import json, math, os
import numpy as np
from PIL import Image
from . import contract
from .manifest import rgb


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
    # one number, or [l, t, r, b]: the pane's outline reaches out unevenly, so the text's clearance to
    # the glass differs per side (docs/kakao-anomaly.md section 3, "Text over the pane")
    il, it, ir, ib = h["inset"] if isinstance(h["inset"], list) else [h["inset"]] * 4
    meta = {
        "x": [[round(a_ * sc) - x0, round(b_ * sc) - x0] for a_, b_ in h["x"]],
        "y": [[round(a_ * sc) - y0, round(b_ * sc) - y0] for a_, b_ in h["y"]],
        "pad": {"l": round(l * sc) + il - x0, "t": round(t * sc) + it - y0,
                "r": W - (round(r * sc) - ir - x0), "b": H - (round(b * sc) - ib - y0)},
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


def cut_fit(h):
    """The user's picture as one pane: trimmed to its alpha > 2, scaled to h["height"] px, the bands and
    the text box turned from fractions into px."""
    im = Image.open(h["file"]).convert("RGBA")
    ys, xs = np.nonzero(np.array(im)[..., 3] > 2)
    if len(xs):
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    H = max(8, round(h["height"]))
    W = max(8, round(im.width * H / im.height))
    im = im.resize((W, H), Image.LANCZOS)

    def band(f, n):
        a = min(max(round(f[0] * n), 0), n - 2)
        return [a, min(max(round(f[1] * n), a + 1), n - 1)]
    l, t, r, b = h["pad"]
    pl, pt = min(round(l * W), W - 2), min(round(t * H), H - 2)
    pr, pb = min(round(r * W), W - pl - 1), min(round(b * H), H - pt - 1)
    return im, {"x": [band(h["x"], W)], "y": [band(h["y"], H)], "pad": {"l": pl, "t": pt, "r": pr, "b": pb},
                "size": [W, H]}


BODY = (120, 100)           # the drawn bubble's body px
# The left (you) tail, x from the body's left edge (negative is outside it), y from its top: KakaoTalk
# 26.10's chatroom_message_bubble_me_bg_n scaled to this body (its notch, tip and side join at 15,14,
# -7,3 and 0,32), two quadratic curves (notch to tip, tip down to the side), then a point inside the
# body. Every file of a theme with tails keeps TAIL_ROOM px clear on the tail side, so _01 and _02 line up.
def _quad(a, c, b, n=12):
    return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0],
             (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]) for t in (i / n for i in range(n + 1))]


TAIL = tuple(_quad((15, 14), (6, 3), (-7, 3)) + _quad((-7, 3), (-1, 9), (0, 32))[1:] + [(20, 32)])
TAIL_ROOM = 8
BORDER, SS, MARGIN = 3, 4, 8


def erode(a, p):
    """A 0/255 mask shrunk by a disc of radius p px (the border's inner edge). The disc is cut into
    one row of it per dy: a row's erosion by w is w one-step erosions of the one before, kept for every
    w, so each dy costs one minimum instead of one per dx. Bit-identical to the disc loop it replaced
    (tests/check.py keeps that loop and compares)."""
    pad = np.pad(a, p)
    rows = [pad]   # rows[w]: pad eroded by w px along x
    for w in range(1, p + 1):
        cur = rows[-1].copy()
        np.minimum(cur[:, 1:], rows[-1][:, :-1], out=cur[:, 1:])
        np.minimum(cur[:, :-1], rows[-1][:, 1:], out=cur[:, :-1])
        rows.append(cur)
    out = a.copy()
    for dy in range(-p, p + 1):
        w = math.isqrt(p * p - dy * dy)
        np.minimum(out, rows[w][p + dy:p + dy + a.shape[0], p:p + a.shape[1]], out=out)
    return out


def draw_pane(fill, border, left, radius, tail, room=0):
    """One drawn bubble: the body (rounded to `radius` px), `room` px clear on its left or right side,
    plus, with `tail`, the tail on that side; the border is the outline's inner BORDER px, in `border`, the rest `fill`. The mask is 0/255,
    so the two colours are chosen by `Image.composite` with the same result as a float blend, much faster
    (bit-identical, checked in tests/check.py)."""
    from PIL import ImageDraw
    bw, h = BODY
    w, x0 = bw + room, (room if left else 0)   # the picture's width; the body's left edge in it
    m, k = MARGIN, SS   # the margin keeps the erosion from reading past the picture's edge
    mask = Image.new("L", ((w + 2 * m) * k, (h + 2 * m) * k), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([(m + x0) * k, m * k, (m + x0 + bw) * k - 1, (m + h) * k - 1], radius=radius * k, fill=255)
    if tail:
        d.polygon([((m + x0 + (x if left else bw - x)) * k, (m + y) * k) for x, y in TAIL], fill=255)
    inner = Image.fromarray(erode(np.array(mask), BORDER * k), "L")
    # the border colour outside too (no dark fringe where the alpha is partial)
    im = Image.composite(Image.new("RGB", mask.size, tuple(fill)), Image.new("RGB", mask.size, tuple(border)), inner)
    im.putalpha(mask)
    return im.resize(((w + 2 * m), (h + 2 * m)), Image.LANCZOS).crop((m, m, m + w, m + h))


def draw_panes(theme):
    """name -> (image, meta) of the four files of a drawn bubble. The bands keep clear of the corners and
    of the tail (which reaches 20 px in from its side and 32 down); the text box is L30 R30 T21 B21 from
    the body, so TAIL_ROOM more on the tail side when the theme has tails."""
    h = theme["bubble"]
    rad = round(min(max(h["round"], 0), 1) * 36)
    w, bh = BODY
    room = TAIL_ROOM if h["tail"] else 0
    x0 = max(rad + 2, 46)
    ry = max(rad, BORDER, 32) + 2   # square corners still keep the 3 px border and the tail out of the y band
    out = {}
    for name in contract.BUBBLE_FILES:
        side = "me" if "_me_" in name else "you"
        tail = h["tail"] and name.endswith("_01_image")
        sl, sr = (room, 0) if side == "you" else (0, room)
        im = draw_pane(rgb(theme, h[side]["fill"]), rgb(theme, h[side]["border"]), side == "you", rad, tail, room)
        out[name] = im, {"x": [[sl + x0, sl + w - x0]], "y": [[ry, min(bh - ry, 80)]],
                         "pad": {"l": 30 + sl, "t": 21, "r": 30 + sr, "b": 21}, "size": list(im.size)}
    return out


def run(theme, out):
    """Makes the four bubble files and cut.json into `out`."""
    os.makedirs(out, exist_ok=True)
    h = theme["bubble"]
    if h.get("style") == "drawn":
        panes = draw_panes(theme)
    else:
        im, m = cut_fit(h) if h.get("style") == "fit" else cut_pane(h)
        panes = {name: (im, m) for name in contract.BUBBLE_FILES}
    for name, (im, m) in panes.items():
        im.save(os.path.join(out, name + ".png"))
        write_nine(im, m, os.path.join(out, name + ".9.png"))
    print(*[(im.size, m) for im, m in list(panes.values())[:1]])
    with open(os.path.join(out, "cut.json"), "w", encoding="utf-8") as f:
        json.dump({name: m for name, (_, m) in panes.items()}, f, indent=1, default=int)
