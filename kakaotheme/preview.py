"""Phone mock-ups of a theme, drawn from what the builder cut, for any theme (not only the anomaly one).
render(theme, build_dir, out_dir) reads <build_dir>/cut/ (cut.json + the four bubble PNGs) and
<build_dir>/icons/ (<resource name>.png, any subset) and writes five views, 720 px wide (1440 high; bubbles 1180), into out_dir:
home (friends list), chat (chat room), lock (passcode screen), apps (the phone's app screen with the
theme's launcher icon and name among other apps) and bubbles (each side at small, wide and tall sizes,
with the stretch bands and the padding box drawn), each a <view>.png and a <view>.zones.json.
It returns {view: png path} plus "launcher": the cut launcher PNG, when there is one. A picture that was not shipped is KakaoTalk's own: the tab icons, the default avatar, the
passcode slots, the add-friend and the keypad's delete glyph are drawn to look like it (Preview.own); any other is a grey placeholder glyph.
Needs only Pillow (it ships in kakaotheme/ alone); fonts: Malgun Gothic, else Pillow's.
Bubbles are stretched the way Android stretches a 9-patch: fixed cells copied, stretch bands scaled.

The zones: every element a user can point at is recorded in the same draw pass that paints it, so a
rect cannot drift from its pixels (Canvas.zone). <view>.zones.json is {view, w, h, roles, zones}; roles
maps each colour role the zones use to its hex. A zone is
  id     unique in the view ("<view>.<what>", a repeat gets ".2", ".3", ...)
  kind   ground (the base of home/chat: drop a picture, or colour it), picture (drop a picture),
         color (click for the role's colour), bubble (drop sets the bubble picture, click edits it),
         nav (click goes to the view named in `to`)
  role   the form's colour role of the colour (color, ground), else null: the palette name up to any "@"
         ("accent@section_title", a key still on KakaoTalk's own value, is the role "accent")
  key    the form image key a dropped file sets (ground, picture, bubble), else null
  shape  rect | round | circle, with the corner radius `r` for round; rect is [x0, y0, x1, y1] in view px
  z      0 ground; 1 cell fills and cards; 2 text and icons; 3 bars; 4 what sits on a bar (tab icons,
         badges, buttons, bar text). The topmost z under a point wins, then the smaller rect.
  slop   px a point may miss a thin zone (a divider, a line) and still hit it
  group  zones that show one picture (every avatar), or one side of the bubbles; highlighted together
  state  empty | filled | missing for a picture slot (empty: the placeholder is drawn)
  pan    {w, h, anchor} of a ground picture that is wider than the screen: its anchor can be dragged
  side   me | you for a bubble
  to     the view a nav zone leads to
  solid  the zone's rect is one flat fill of its role, so its centre pixel is that role's colour
A colour whose palette name is "clear" (a cell over a home picture) records no zone: a click falls
through to the ground below it."""
import json, os, re
from PIL import Image, ImageChops, ImageDraw, ImageFont
from . import contract
from .ground import cover, crop

S = 2                      # supersampling; the canvas is W*S x H*S, which is also the ground's size
W, H = 720, 1440
K = 2 / 3                  # xxhdpi px (the cut and the icons) -> output px
FD = "C:/Windows/Fonts/"
MAL, MALB = FD + "malgun.ttf", FD + "malgunbd.ttf"
KO = os.path.exists(MAL)   # Hangul sample text only when a font can draw it
GREY = (150, 156, 166)
STATUS_H, HEAD_H, NAV_H, TAB_H = 44, 72, 30, 96
VIEWS = ("home", "chat", "lock", "apps", "bubbles")

# resource name -> the form key of the picture it shows (what a drop on it sets)
PIC_KEY = {"thma11y_passlock_keypad_back_button_icon": "keypad_back", "theme_profile_01_image": "profile",
           "theme_find_add_friend_button_image": "add_friend", "theme_find_add_friend_button_pressed_image": "add_friend",
           "icon": "launcher"}
for _t in contract.TABS:
    for _f in ("", "focused_"):
        PIC_KEY["theme_maintab_ico_%s_%simage" % (_t, _f)] = "tabs." + _t
for _i in range(4):
    PIC_KEY["theme_passcode_%02d_image" % (_i + 1)] = PIC_KEY["theme_passcode_%02d_checked_image" % (_i + 1)] = "passcode.%d" % _i


def rgba(h):
    """'#RRGGBB' or Android's '#AARRGGBB' as an (r, g, b, a) tuple."""
    h = h.lstrip("#")
    a = 255
    if len(h) == 8:
        a, h = int(h[:2], 16), h[2:]
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


_fc = {}


def font(size, bold=False):
    px = max(1, round(size * S))
    if (px, bold) not in _fc:
        path = MALB if bold and os.path.exists(MALB) else MAL
        try:
            f = ImageFont.truetype(path, px) if os.path.exists(path) else ImageFont.load_default(px)
        except (OSError, TypeError):
            f = ImageFont.load_default()
        _fc[(px, bold)] = f
    return _fc[(px, bold)]


def tw(t, size, bold=False):
    return font(size, bold).getlength(t) / S


def wrap(t, size, maxw):
    out, cur = [], ""
    for wd in t.split():
        trial = (cur + " " + wd).strip()
        if cur and tw(trial, size) > maxw:
            out.append(cur)
            cur = wd
        else:
            cur = trial
    return out + [cur]


_COVER = {}   # (path, mtime_ns, size, w, h) -> (the picture scaled to cover w x h, its own size)


def cached_ground(path, w, h, anchor):
    """ground.ground with the scaled picture kept: the scale is most of the cost, and the anchor (a drag)
    moves only the crop, so it is not in the key. The file's stat is, so a replaced picture is read again.
    Returns the w x h image and the picture's own size."""
    st = os.stat(path)
    key = (path, st.st_mtime_ns, st.st_size, w, h)
    if key not in _COVER:
        if len(_COVER) >= 4:   # a cover image is ~12 MB at the screen's size: keep the latest few
            _COVER.pop(next(iter(_COVER)))
        with Image.open(path) as im:
            size = im.size
        _COVER[key] = (cover(path, w, h), size)
    im, size = _COVER[key]
    return crop(im, w, h, anchor), size


class Canvas:
    """RGB canvas in output px, drawn at S x; alpha fills blend over what is there. Records the zones."""

    def __init__(s, w, h, bg, view=""):
        s.w, s.h, s.view = w, h, view
        s.im = Image.new("RGB", (w * S, h * S), bg[:3])
        s.d = ImageDraw.Draw(s.im, "RGBA")
        s.zones, s._ids = [], {}

    def zone(s, id, kind, rect, z, key=None, role=None, group=None, shape="rect", r=0, slop=0, state=None,
             pan=None, side=None, to=None, solid=False):
        """Records a zone (see the module docstring); rect is in output px and is clipped to the canvas."""
        x0, y0, x1, y1 = (round(v) for v in rect)
        box = [max(0, x0), max(0, y0), min(s.w, x1), min(s.h, y1)]
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        zid = "%s.%s" % (s.view, id)
        n = s._ids[zid] = s._ids.get(zid, 0) + 1
        s.zones.append({"id": zid if n == 1 else "%s.%d" % (zid, n), "kind": kind, "role": role, "key": key,
                        "shape": shape, "r": round(r), "rect": box, "z": z, "slop": slop, "group": group,
                        "state": state, "pan": pan, "side": side, "to": to, "solid": solid})

    def ground(s, im):
        s.im.paste(im.resize(s.im.size, Image.LANCZOS) if im.size != s.im.size else im)

    def rect(s, x0, y0, x1, y1, c, r=0, outline=None, w=1):
        if c is not None and c[3] == 0:
            c = None
        if c is None and outline is None:   # PIL would outline in its default white
            return
        box = [round(x0 * S), round(y0 * S), round(x1 * S) - 1, round(y1 * S) - 1]
        if r:
            s.d.rounded_rectangle(box, r * S, fill=c, outline=outline, width=round(w * S))
        else:
            s.d.rectangle(box, fill=c, outline=outline, width=round(w * S))

    def oval(s, cx, cy, r, c):
        s.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=c)

    def line(s, pts, c, w):
        s.d.line([(x * S, y * S) for x, y in pts], fill=c, width=round(w * S), joint="curve")

    def text(s, x, y, t, size, c, anchor="l", bold=False):
        """Draws the text; returns its box (x0, y0, x1, y1) in output px."""
        f, a = font(size, bold), anchor + "m"
        s.d.text((x * S, y * S), t, font=f, fill=c, anchor=a)
        x0, y0, x1, y1 = s.d.textbbox((x * S, y * S), t, font=f, anchor=a)
        return x0 / S, y0 / S, x1 / S, y1 / S

    def paste(s, im, x, y, w, h, round_r=0):
        """An RGBA image scaled to w x h output px at (x, y), optionally with rounded corners."""
        im = im.resize((round(w * S), round(h * S)), Image.LANCZOS)
        a = im.getchannel("A")
        if round_r:
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], round_r * S, fill=255)
            a = ImageChops.multiply(a, m)
        s.im.paste(im.convert("RGB"), (round(x * S), round(y * S)), a)

    def done(s):
        # reduce is the exact S x S box average: 4 ms where LANCZOS took 50, and the same picture to within 1/255
        return s.im.reduce(S)


def placeholder(cv, x, y, w, h):
    """KakaoTalk keeps its own icon here: a neutral grey rounded outline with a dot."""
    cv.rect(x + 3, y + 3, x + w - 3, y + h - 3, None, r=min(w, h) * .22, outline=GREY + (200,), w=2)
    cv.oval(x + w / 2, y + h / 2, min(w, h) * .09, GREY + (200,))


# ---------------------------------------------------------------- KakaoTalk's own pictures
# What a slot shows while the theme leaves it empty is what KakaoTalk 26.10.2 itself shows. Drawn here at run
# time from shapes (no file of KakaoTalk's is read or shipped); the measures come from its default theme.
TAB_OFF, TAB_ON = (186, 188, 191), (47, 54, 62)   # the tab icon fills: #BABCBF, focused #2F363E
# The tabs' count and "N" badges: KakaoTalk draws them in the badge colour of its own settings (red by default,
# #FF462B on the phone), under any theme; no theme key reaches them (theme_tab_bannerbadge_background_color
# paints the tooltip over the tab bar, the light one shows nowhere).
TAB_BADGE = (255, 70, 43, 255)
PROFILE_TEAL = ((0x83, 0xDF, 0xD8), (0x59, 0xCD, 0xC6))   # the default avatar's square: a vertical gradient
# the default avatar's white figure on its 120 x 120 viewport: the shoulders, and the head (a circle)
PROFILE_BODY = ("M39.36,85.28C42.55,86.31 49.59,87 60,87C70.41,87 75.73,86.63 79.87,85.28C84.01,83.93 85.9,80.83 84.59,77.5"
                "C82.43,71.98 76.45,65.43 59.78,65.43C43.11,65.43 37.56,72.02 35.4,77.53C34.09,80.86 36.17,84.25 39.36,85.28Z")
PROFILE_HEAD = (59.79, 47.32, 14.41)   # centre x, y, radius
# the friends tab: shoulders and head on a 28 x 28 viewport; the chats tab: one bubble with its tail
TAB_BODY = ("M6.296,23.493C7.487,23.881 10.115,24.14 14.001,24.14C17.886,24.14 19.87,23.999 21.417,23.493C22.965,22.987 23.667,21.821 "
            "23.179,20.57C22.372,18.5 20.143,16.041 13.92,16.041C7.698,16.041 5.625,18.513 4.818,20.584C4.33,21.834 5.106,23.106 "
            "6.296,23.493Z")
TAB_BUBBLE = ("M14.001,3.803C19.553,3.803 24.083,7.707 24.083,12.585C24.083,17.452 19.553,21.356 14.001,21.356C13.464,21.356 "
              "12.937,21.326 12.421,21.256L12.341,21.241L9.591,23.285C8.71,23.939 7.459,23.314 7.453,22.217L7.436,19.247L7.415,19.23"
              "C4.961,17.462 3.957,15.803 3.918,12.773V12.575C3.918,7.707 8.448,3.803 14.001,3.803Z")


def path_polys(d, steps=14):
    """The contours of a path of absolute M L H V C Z commands (Android vector data), curves cut into short lines."""
    out, cur, pos = [], [], (0.0, 0.0)
    for cmd, args in re.findall(r"([MLHVCZ])([^MLHVCZ]*)", d):
        v = [float(x) for x in re.findall(r"-?\d*\.?\d+", args)]
        if cmd == "Z":
            if cur:
                out.append(cur)
            cur = []
        elif cmd in "ML":
            for i in range(0, len(v), 2):
                pos = (v[i], v[i + 1])
                if cmd == "M" and i == 0:
                    cur = []
                cur.append(pos)
        elif cmd == "H":
            pos = (v[0], pos[1])
            cur.append(pos)
        elif cmd == "V":
            pos = (pos[0], v[0])
            cur.append(pos)
        else:
            for i in range(0, len(v), 6):
                (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pos, v[i:i + 2], v[i + 2:i + 4], v[i + 4:i + 6]
                for j in range(1, steps + 1):
                    t = j / steps
                    a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
                    cur.append((a * x0 + b * x1 + c * x2 + e * x3, a * y0 + b * y1 + c * y2 + e * y3))
                pos = (x3, y3)
    return out


def shape_mask(w, h, vw, vh, fn, over=4):
    """A w x h px mask (L) of what fn paints: fn(d, P, k) draws with 255 (0 cuts a hole) on a vw x vh viewport laid
    centred and uniformly scaled in the mask; P maps a viewport point to px and k is px per unit. Drawn at `over` x."""
    k = min(w / vw, h / vh) * over
    ox, oy = (w * over - vw * k) / 2, (h * over - vh * k) / 2
    im = Image.new("L", (w * over, h * over), 0)
    fn(ImageDraw.Draw(im), lambda x, y: (ox + x * k, oy + y * k), k)
    return im.resize((w, h), Image.LANCZOS)


def tint(mask, c):
    """The mask as a picture of colour c (rgba): c's alpha scales the mask."""
    im = Image.new("RGBA", mask.size, c[:3] + (0,))
    im.putalpha(mask.point(lambda v: v * c[3] // 255))
    return im


def _poly(d, P, pts, fill=255):
    d.polygon([P(x, y) for x, y in pts], fill=fill)


def _disc(d, P, cx, cy, r, fill=255):
    d.ellipse([P(cx - r, cy - r), P(cx + r, cy + r)], fill=fill)


def _tab_friends(d, P, k):
    for poly in path_polys(TAB_BODY):
        _poly(d, P, poly)
    _disc(d, P, 13.922, 9.238, 5.378)


def _tab_chats(d, P, k):
    for poly in path_polys(TAB_BUBBLE):
        _poly(d, P, poly)


def _tab_now(d, P, k):   # a bubble with a play triangle cut out of it
    _tab_chats(d, P, k)
    _poly(d, P, [(11.5, 8.8), (11.5, 16.4), (17.9, 12.6)], 0)


def _tab_shopping(d, P, k):   # a bag: the body and the handle's arch
    d.rounded_rectangle([P(4.6, 9.7), P(23.4, 23.9)], round(3 * k), fill=255)
    d.arc([P(9.3, 4.2), P(18.7, 15)], 180, 360, fill=255, width=round(2.6 * k))


def _tab_more(d, P, k):
    for x in (5.0, 14.0, 22.9):
        _disc(d, P, x, 14.0, 2.9)


def _tab_call(d, P, k):   # a handset: a thick bow with a blunt earpiece and mouthpiece at its ends
    (x0, y0), (x1, y1), (x2, y2) = (7.4, 7.0), (10.0, 18.0), (21.0, 20.6)
    pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t * t * x2, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t * t * y2)
           for t in (i / 30 for i in range(31))]
    d.line([P(x, y) for x, y in pts], fill=255, width=round(6.2 * k), joint="curve")
    for cx, cy in ((x0, y0), (x2, y2)):   # the earpiece and the mouthpiece: blunt, wider than the bow
        _disc(d, P, cx, cy, 3.9)


def _tab_local(d, P, k):   # a map pin with a hole
    _disc(d, P, 14, 11.9, 9.5)
    _poly(d, P, [(5.9, 16.6), (14, 25.6), (22.1, 16.6)])
    _disc(d, P, 14, 11.6, 3.3, 0)


def _tab_piccoma(d, P, k):   # an open book
    d.rounded_rectangle([P(4.2, 5.2), P(23.8, 22.8)], round(3 * k), fill=255)
    d.rectangle([P(13.2, 4.8), P(14.8, 23.2)], fill=0)


def _bell_off(d, P, k):   # the muted-chat mark: a bell with a slash, a gap cut beside the slash
    d.rounded_rectangle([P(6, 3), P(18, 17)], round(6 * k), fill=255)   # dome
    _poly(d, P, [(5, 15), (19, 15), (20, 17.5), (4, 17.5)])            # flare
    d.pieslice([P(9.5, 16.5), P(14.5, 21.5)], 0, 180, fill=255)        # clapper
    d.line([P(5.5, 22), P(21.5, 5)], fill=0, width=round(5 * k))       # the gap
    d.line([P(4.2, 20.8), P(20.2, 3.8)], fill=255, width=round(2.2 * k))   # the slash


TAB_GLYPH = {"friends": _tab_friends, "chats": _tab_chats, "now": _tab_now, "shopping": _tab_shopping, "more": _tab_more,
             "call": _tab_call, "local": _tab_local, "piccoma": _tab_piccoma}


def profile_image(n):
    """KakaoTalk's default avatar, n px square (RGBA): the teal square (white under it at 20 %, a further 8 % white over it)
    with the white figure fading from 75 % to 50 % opaque down its height."""
    top, bottom = (Image.new("RGB", (n, n), c) for c in PROFILE_TEAL)
    im = Image.blend(Image.new("RGB", (n, n), (255, 255, 255)), Image.composite(bottom, top, Image.linear_gradient("L").resize((n, n))), .8)
    im = Image.blend(im, Image.new("RGB", (n, n), (255, 255, 255)), .08)

    def figure(d, P, k):
        for poly in path_polys(PROFILE_BODY):
            _poly(d, P, poly)
        _disc(d, P, *PROFILE_HEAD)

    ramp = Image.new("L", (1, n))   # the figure's alpha by row: #BF at y 33 to #7F at y 87 of 120, held beyond
    ramp.putdata([round(191 + (127 - 191) * min(1, max(0, (y / n * 120 - 33) / 54))) for y in range(n)])
    im.paste((255, 255, 255), mask=ImageChops.multiply(shape_mask(n, n, 120, 120, figure), ramp.resize((n, n))))
    return im.convert("RGBA")


def segments(total, bands):
    """[(start, end, stretch?)] over 0..total from the stretch bands."""
    out, pos = [], 0
    for a, b in sorted((max(0, a), min(total, b)) for a, b in bands):
        if b <= a:
            continue
        if a > pos:
            out.append((pos, a, False))
        out.append((a, b, True))
        pos = b
    if pos < total:
        out.append((pos, total, False))
    return out


class Preview:
    def __init__(s, theme, build_dir):
        s.t = theme
        s.pal, s.cols = theme["palette"], theme["colors"]
        s.cut_dir = os.path.join(build_dir, "cut")
        s.icon_dir = os.path.join(build_dir, "icons")
        s._icons, s._cut, s._ground = {}, {}, {}
        s.last_bands = ([], [])   # the stretch bands (output px) of the pane s.nine drew last
        p = os.path.join(s.cut_dir, "cut.json")
        meta = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}
        for n, m in meta.items():
            f = os.path.join(s.cut_dir, n + ".png")
            if os.path.isfile(f):
                s._cut[n] = (Image.open(f).convert("RGBA"), m)

    # ---------------------------------------------------------------- colours, icons, grounds
    def c(s, key):
        """A contract colour as rgba (alpha kept: a 'clear' cell lets the ground show)."""
        return rgba(s.pal.get(s.cols.get(key), "#808080"))

    def solid(s, key):
        return s.c(key)[:3] + (255,)

    def icon(s, name):
        if name not in s._icons:
            f = os.path.join(s.icon_dir, name + ".png")
            s._icons[name] = Image.open(f).convert("RGBA") if os.path.isfile(f) else None
        return s._icons[name]

    def ground(s, name):
        """(the ground image at the canvas size or None, state, pan): see the zone fields."""
        g = s.t["grounds"]
        if name not in s._ground:
            f, anchor = g.get(name), g.get("anchor", 0.5)
            if f and os.path.isfile(f):
                im, (pw, ph) = cached_ground(f, W * S, H * S, anchor)
                s._ground[name] = (im, "filled", {"w": pw, "h": ph, "anchor": anchor} if pw * 2 > ph else None)
            else:
                s._ground[name] = (None, "missing" if f else "empty", None)
        return s._ground[name]

    def screen(s, view, ground_name, color_key, key):
        """The canvas of home or chat: the base colour, the ground picture, and the ground's zone."""
        g, state, pan = s.ground(ground_name)
        cv = Canvas(W, H, s.solid(color_key), view)
        if g is not None:
            cv.ground(g)
        cv.zone("ground", "ground", (0, 0, W, H), 0, key=key, role=s.cols[color_key].split("@")[0], state=state, pan=pan)
        return cv

    def mark(s, cv, rect, key, z, slop=0, solid=False, shape="rect", r=0, id=None):
        """Records the zone of an element painted with contract colour `key`: its role is the palette name up to
        any "@" (the GUI matches zones by form role; "accent@section_title" is the role "accent").
        A 'clear' colour records nothing (the cell rule): the click goes to the ground below."""
        role = s.cols[key]
        if role != "clear":
            cv.zone(id or key.replace("theme_", "", 1).replace("thma11y_", "", 1), "color", rect, z, role=role.split("@")[0],
                    slop=slop, solid=solid, shape=shape, r=r)

    def txt(s, cv, x, y, t, size, key, z=2, anchor="l", bold=False, id=None):
        """Draws text in contract colour `key` and records its box as that colour's zone; returns the box."""
        b = cv.text(x, y, t, size, s.c(key), anchor, bold)
        s.mark(cv, b, key, z, id=id)
        return b

    def own(s, name, w, h):
        """KakaoTalk's own picture for the empty slot `name`, w x h output px, as an RGBA image at the canvas scale;
        None where there is none to draw (the caller shows the placeholder). Measures are from its default theme:
        the empty passcode slot is a 46 x 6 bar of #111111 at alpha 89 on a 132 px box, the checked one a dot of
        radius 7.5 on 44 in theme_passcode_color, the add-friend glyph a head, shoulders and a plus on 132 x 108."""
        n = (round(w * S), round(h * S))
        m = re.fullmatch(r"theme_maintab_ico_(\w+?)(_focused)?_image", name)
        if m and m[1] in TAB_GLYPH:
            return tint(shape_mask(*n, 28, 28, TAB_GLYPH[m[1]]), (TAB_ON if m[2] else TAB_OFF) + (255,))
        if name == "theme_profile_01_image":
            return profile_image(n[0])
        if re.fullmatch(r"theme_passcode_0\d_image", name):
            return tint(shape_mask(*n, 132, 132, lambda d, P, k: d.rectangle([P(44, 63), P(90, 69)], fill=255)), (17, 17, 17, 89))
        if re.fullmatch(r"theme_passcode_0\d_checked_image", name):
            return tint(shape_mask(*n, 44, 44, lambda d, P, k: _disc(d, P, 22, 22, 7.5)), s.c("theme_passcode_color"))
        if name == "theme_find_add_friend_button_image":
            def person_plus(d, P, k):
                _disc(d, P, 62.5, 46, 10)
                d.pieslice([P(46, 58), P(80, 86)], 180, 360, fill=255)   # the shoulders: the top half of an ellipse...
                d.rectangle([P(46, 72), P(80, 90)], fill=0)               # ...cut flat where it meets the base line
                d.rectangle([P(76, 50.5), P(93, 56)], fill=255)
                d.rectangle([P(81.5, 44.5), P(87, 62)], fill=255)
            return tint(shape_mask(*n, 132, 108, person_plus), s.c("theme_header_color"))
        if name == "thma11y_passlock_keypad_back_button_icon":
            def delete_key(d, P, k):   # a tag pointing left with a cross in it
                pts = [P(8, 36), P(25, 20), P(63, 20), P(63, 52), P(25, 52), P(8, 36)]
                d.line(pts, fill=255, width=round(3.5 * k), joint="curve")
                d.line([P(36, 29), P(52, 43)], fill=255, width=round(3.5 * k))
                d.line([P(52, 29), P(36, 43)], fill=255, width=round(3.5 * k))
            return tint(shape_mask(*n, 72, 72, delete_key), s.c("theme_passcode_keypad_color"))
        return None

    def pic(s, cv, name, x, y, w, h, round_r=0, z=2, zone=None):
        """A shipped icon, else KakaoTalk's own (Preview.own), else the grey placeholder; its zone is `zone`
        (default: the icon's own box)."""
        im = s.icon(name)
        drawn = s.own(name, w, h) if im is None else im
        if drawn is None:
            placeholder(cv, x, y, w, h)
        else:
            cv.paste(drawn, x, y, w, h, round_r)
        key = PIC_KEY.get(name)
        if key:
            cv.zone(key, "picture", zone or (x, y, x + w, y + h), z, key=key, group=key, state="empty" if im is None else "filled",
                    shape="round" if round_r else "rect", r=round_r)

    # ---------------------------------------------------------------- 9-patch
    def nine(s, cv, name, x, y, cw, ch):
        """Draws the cut pane so that its padding box has the size (cw, ch) output px; its top-left is
        (x, y). Returns (width, height, text x, text y); s.last_bands has its stretch bands. Without the
        cut, a plain rounded box."""
        s.last_bands = ([], [])
        if name not in s._cut:
            cv.rect(x, y, x + cw + 28, y + ch + 20, s.c("theme_body_secondary_cell_color"), r=14,
                    outline=s.c("theme_body_cell_border_color"), w=1)
            return cw + 28, ch + 20, x + 14, y + 10
        src, m = s._cut[name]
        iw, ih = src.size
        p = m["pad"]
        xs, ys = segments(iw, m["x"]), segments(ih, m["y"])
        fx = sum(b - a for a, b, st in xs if not st) * K
        fy = sum(b - a for a, b, st in ys if not st) * K
        sx = sum(b - a for a, b, st in xs if st)
        sy = sum(b - a for a, b, st in ys if st)
        tw_, th_ = cw + (p["l"] + p["r"]) * K, ch + (p["t"] + p["b"]) * K
        tw_, th_ = (max(tw_, fx) if sx else fx), (max(th_, fy) if sy else fy)

        def spans(segs, stretch, extra):
            out, pos = [], 0
            for a, b, st in segs:
                n = extra * (b - a) / stretch if st else (b - a) * K
                out.append((a, b, pos, n))
                pos += n
            return out

        X, Y = spans(xs, sx, tw_ - fx), spans(ys, sy, th_ - fy)
        s.last_bands = ([(x + px, x + px + nw) for (_, _, st), (_, _, px, nw) in zip(xs, X) if st],
                        [(y + py, y + py + nh) for (_, _, st), (_, _, py, nh) in zip(ys, Y) if st])
        for a, b, px, nw in X:
            for c_, d, py, nh in Y:
                x0, y0 = round((x + px) * S), round((y + py) * S)
                x1, y1 = round((x + px + nw) * S), round((y + py + nh) * S)
                if x1 > x0 and y1 > y0:
                    cell = src.crop((a, c_, b, d)).resize((x1 - x0, y1 - y0), Image.LANCZOS)
                    cv.im.paste(cell.convert("RGB"), (x0, y0), cell.getchannel("A"))
        return tw_, th_, x + p["l"] * K, y + p["t"] * K

    def bubble(s, cv, who, first, x, y, lines, size=26, lh=36, fixed=None, right=False):
        """One bubble holding `lines`; (x, y) is its left (or, right=True, right) top. Returns (x, y, w, h).
        Records the bubble (a drop sets the bubble picture) and, above it, its text (the colour)."""
        name = "theme_chatroom_bubble_%s_%s_image" % (who, "01" if first else "02")
        cw, ch = fixed or (max(tw(l, size) for l in lines) + 2, lh * len(lines))
        if right:       # measure first, then place; the pane's size does not depend on x
            probe = Canvas(8, 8, (0, 0, 0))
            bw, bh, _, _ = s.nine(probe, name, 0, 0, cw, ch)
            x -= bw
        bw, bh, tx, ty = s.nine(cv, name, x, y, cw, ch)
        cv.zone("bubble." + who, "bubble", (x, y, x + bw, y + bh), 2, key="bubble.file", group="bubble." + who, side=who,
                state="empty" if s.t["bubble"].get("style") == "drawn" else "filled")
        ckey = "theme_chatroom_bubble_%s_color" % who
        col = s.c(ckey)
        boxes = []
        for j, l in enumerate(lines):
            if ty + lh * (j + .5) > y + bh:
                break
            boxes.append(cv.text(tx, ty + lh * (j + .5), l, size, col))
        if boxes:
            s.mark(cv, (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)),
                   ckey, 3, id="bubble.%s_text" % who)
        return x, y, bw, bh

    # ---------------------------------------------------------------- shared pieces
    def status(s, cv):
        c = s.c("theme_title_color")
        s.txt(cv, 24, 22, "9:41", 18, "theme_title_color", bold=True, id="status.clock")
        cv.rect(W - 62, 15, W - 30, 29, None, r=3, outline=c, w=2)
        cv.rect(W - 59, 18, W - 46, 26, c)
        s.mark(cv, (W - 62, 15, W - 30, 29), "theme_title_color", 2, id="status.battery")

    def nav(s, cv):
        cv.rect(0, H - NAV_H, W, H, s.c("theme_navigationbar_background_color"))
        s.mark(cv, (0, H - NAV_H, W, H), "theme_navigationbar_background_color", 3, solid=True)
        cv.rect(W / 2 - 40, H - 14, W / 2 + 40, H - 11, s.c("theme_title_color")[:3] + (120,), r=2)
        s.mark(cv, (W / 2 - 40, H - 14, W / 2 + 40, H - 11), "theme_title_color", 4, slop=6, id="nav.pill")

    def search(s, cv, cx, cy, key):
        c = s.c(key)
        cv.d.ellipse([(cx - 11) * S, (cy - 13) * S, (cx + 9) * S, (cy + 7) * S], outline=c, width=2 * S)
        cv.line([(cx + 7, cy + 5), (cx + 15, cy + 13)], c, 2.5)
        s.mark(cv, (cx - 11, cy - 13, cx + 16, cy + 14), key, 2, id="search")

    def back(s, cv, cy, key):
        """The '<' of a header at its left edge, in contract colour `key`."""
        cv.line([(34, cy - 12), (22, cy), (34, cy + 12)], s.c(key), 3)

    def tab_bar(s, cv, focus=0):
        y = H - NAV_H - TAB_H
        cv.rect(0, y, W, y + TAB_H, s.solid("theme_background_color"))   # the phone paints the bar, not the ground
        s.mark(cv, (0, y, W, y + TAB_H), "theme_background_color", 3, solid=True, id="tab_bar")   # so it is always bg
        cv.rect(0, y, W, y + TAB_H, s.c("theme_maintab_cell_color"))
        # no top line: KakaoTalk 26 draws none, whatever thma11y_main_tab_bar_line_color says (checked on the phone)
        for i, n in enumerate(contract.TABS):
            nm = "theme_maintab_ico_%s_%simage" % (n, "focused_" if i == focus else "")
            # the zone is the whole 90 px column: the 56 px icon is a small target
            s.pic(cv, nm, (i + .5) * W / 8 - 28, y + 20, 56, 56, z=4, zone=(i * W / 8, y, (i + 1) * W / 8, y + TAB_H))
        for i, label in ((1, "3"), (2, "N")):   # not a zone: no theme colour reaches them (TAB_BADGE)
            bx = (i + .5) * W / 8 + 8
            cv.rect(bx, y + 10, bx + 26, y + 30, TAB_BADGE, r=10)
            cv.text(bx + 13, y + 20, label, 14, (255, 255, 255, 255), "m", bold=True)

    # ---------------------------------------------------------------- the views
    def home(s):
        cv = s.screen("home", "theme_background_image", "theme_background_color", "home")
        s.status(cv)
        cy = STATUS_H + HEAD_H / 2
        cv.rect(0, STATUS_H, W, STATUS_H + HEAD_H, s.c("theme_header_cell_color"))
        s.mark(cv, (0, STATUS_H, W, STATUS_H + HEAD_H), "theme_header_cell_color", 1, solid=True)
        s.back(cv, cy, "theme_header_color")
        cv.zone("back", "nav", (0, STATUS_H, 50, STATUS_H + HEAD_H), 2, to="lock")   # the way to the lock screen
        s.txt(cv, 52, cy, "친구" if KO else "Friends", 30, "theme_header_color", bold=True, id="header.title")
        s.search(cv, W - 150, cy, "theme_header_color")
        s.pic(cv, "theme_find_add_friend_button_image", W - 24 - 84, STATUS_H + 2, 84, 68)
        y = STATUS_H + HEAD_H

        def row(y, name, status, h, pressed=False, size=64, muted=False):
            s.mark(cv, (0, y, W, y + h), "theme_body_cell_pressed_color" if pressed else "theme_body_cell_color", 1, solid=True)
            cv.rect(0, y, W, y + h, s.c("theme_body_cell_pressed_color" if pressed else "theme_body_cell_color"))
            s.pic(cv, "theme_profile_01_image", 24, y + (h - size) / 2, size, size, size * .36)
            nb = s.txt(cv, 24 + size + 18, y + h / 2 - 14, name, 22,
                       "theme_title_pressed_color" if pressed else "theme_title_color", bold=True, id="row.name")
            s.txt(cv, 24 + size + 18, y + h / 2 + 15, status, 18,
                  "theme_description_pressed_color" if pressed else "theme_description_color", id="row.status")
            # No dividers: KakaoTalk 26 draws none. theme_body_cell_border_color shows only as the muted-chat bell
            # (the chats list's; shown here so the colour has a place), checked on the phone with the probe theme.
            if muted:
                bx, by = nb[2] + 8, (nb[1] + nb[3]) / 2 - 10
                cv.paste(tint(shape_mask(20 * S, 20 * S, 24, 24, _bell_off), s.c("theme_body_cell_border_color")), bx, by, 20, 20)
                s.mark(cv, (bx, by, bx + 20, by + 20), "theme_body_cell_border_color", 2, slop=6, id="row.muted")

        row(y, "내 이름" if KO else "My name", "오늘도 좋은 하루" if KO else "Have a nice day", 104, size=72)
        y += 104
        cv.rect(24, y + 6, W - 24, y + 70, s.c("theme_body_secondary_cell_color"), r=14)
        s.mark(cv, (24, y + 6, W - 24, y + 70), "theme_body_secondary_cell_color", 1, solid=True, shape="round", r=14, id="card")
        s.txt(cv, 44, y + 38, "오늘 생일인 친구가 있어요" if KO else "A friend has a birthday today", 19, "theme_paragraph_color",
              id="card.text")
        y += 84

        def section(y, label):
            s.txt(cv, 24, y + 22, label, 17, "theme_section_title_color", bold=True, id="section")
            return y + 44

        fav = [("하나", "오늘도 화이팅"), ("Dana Reyes", "Coffee later?")] if KO else [("Hana", "Keep going"), ("Dana Reyes", "Coffee later?")]
        fr = [("Alex", "Busy"), ("민서", "밤 테마 만드는 중"), ("Ana Friedman", "Back in five"), ("Chris Park", "Offline"),
              ("Evelyn", "Reading"), ("Frank", "No status")] if KO else \
             [("Alex", "Busy"), ("Minseo", "Building a theme"), ("Ana Friedman", "Back in five"), ("Chris Park", "Offline"),
              ("Evelyn", "Reading"), ("Frank", "No status")]
        y = section(y, ("즐겨찾기 %d" if KO else "Favorites %d") % len(fav))
        for n, st in fav:
            row(y, n, st, 100, muted=(n == "Dana Reyes"))
            y += 100
        y = section(y, ("친구 %d" if KO else "Friends %d") % len(fr))
        for i, (n, st) in enumerate(fr):
            row(y, n, st, 100, pressed=(i == 2))
            y += 100
        s.tab_bar(cv)
        s.nav(cv)
        return cv

    def chat(s):
        cv = s.screen("chat", "theme_chatroom_background_image", "theme_chatroom_background_color", "chat")
        s.status(cv)
        hc = s.c("theme_header_color")
        cv.rect(0, STATUS_H, W, STATUS_H + HEAD_H, s.c("theme_header_cell_color"))
        s.mark(cv, (0, STATUS_H, W, STATUS_H + HEAD_H), "theme_header_cell_color", 1, solid=True)
        cy = STATUS_H + HEAD_H / 2
        s.back(cv, cy, "theme_header_color")
        s.mark(cv, (22, cy - 12, 34, cy + 12), "theme_header_color", 2, id="back")
        s.txt(cv, 56, cy, "하나" if KO else "Hana", 26, "theme_header_color", bold=True, id="header.title")
        s.search(cv, W - 110, cy, "theme_header_color")
        for i in range(3):
            cv.line([(W - 52, cy - 10 + i * 10), (W - 28, cy - 10 + i * 10)], hc, 2.5)
        s.mark(cv, (W - 52, cy - 11, W - 28, cy + 11), "theme_header_color", 2, id="menu")
        label = "2026년 11월 28일 토요일" if KO else "Saturday, November 28, 2026"
        pw = tw(label, 17) + 36
        cv.rect(W / 2 - pw / 2, 138, W / 2 + pw / 2, 172, s.c("theme_body_secondary_cell_color"), r=17)
        s.mark(cv, (W / 2 - pw / 2, 138, W / 2 + pw / 2, 172), "theme_body_secondary_cell_color", 1, shape="round", r=17, id="date_pill")
        s.txt(cv, W / 2, 155, label, 17, "theme_description_color", anchor="m", id="date")
        msgs = [("you", "안녕! 오늘 저녁에 시간 돼?"), ("you", "보여줄 게 있어."), ("me", "응, 어디서 볼까?"),
                ("me", "십 분만 기다려 줘."), ("you", "옥상에서 보자. 바람 불 테니까 겉옷 챙겨 와."),
                ("me", "내가 먼저 도착할게"), ("you", "좋아, 곧 봐요")] if KO else \
               [("you", "Hey, are you free tonight?"), ("you", "Got something to show you."), ("me", "Sure. Where?"),
                ("me", "Give me ten minutes."), ("you", "Rooftop, the usual spot. Bring a jacket, it gets windy."),
                ("me", "I will get there first"), ("you", "Great, see you soon")]
        y = 196
        for i, (who, t) in enumerate(msgs):
            first = i == 0 or msgs[i - 1][0] != who
            last = i == len(msgs) - 1 or msgs[i + 1][0] != who
            lines = wrap(t, 26, 330)
            if who == "you":
                bx = 84
                if first:
                    s.pic(cv, "theme_profile_01_image", 20, y, 52, 52, 19)
                    s.txt(cv, bx + 4, y + 10, "하나" if KO else "Hana", 16, "theme_description_color", id="sender")
                    y += 24
                bx, by, bw, bh = s.bubble(cv, who, first, bx, y, lines)
                if last:
                    s.txt(cv, bx + bw + 8, by + bh - 14, "오후 9:41" if KO else "9:41 PM", 14, "theme_description_color", id="time")
            else:
                bx, by, bw, bh = s.bubble(cv, who, first, W - 20, y, lines, right=True)
                s.txt(cv, bx - 8, by + bh - (40 if last else 14), "1", 15, "theme_chatroom_unread_count_color", anchor="r",
                      bold=True, id="unread")
                if last:
                    s.txt(cv, bx - 8, by + bh - 14, "오후 9:42" if KO else "9:42 PM", 14, "theme_description_color", anchor="r", id="time")
            y = by + bh + (6 if not last else 20)
        # new-message bar, then the input bar
        nc = s.c("theme_notification_color")
        cv.rect(20, 1236, W - 20, 1290, s.c("theme_notification_background_color"), r=10)
        s.mark(cv, (20, 1236, W - 20, 1290), "theme_notification_background_color", 3, solid=True, shape="round", r=10,
               id="notification")
        s.txt(cv, 40, 1263, "하나" if KO else "Hana", 20, "theme_notification_color", 4, bold=True, id="notification.name")
        s.txt(cv, 100, 1263, "좋아, 곧 봐요" if KO else "Great, see you soon", 20, "theme_notification_color", 4, id="notification.text")
        cv.line([(W - 56, 1257), (W - 48, 1267), (W - 40, 1257)], nc, 2.5)
        s.mark(cv, (W - 58, 1255, W - 38, 1269), "theme_notification_color", 4, id="notification.chevron")
        iy = H - NAV_H - 84
        cv.rect(0, iy, W, H - NAV_H, s.c("theme_chatroom_input_bar_background_color"))
        s.mark(cv, (0, iy, W, H - NAV_H), "theme_chatroom_input_bar_background_color", 3, id="input_bar")
        cv.oval(48, iy + 42, 26, s.c("theme_chatroom_input_bar_menu_button_color"))
        s.mark(cv, (22, iy + 16, 74, iy + 68), "theme_chatroom_input_bar_menu_button_color", 4, shape="circle", r=26, id="plus")
        mi = s.c("theme_chatroom_input_bar_menu_icon_color")
        cv.line([(36, iy + 42), (60, iy + 42)], mi, 3)
        cv.line([(48, iy + 30), (48, iy + 54)], mi, 3)
        s.mark(cv, (36, iy + 30, 60, iy + 54), "theme_chatroom_input_bar_menu_icon_color", 4, id="plus.icon")
        cv.rect(86, iy + 14, W - 96, iy + 70, s.c("theme_body_cell_pressed_color"), r=28,
                outline=s.c("theme_body_cell_border_color"), w=1)
        s.mark(cv, (86, iy + 14, W - 96, iy + 70), "theme_body_cell_pressed_color", 4, solid=True, shape="round", r=28, id="field")
        s.txt(cv, 108, iy + 42, "곧 도착해요" if KO else "On my way", 22, "theme_chatroom_input_bar_color", 4, id="field.text")
        cv.oval(W - 48, iy + 42, 26, s.c("theme_chatroom_input_bar_send_button_color"))
        s.mark(cv, (W - 74, iy + 16, W - 22, iy + 68), "theme_chatroom_input_bar_send_button_color", 4, shape="circle", r=26, id="send")
        sc = s.c("theme_chatroom_input_bar_send_icon_color")
        cv.line([(W - 48, iy + 54), (W - 48, iy + 31)], sc, 3)
        cv.line([(W - 58, iy + 40), (W - 48, iy + 30), (W - 38, iy + 40)], sc, 3)
        s.mark(cv, (W - 58, iy + 30, W - 38, iy + 54), "theme_chatroom_input_bar_send_icon_color", 4, id="send.icon")
        s.nav(cv)
        return cv

    def lock(s):
        """The passcode screen: two slots checked, two empty, a keypad with the 5 pressed, the delete key."""
        cv = Canvas(W, H, s.solid("theme_passcode_background_color"), "lock")
        s.mark(cv, (0, 0, W, H), "theme_passcode_background_color", 0, solid=True, id="background")
        s.status(cv)
        cy = STATUS_H + HEAD_H / 2
        s.back(cv, cy, "theme_passcode_color")
        cv.zone("back", "nav", (0, STATUS_H, 56, STATUS_H + HEAD_H), 2, to="home")
        s.txt(cv, W / 2, 230, "비밀번호를 입력해 주세요" if KO else "Enter your passcode", 28, "theme_passcode_color", anchor="m",
              id="prompt")
        for i in range(4):   # slots 0-1 are drawn checked, 2-3 empty; a picture serves both states
            s.pic(cv, "theme_passcode_%02d%s_image" % (i + 1, "_checked" if i < 2 else ""), 124 + 128 * i, 290, 88, 88)
        cv.rect(0, 540, W, H - NAV_H, s.c("theme_passcode_keypad_background_color"))
        s.mark(cv, (0, 540, W, H - NAV_H), "theme_passcode_keypad_background_color", 1, solid=True, id="keypad")
        for t, x, y in [(str(d), 120 + 240 * ((d - 1) % 3), 660 + 140 * ((d - 1) // 3)) for d in range(1, 10)] + [("0", 360, 1080)]:
            if t == "5":
                cv.oval(x, y, 58, s.c("theme_passcode_keypad_pressed_background_color"))
                s.mark(cv, (x - 58, y - 58, x + 58, y + 58), "theme_passcode_keypad_pressed_background_color", 2, shape="circle", r=58,
                       id="keypad.pressed")
                s.txt(cv, x, y, t, 40, "theme_passcode_keypad_pressed_color", 3, "m", id="keypad.5")
            else:
                s.txt(cv, x, y, t, 40, "theme_passcode_keypad_color", 2, "m", id="keypad." + t)
        s.pic(cv, "thma11y_passlock_keypad_back_button_icon", 600 - 36, 1080 - 36, 72, 72)
        s.nav(cv)
        return cv

    def apps(s):
        """The phone's own app screen with this theme's app on it: its launcher icon and its name. Nothing else
        here is the theme's (the wallpaper, the other apps and the bars are the phone's), so the other apps are
        blank grey tiles with no letter or name, there only to say where the icon is seen, and the one zone is
        the icon: a drop or a click sets the launcher picture."""
        cv = Canvas(W, H, (0, 0, 0), "apps")
        top, bottom = Image.new("RGB", (256, 256), (58, 64, 78)), Image.new("RGB", (256, 256), (30, 32, 38))
        cv.ground(Image.composite(bottom, top, Image.linear_gradient("L")).resize((W * S, H * S), Image.BILINEAR))
        white, ghost = (255, 255, 255, 255), (255, 255, 255, 34)
        cv.text(24, 22, "9:41", 18, white, bold=True)
        cv.rect(W - 62, 15, W - 30, 29, None, r=3, outline=white, w=2)
        cv.rect(W - 59, 18, W - 46, 26, white)
        cv.rect(40, 96, W - 40, 152, ghost, r=28)   # the phone's search bar, blank like the other apps
        title = s.t.get("title") or {}
        name = (title.get("ko") if KO else None) or title.get("") or next((v for v in title.values() if v), "") or "Theme"
        size, cell = 112, W / 4

        def label(cx, y, t):
            while tw(t, 20) > cell - 16 and len(t) > 1:   # a launcher cuts a long name with an ellipsis
                t = t[:-2] + "…" if t.endswith("…") else t[:-1] + "…"
            cv.text(cx + 1, y + 1, t, 20, (0, 0, 0, 110), "m")
            cv.text(cx, y, t, 20, white, "m")

        def other(x, y, n=size, named=True):   # another app: a blank tile and a bar where its name would be
            cv.rect(x, y, x + n, y + n, ghost, r=round(n * .26))   # whole: a fractional radius overlaps PIL's corner pieces, seams in a see-through fill
            if named:
                cv.rect(x + n / 2 - 30, y + n + 21, x + n / 2 + 30, y + n + 31, ghost, r=5)

        for i in range(16):
            cx, y = (i % 4 + .5) * cell, 230 + 200 * (i // 4)
            x = cx - size / 2
            if i == 5:   # this theme's app
                im = s.icon("icon")
                if im is not None:   # rounded as today's launchers mask an icon, and as its zone's outline is
                    cv.paste(im, x, y, size, size, round_r=size * .26)
                else:
                    placeholder(cv, x, y, size, size)
                r = (s.t.get("icons") or {}).get("launcher") or {}
                state = ("filled" if os.path.isfile(r["photo"]) else "missing") if "photo" in r else "empty"
                cv.zone("launcher", "picture", (x, y, x + size, y + size), 2, key="launcher", group="launcher", state=state,
                        shape="round", r=size * .26)
                label(cx, y + size + 26, name)
            else:
                other(x, y)
        for i in range(3):   # the page dots: the first page
            cv.oval(W / 2 + (i - 1) * 22, 1196, 5, (255, 255, 255, 150 if i == 0 else 60))
        for i in range(4):   # the dock
            other(40 + (i + .5) * (W - 80) / 4 - 48, 1258, 96, named=False)
        cv.rect(W / 2 - 40, H - 14, W / 2 + 40, H - 11, (255, 255, 255, 200), r=2)
        return cv

    def bubbles(s):
        """Each file at a small, a wide and a tall size, with its stretch bands (accent lines) and its
        padding box (grey) outlined. The sheet behind the bubble's Fine-tune."""
        cv = Canvas(W, 1180, s.solid("theme_chatroom_background_color"), "bubbles")
        desc, ink, band = s.c("theme_description_color"), s.c("theme_title_color"), s.c("theme_section_title_color")[:3] + (210,)
        sizes = (("작게" if KO else "small", (34, 36), ["네" if KO else "OK"]),
                 ("넓게" if KO else "wide", (300, 72), wrap("가로로 긴 말풍선에 두 줄의 글이 들어갑니다" if KO else
                                                       "A wide bubble with a longer line of text", 24, 300)),
                 ("길게" if KO else "tall", (90, 190), wrap("세로로 긴 말풍선" if KO else "Tall bubble text", 24, 90)))
        y = 20
        for who in ("you", "me"):
            for first in (True, False):
                nm = "theme_chatroom_bubble_%s_%s_image" % (who, "01" if first else "02")
                cv.text(24, y + 8, nm.replace("theme_chatroom_", "").replace("_image", "") +
                        (" (첫 말풍선)" if KO else " (first of a group)") * first, 15, desc)
                x = 24
                for lab, (cw, ch), lines in sizes:
                    bw, bh, tx, ty = s.nine(cv, nm, x, y + 24, cw, ch)
                    xb, yb = s.last_bands
                    for j, l in enumerate(lines):
                        if 36 * (j + 1) <= ch + 1:
                            cv.text(tx, ty + 18 + 36 * j, l, 24, s.c("theme_chatroom_bubble_%s_color" % who))
                    cv.rect(tx, ty, tx + cw, ty + ch, None, outline=ink[:3] + (70,), w=1)   # the padding box
                    for a, b in xb:
                        for v in (a, b):
                            cv.line([(v, y + 24), (v, y + 24 + bh)], band, 1)
                    for a, b in yb:
                        for v in (a, b):
                            cv.line([(x, v), (x + bw, v)], band, 1)
                    cv.text(x, y + 24 + bh + 12, "%s %dx%d" % (lab, cw, ch), 13, desc)
                    x += bw + 28
                y += 24 + 190 + 36 + 38 + 8
        return cv


def render_one(p, view):
    """(the view's image, {view, w, h, roles, zones}) for one of VIEWS."""
    if view not in VIEWS:
        raise ValueError("unknown view '%s'; views: %s" % (view, ", ".join(VIEWS)))
    cv = getattr(p, view)()
    roles = {z["role"]: p.pal[z["role"]] for z in cv.zones if z["role"]}
    return cv.done(), {"view": view, "w": cv.w, "h": cv.h, "roles": roles, "zones": cv.zones}


def render(theme, build_dir, out_dir):
    """Writes <view>.png and <view>.zones.json for each of VIEWS into out_dir; returns {view: png path},
    plus "launcher": the cut launcher icon (<build_dir>/icons/icon.png) when there is one."""
    os.makedirs(out_dir, exist_ok=True)
    p = Preview(theme, build_dir)
    out = {}
    for v in VIEWS:
        im, meta = render_one(p, v)
        out[v] = os.path.join(out_dir, v + ".png")
        im.save(out[v])
        with open(os.path.join(out_dir, v + ".zones.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))
    icon = os.path.join(p.icon_dir, "icon.png")
    if os.path.isfile(icon):
        out["launcher"] = icon
    return out
