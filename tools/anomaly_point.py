"""The anomaly bubble pane with its points drawn out longer and a thorn in the middle of each
side (docs/kakao-anomaly.md, section 3). Reads src/you6_pale_b.png, finds its twelve tips (the four
corners by distance from the centre, two per side as the dips of that side's outline) and warps
each tip region outward along its own radius with a gaussian falloff, so a point lengthens and
tapers while the runs between the points stay put; then grows a thorn out of the middle of each
side, concave-sided like the points, filled with the pane's own colour at its base. The canvas is
padded by PAD px a side so the longer corners fit; the cut recipe in theme.json is offset by PAD,
with a stretch band on each side of the thorn. Writes src/you8_a.png and prints the outline's
flat runs for the bands. Run: python -I tools/anomaly_point.py"""
import os
import numpy as np
from PIL import Image, ImageFilter

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "themes", "anomaly", "src")
PANE, OUT = "you6_pale_b.png", "you8_a.png"
PAD = 64
PULL_CORNER, PULL_SIDE = 70, 45            # px a tip moves outward
SIGMA = 48                                 # px; how far from the tip the pull is still felt
THORN_LEN, THORN_HALF = 120, 44            # px; the middle thorns
THORN_CURVE = 1.8                          # half-width ~ (1 - s)^this: > 1 gives concave sides
EDGE = (175, 188, 824, 832)                # body edge in the unpadded pane (theme.json `edge`)
BANDS = {"x": [[504, 516], [612, 624]], "y": [[504, 516], [620, 632]]}   # theme.json's, checked below


def side_profiles(opaque):
    """First/last opaque row per column and column per row (nan where empty)."""
    H, W = opaque.shape
    anyc, anyr = opaque.any(0), opaque.any(1)
    top = np.where(anyc, opaque.argmax(0), np.nan)
    bot = np.where(anyc, H - 1 - opaque[::-1].argmax(0), np.nan)
    left = np.where(anyr, opaque.argmax(1), np.nan)
    right = np.where(anyr, W - 1 - opaque[:, ::-1].argmax(1), np.nan)
    return top, bot, left, right


def dips(prof, lo, hi, sign, win=40, depth=15):
    """Positions in [lo, hi) where the profile sticks out (sign -1: minima, +1: maxima) by `depth`
    against the median, one per cluster."""
    p = prof * sign
    out = []
    for i in range(lo, hi):
        seg = p[max(lo, i - win):min(hi, i + win + 1)]
        if np.isfinite(p[i]) and p[i] == np.nanmax(seg) and p[i] > np.nanmedian(p[lo:hi]) + depth:
            if not out or i - out[-1] > win:
                out.append(i)
    return out


def main():
    im = Image.open(os.path.join(SRC, PANE)).convert("RGBA")
    a = np.asarray(im, np.float32)
    h, w = a.shape[:2]
    pad = np.zeros((h + 2 * PAD, w + 2 * PAD, 4), np.float32)
    pad[PAD:PAD + h, PAD:PAD + w] = a
    a = pad; H, W = a.shape[:2]
    opaque = a[..., 3] > 128
    ys, xs = np.nonzero(opaque)
    cx, cy = xs.mean(), ys.mean()
    l, t, r, b = (v + PAD for v in EDGE)
    top, bot, left, right = side_profiles(opaque)

    # the tips: corners = the farthest outline pixel per quadrant; side points = the dips
    disp = []
    rad = np.hypot(xs - cx, ys - cy)
    for qx, qy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        sel = ((xs - cx) * qx > 0) & ((ys - cy) * qy > 0)
        j = np.argmax(np.where(sel, rad, -1))
        disp.append((xs[j], ys[j], PULL_CORNER))
    m = 150                                                      # keep clear of the corners' flanks
    for x in dips(top, l + m, r - m, -1): disp.append((x, top[x], PULL_SIDE))
    for x in dips(bot, l + m, r - m, 1): disp.append((x, bot[x], PULL_SIDE))
    for y in dips(left, t + m, b - m, -1): disp.append((left[y], y, PULL_SIDE))
    for y in dips(right, t + m, b - m, 1): disp.append((right[y], y, PULL_SIDE))
    assert len(disp) == 12, [(round(x), round(y)) for x, y, _ in disp]
    disp = [(x, y, p * (x - cx) / np.hypot(x - cx, y - cy), p * (y - cy) / np.hypot(x - cx, y - cy)) for x, y, p in disp]

    def D(px, py):
        dx = np.zeros_like(px); dy = np.zeros_like(py)
        for x, y, ddx, ddy in disp:
            g = np.exp(-((px - x) ** 2 + (py - y) ** 2) / (2 * SIGMA ** 2))
            dx += ddx * g; dy += ddy * g
        return dx, dy

    qy, qx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = D(qx, qy)                                           # inverse map: p = q - D(p), iterated
    dx, dy = D(qx - dx, qy - dy)
    dx, dy = D(qx - dx, qy - dy)
    sx, sy = np.clip(qx - dx, 0, W - 1.001), np.clip(qy - dy, 0, H - 1.001)
    x0, y0 = sx.astype(int), sy.astype(int)
    fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
    pm = a.copy(); pm[..., :3] *= pm[..., 3:] / 255.0            # premultiplied, so the fringe stays clean
    out = (pm[y0, x0] * (1 - fx) * (1 - fy) + pm[y0, x0 + 1] * fx * (1 - fy)
           + pm[y0 + 1, x0] * (1 - fx) * fy + pm[y0 + 1, x0 + 1] * fx * fy)
    out[..., :3] = out[..., :3] * 255.0 / np.maximum(out[..., 3:], 1e-3)

    # the middle thorns, one per side, grown from the outline at the side's middle; the pane's
    # soft edge under a thorn's base is filled solid too, or the rim step would trace it
    opaque = out[..., 3] > 128
    solid = out[..., 3] > 250
    top, bot, left, right = side_profiles(opaque)
    thorn = np.zeros((H, W), bool)
    xm, ym = (l + r) // 2, (t + b) // 2
    for axis, prof, pos, dirn in (("x", top, xm, -1), ("x", bot, xm, 1), ("y", left, ym, -1), ("y", right, ym, 1)):
        base = int(prof[pos])
        for k in range(-THORN_HALF, THORN_HALF + 1):
            i = pos + k
            edge_i = int(prof[i])
            root = edge_i - dirn * 6                             # 6 px into the pane, past its soft edge
            for s in np.linspace(0, 1, THORN_LEN * 2):
                if abs(k) <= THORN_HALF * (1 - s) ** THORN_CURVE:
                    j = int(round(edge_i + dirn * s * THORN_LEN))
                    if axis == "x":
                        thorn[min(root, j):max(root, j) + 1, i] = True
                    else:
                        thorn[i, min(root, j):max(root, j) + 1] = True
            # fill the column/row with the pane's body colour inside its rim zone
            src = (edge_i + 36 * -dirn, i) if axis == "x" else (i, edge_i + 36 * -dirn)
            col = out[src[0], src[1], :3]
            if axis == "x":
                sel = thorn[:, i] & ~solid[:, i]; out[sel, i, :3] = col
            else:
                sel = thorn[i, :] & ~solid[i, :]; out[i, sel, :3] = col
    new = thorn & ~opaque
    out[thorn, 3] = 255
    halo = np.asarray(Image.fromarray((new * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8)), np.float32)
    hsel = (halo > 0) & ~(opaque | new)
    out[hsel, 3] = np.maximum(out[hsel, 3], halo[hsel] * 0.6)
    out[hsel & (a[..., 3] < 8), :3] = (145, 145, 148)

    path = os.path.join(SRC, OUT)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(path)
    print(path)
    # the outline between side point and thorn, for the bands (flat = both opposite sides within 6 px)
    opaque = out[..., 3] > 128
    top, bot, left, right = side_profiles(opaque)
    for name, p1, p2, lo, hi in (("x", top, bot, l, r), ("y", left, right, t, b)):
        for a0, a1 in BANDS[name]:
            print(name, f"band {a0}..{a1} swings {np.ptp(p1[a0:a1]):.0f}/{np.ptp(p2[a0:a1]):.0f} px")
        print(name, "flat runs:", end=" ")
        i = lo
        while i < hi:
            j = i
            while j < hi and np.ptp(p1[i:j + 2]) <= 6 and np.ptp(p2[i:j + 2]) <= 6:
                j += 1
            if j - i >= 12: print(f"{i}..{j}", end=" ")
            i = j + 1
        print()


if __name__ == "__main__":
    main()
