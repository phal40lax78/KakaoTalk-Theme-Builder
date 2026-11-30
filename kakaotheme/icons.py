"""Cuts the theme's icons out of its generated emblem sheets (the manifest's `icons`).

Every icon is one emblem: a cell of a sheet (a `grid` of columns x rows, read in reading order),
cropped to its alpha, scaled so its width is the recipe's `diam`, centred in the contract's box.
  tab icons        84 (152 tablet)  normal = the emblem muted, focused = in colour
  passcode slots   132              empty = muted, checked = in colour
  profile          240              in colour on its plate, or a photo
  add-friend       126x102          in colour on its plate; pressed = on the pressed plate
  keypad back      108              in colour
  launcher         144              in colour on its plate, or a photo
A photo (`photo`: file, optional `crop` box, which may reach past the file for a transparent
margin) is cropped to the box's aspect and scaled to fill it.  chevrons         18x36, 36x18     drawn, not cut: a 3 px chevron in the muted ink
Outputs in the build's icons/<resource name>.png and icons.json (which emblem went where)."""
import json, os
import numpy as np
from PIL import Image
from . import contract
from .manifest import rgb


def emblems(path, grid):
    """The emblems of a sheet, in reading order: the grid cells, each cropped to its alpha > 24."""
    im = Image.open(path).convert("RGBA")
    cols, rows = grid
    cw, ch = im.width / cols, im.height / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            cell = im.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch)))
            a = np.array(cell)[..., 3]
            ys, xs = np.nonzero(a > 24)
            out.append(cell.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)))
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


def on_plate(em, w, h, fill, diam):
    out = Image.new("RGBA", (w, h), fill + (255,))
    ic = fit(em, max(w, h), diam)
    out.alpha_composite(ic, ((w - ic.width) // 2, (h - ic.height) // 2))
    return out


def run(theme, out):
    """Cuts every icon the contract names and writes them and icons.json into `out`."""
    os.makedirs(out, exist_ok=True)
    ic = theme["icons"]
    sheets = {k: emblems(p, ic["grid"]) for k, p in ic["sheets"].items()}
    names = {k: os.path.splitext(os.path.basename(p))[0] for k, p in ic["sheets"].items()}
    tint = [float(v) for v in rgb(theme, ic["muted"])]
    plate = lambda r, key="plate": rgb(theme, r[key])
    files, where = {}, {}

    def at(r, i=None):
        i = r["cell"] if i is None else i
        return sheets[r["sheet"]][i], "%s #%d" % (names[r["sheet"]], i + 1)

    r = ic["tabs"]
    for i, n in enumerate(contract.TABS):
        em, where["theme_maintab_ico_%s_image" % n] = at(r, r["cells"][i])
        for box, suf in contract.TAB_BOXES:
            d = round(box * r["fill"])
            files["theme_maintab_ico_%s_image%s" % (n, suf)] = muted(fit(em, box, d), tint)
            files["theme_maintab_ico_%s_focused_image%s" % (n, suf)] = fit(em, box, d)
    r = ic["passcode"]
    for i in range(4):
        em, where["theme_passcode_%02d_image" % (i + 1)] = at(r, r["cells"][i])
        files["theme_passcode_%02d_image" % (i + 1)] = muted(fit(em, contract.PASSCODE_BOX[0], r["diam"]), tint)
        files["theme_passcode_%02d_checked_image" % (i + 1)] = fit(em, contract.PASSCODE_BOX[0], r["diam"])
    r = ic["profile"]
    if "photo" in r:
        files["theme_profile_01_image"] = photo(r, *contract.PROFILE_BOX)
        where["theme_profile_01_image"] = os.path.basename(r["photo"])
    else:
        em, where["theme_profile_01_image"] = at(r)
        files["theme_profile_01_image"] = on_plate(em, *contract.PROFILE_BOX, plate(r), r["diam"])
    r = ic["add_friend"]
    em, where["theme_find_add_friend_button_image"] = at(r)
    files["theme_find_add_friend_button_image"] = on_plate(em, *contract.ADD_FRIEND_BOX, plate(r), r["diam"])
    files["theme_find_add_friend_button_pressed_image"] = on_plate(
        em, *contract.ADD_FRIEND_BOX, plate(r, "pressed_plate"), r["diam"])
    r = ic["keypad_back"]
    em, where["thma11y_passlock_keypad_back_button_icon"] = at(r)
    files["thma11y_passlock_keypad_back_button_icon"] = fit(em, contract.KEYPAD_BOX[0], r["diam"])
    r = ic["launcher"]
    if "photo" in r:
        files["icon"] = photo(r, *contract.LAUNCHER_BOX)
        where["icon"] = os.path.basename(r["photo"])
    else:
        em, where["icon"] = at(r)
        files["icon"] = on_plate(em, *contract.LAUNCHER_BOX, plate(r), r["diam"])
    files["thma11y_list_ico_arrowright"] = chevron(*contract.CHEVRON_RIGHT, False, tint)
    files["thma11y_list_ico_arrowup"] = chevron(*contract.CHEVRON_UP, True, tint)
    for name, im in files.items():
        im.save(os.path.join(out, name + ".png"))
    with open(os.path.join(out, "icons.json"), "w", encoding="utf-8") as f:
        json.dump(where, f, indent=1)
    print(len(files), "files")
