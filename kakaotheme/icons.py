"""Cuts the theme's icons out of its generated emblem sheets (the manifest's `icons`).

Every icon is one emblem: a cell of a sheet (a `grid` of columns x rows, read in reading order) or
a file of its own (`file`/`files`), cropped to its alpha, scaled so its width is the recipe's `diam`, centred in the contract's box.
  tab icons        84 (152 tablet)  normal = the emblem muted, focused = in colour
  passcode slots   132              empty = muted, checked = in colour
  profile          240              in colour on its plate, or a photo
  add-friend       126x102          in colour on its plate; pressed = on the pressed plate
  keypad back      108              in colour
  launcher         144              in colour on its plate, or a photo, or `drawn`: a plate with a speech bubble
A photo (`photo`: file, optional `crop` box, which may reach past the file for a transparent
margin) is cropped to the box's aspect and scaled to fill it. A launcher photo's clear
corners get a faint mark (pin_box), so a launcher keeps its clear margin.  chevrons        18x36, 36x18     drawn, not cut: a 3 px chevron in the muted ink
An icon the theme leaves out (no recipe, or a null in `files`) is not written: KakaoTalk keeps its own.
The launcher is the exception, the APK needs one: left out, it is drawn.
Outputs in the build's icons/<resource name>.png and icons.json (which emblem went where); the PNGs
of an earlier run are cleared first, so a dropped icon does not ship from the last build."""
import glob, json, os
import numpy as np
from PIL import Image
from . import contract
from .manifest import rgb


def alpha_crop(im):
    """The image cropped to its alpha > 24; all of it when it is opaque (or empty)."""
    ys, xs = np.nonzero(np.array(im)[..., 3] > 24)
    if not len(xs):
        return im
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def emblems(path, grid):
    """The emblems of a sheet, in reading order: the grid cells, each cropped to its alpha > 24."""
    im = Image.open(path).convert("RGBA")
    cols, rows = grid
    cw, ch = im.width / cols, im.height / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            cell = im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch)))
            out.append(alpha_crop(cell))
    return out


def fit(em, box, diam):
    """The emblem scaled so its width (tooth tip to tooth tip) is `diam` px, centred in a box x box canvas."""
    k = diam / max(em.size)
    s = em.resize((max(1, round(em.width * k)), max(1, round(em.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (box, box), (0, 0, 0, 0))
    out.alpha_composite(s, ((box - s.width) // 2, (box - s.height) // 2))
    return out


def muted(im, tint):
    """The resting state: luminance lifted and tinted the muted grey-blue, alpha kept."""
    a = np.array(im).astype(float)
    lum = a[..., :3] @ [.299, .587, .114] / 255
    rgb_ = np.array(tint, dtype=float) * (0.55 + 0.9 * lum[..., None]) + 20 * (1 - lum[..., None])
    out = np.concatenate([np.clip(rgb_, 0, 255), a[..., 3:4]], -1)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def chevron(w, h, up, tint):
    """thma11y_list_ico_arrowright (18x36, points right) / arrowup (36x18): a 3 px stroke in the muted ink."""
    from PIL import ImageDraw
    k = 4
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = tuple(int(v) for v in tint) + (255,)
    if up:
        pts = [(3 * k, 15 * k), (18 * k, 3 * k), (33 * k, 15 * k)]
    else:
        pts = [(3 * k, 3 * k), (15 * k, 18 * k), (3 * k, 33 * k)]
    d.line(pts, fill=ink, width=3 * k, joint="curve")
    return im.resize((w, h), Image.LANCZOS)


def photo(r, w, h):
    """The recipe's photo, cropped to its `crop` box if any, then centre-cropped to w:h and scaled to fill."""
    im = Image.open(r["photo"]).convert("RGBA")
    if "crop" in r:
        im = im.crop(tuple(r["crop"]))
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def pin_box(im):
    """Marks each clear corner of a launcher photo with a 2 px grey dot at a quarter opacity, in place.
    Samsung's One UI (seen on Android 17) fits a plain icon to its visible pixels, so a picture with
    a clear margin is blown up to fill the cell; with the corners visible the whole box counts and
    the picture keeps its drawn size. The dots do not show on the home screen. An adaptive icon over
    a clear background was tried first: One UI paints that background black."""
    w, h = im.size
    for cx in (0, w - 2):
        for cy in (0, h - 2):
            if im.getpixel((cx, cy))[3] < 64:
                im.paste((128, 128, 128, 64), (cx, cy, cx + 2, cy + 2))
    return im


def on_plate(em, w, h, fill, diam):
    out = Image.new("RGBA", (w, h), fill + (255,))
    ic = fit(em, max(w, h), diam)
    out.alpha_composite(ic, ((w - ic.width) // 2, (h - ic.height) // 2))
    return out


def drawn_launcher(plate, ink):
    """The default app icon: a rounded plate with a plain speech bubble (body and tail) in the ink."""
    from PIL import ImageDraw
    w, h = contract.LAUNCHER_BOX
    k = 4
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=32 * k, fill=tuple(plate) + (255,))
    ink = tuple(ink) + (255,)
    d.rounded_rectangle([34 * k, 38 * k, 110 * k, 90 * k], radius=16 * k, fill=ink)
    d.polygon([(48 * k, 84 * k), (48 * k, 112 * k), (76 * k, 88 * k)], fill=ink)
    return im.resize((w, h), Image.LANCZOS)


def run(theme, out):
    """Cuts every icon the contract names and writes them and icons.json into `out`."""
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, "*.png")):
        os.remove(f)
    ic = theme["icons"]
    sheets = {k: emblems(p, ic["grid"]) for k, p in ic.get("sheets", {}).items()}
    names = {k: os.path.splitext(os.path.basename(p))[0] for k, p in ic.get("sheets", {}).items()}
    tint = [float(v) for v in rgb(theme, ic["muted"])]
    plate = lambda r, key="plate": rgb(theme, r[key])
    files, where = {}, {}

    def at(r, i=None):
        """(emblem, where it came from) of a recipe; i = the tab or slot. (None, None): left out."""
        if "sheet" in r:
            c = r["cell"] if i is None else r["cells"][i]
            return sheets[r["sheet"]][c], "%s #%d" % (names[r["sheet"]], c + 1)
        p = r["file"] if i is None else r["files"][i]
        return (None, None) if p is None else (alpha_crop(Image.open(p).convert("RGBA")), os.path.basename(p))

    r = ic.get("tabs")
    for i, n in enumerate(contract.TABS if r else ()):
        em, w = at(r, i)
        if em is None:
            continue
        where["theme_maintab_ico_%s_image" % n] = w
        for box, suf in contract.TAB_BOXES:
            d = round(box * r["fill"])
            files["theme_maintab_ico_%s_image%s" % (n, suf)] = muted(fit(em, box, d), tint)
            files["theme_maintab_ico_%s_focused_image%s" % (n, suf)] = fit(em, box, d)
    r = ic.get("passcode")
    for i in range(4 if r else 0):
        em, w = at(r, i)
        if em is None:
            continue
        where["theme_passcode_%02d_image" % (i + 1)] = w
        files["theme_passcode_%02d_image" % (i + 1)] = muted(fit(em, contract.PASSCODE_BOX[0], r["diam"]), tint)
        files["theme_passcode_%02d_checked_image" % (i + 1)] = fit(em, contract.PASSCODE_BOX[0], r["diam"])
    r = ic.get("profile")
    if r and "photo" in r:
        files["theme_profile_01_image"] = photo(r, *contract.PROFILE_BOX)
        where["theme_profile_01_image"] = os.path.basename(r["photo"])
    elif r:
        em, where["theme_profile_01_image"] = at(r)
        files["theme_profile_01_image"] = on_plate(em, *contract.PROFILE_BOX, plate(r), r["diam"])
    r = ic.get("add_friend")
    if r:
        em, where["theme_find_add_friend_button_image"] = at(r)
        files["theme_find_add_friend_button_image"] = on_plate(em, *contract.ADD_FRIEND_BOX, plate(r), r["diam"])
        files["theme_find_add_friend_button_pressed_image"] = on_plate(
            em, *contract.ADD_FRIEND_BOX, plate(r, "pressed_plate"), r["diam"])
    r = ic.get("keypad_back")
    if r:
        em, where["thma11y_passlock_keypad_back_button_icon"] = at(r)
        files["thma11y_passlock_keypad_back_button_icon"] = fit(em, contract.KEYPAD_BOX[0], r["diam"])
    r = ic.get("launcher")
    if r and "photo" in r:
        files["icon"] = photo(r, *contract.LAUNCHER_BOX)
        where["icon"] = os.path.basename(r["photo"])
        pin_box(files["icon"])
    elif r and "drawn" not in r:
        em, where["icon"] = at(r)
        files["icon"] = on_plate(em, *contract.LAUNCHER_BOX, plate(r), r["diam"])
    else:   # the APK needs an icon: drawn, in the recipe's colours or the default ones
        d = (r or {}).get("drawn", {})
        files["icon"] = drawn_launcher(rgb(theme, d["plate"]) if d else (61, 123, 247),
                                       rgb(theme, d["ink"]) if d else (255, 255, 255))
        where["icon"] = "drawn"
    files["thma11y_list_ico_arrowright"] = chevron(*contract.CHEVRON_RIGHT, False, tint)
    files["thma11y_list_ico_arrowup"] = chevron(*contract.CHEVRON_UP, True, tint)
    for name, im in files.items():
        im.save(os.path.join(out, name + ".png"))
    with open(os.path.join(out, "icons.json"), "w", encoding="utf-8") as f:
        json.dump(where, f, indent=1)
    print(len(files), "files")
