"""Preview renderer for the Arcane-anomaly KakaoTalk theme (docs/kakao-anomaly.md).
Reference: data/ref/arcane/Anomaly.png (the sphere over the Hexgate basement).
Reuses preview.py's canvas, fonts and screens; swaps palette (theme.json's colours), bubbles,
icons and ground.
Bubbles are the pane cut by the builder (data/build/anomaly/cut/*.png + cut.json),
stretched here the way Android stretches a 9-patch: fixed cells copied, stretch bands scaled.
Icons are the emblems cut by the builder (data/build/anomaly/icons/*.png); the grounds are the
files themes/anomaly/theme.json names. Build first (kakaotheme/__main__.py build themes/anomaly).
Run: python -I anomaly_preview.py  ->  ../data/preview/anomaly/*.png"""
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # -I drops it
sys.path.insert(0, os.path.join(HERE, ".."))
import preview as P
from kakaotheme import manifest
from kakaotheme.ground import ground

OUT = os.path.join(HERE, "..", "data", "preview", "anomaly")
BUILD = os.path.join(HERE, "..", "data", "build", "anomaly")
THEME = manifest.load(os.path.join(HERE, "..", "themes", "anomaly"))
S, W, H = P.S, P.W, P.H

# ---------------------------------------------------------------- palette: theme.json's, by key
PAL = THEME["palette"]
A = {"haze": PAL["haze"], "muted": PAL["muted"], "cell_rim": PAL["rim"]}   # the sheets' own labels and frames
KEYS = {k: PAL[v] for k, v in THEME["colors"].items()}
KEYS["thma11y_chat_tool_icon_bg"] = KEYS["theme_body_cell_pressed_color"]   # the selector's normal state
KEYS.update({"card": PAL["soft"], "q_dim": PAL["muted"], "sheet": "#E9ECE8"})

P.TAIL_H = 34      # chat_screen spaces rows by this
P.PADX, P.PADY = 52, 43  # layout box around the text; the cut carries its own padding


# ---------------------------------------------------------------- the cut pane as a 9-patch
CUT = os.path.join(BUILD, "cut")
_cut = {}


def cut(name):
    if not _cut:
        meta = json.load(open(os.path.join(CUT, "cut.json"), encoding="utf-8"))
        for n, m in meta.items():
            _cut[n] = (Image.open(os.path.join(CUT, n + ".png")).convert("RGBA"), m)
    return _cut[name]


def segments(total, bands):
    """[(start, end, stretch?)] over 0..total from the stretch bands."""
    out, pos = [], 0
    for a, b in bands:
        if a > pos:
            out.append((pos, a, False))
        out.append((a, b, True))
        pos = b
    if pos < total:
        out.append((pos, total, False))
    return out


def draw_nine(g, name, cx, cy, cw, ch):
    """Draw the cut 9-patch so that its padding box lands on the content box (cx, cy, cw, ch), 1x px.
    Like Android: fixed cells copied, each stretch band scaled by its share of the extra size."""
    src, m = cut(name)
    W, H = src.size
    p = m["pad"]
    x0, y0 = cx - p["l"], cy - p["t"]
    tw, th = cw + p["l"] + p["r"], ch + p["t"] + p["b"]
    xs, ys = segments(W, m["x"]), segments(H, m["y"])
    fx = sum(b - a for a, b, st in xs if not st)
    fy = sum(b - a for a, b, st in ys if not st)
    sx = sum(b - a for a, b, st in xs if st)
    sy = sum(b - a for a, b, st in ys if st)
    tw, th = max(tw, W), max(th, H)
    ex, ey = tw - fx, th - fy  # what the stretch bands must add up to

    def spans(segs, stretch_total, extra):
        out, pos = [], 0
        for a, b, st in segs:
            n = (b - a) if not st else extra * (b - a) / stretch_total
            out.append((a, b, pos, n))
            pos += n
        return out

    X, Y = spans(xs, sx, ex), spans(ys, sy, ey)
    for a, b, px, nw in X:
        for c, d, py, nh in Y:
            tx0, ty0 = round((x0 + px) * S), round((y0 + py) * S)
            tx1, ty1 = round((x0 + px + nw) * S), round((y0 + py + nh) * S)
            if tx1 <= tx0 or ty1 <= ty0:
                continue
            cell = src.crop((a, c, b, d)).resize((tx1 - tx0, ty1 - ty0), Image.BILINEAR)
            g.im.paste(cell, (tx0, ty0), cell)
    return x0, y0, tw, th


def bubble(g, kind, x, y, w, h, tail=True):
    """chat_screen hands over its text box plus P.PADX/PADY; the cut carries its own padding."""
    name = "theme_chatroom_bubble_%s_%s_image" % (kind, "01" if tail else "02")
    draw_nine(g, name, x + P.PADX, y + P.PADY, w - 2 * P.PADX, h - 2 * P.PADY)


# ---------------------------------------------------------------- ground: the generated image
# 9:16 files under themes/anomaly/src/ made by an image model from the frame (the spec, section 2),
# named in theme.json `grounds`, scaled to the screen's height and cropped to its width at the
# anchor (0 keeps the left edge, 1 the right).
BG_CHAT = THEME["grounds"]["theme_chatroom_background_image"]
BG_LIST = THEME["grounds"]["theme_background_image"]
BG_ANCHOR = THEME["grounds"]["anchor"]


def ground_file(f, w, h):
    return ground(f, w, h, BG_ANCHOR)


# ---------------------------------------------------------------- icons: the cut emblems (kakaotheme/icons.py)
ICONS = os.path.join(BUILD, "icons")
_ico = {}


def icon(name):
    if name not in _ico:
        _ico[name] = Image.open(os.path.join(ICONS, name + ".png")).convert("RGBA")
    return _ico[name]


def paste(g, im, x, y, k=1):
    """An icon PNG at 1x px (x, y), scaled by k, onto the canvas."""
    im = im.resize((round(im.width * k * S), round(im.height * k * S)), Image.LANCZOS)
    g.im.paste(im, (round(x * S), round(y * S)), im)


def tab_icon(g, name, foc, ox, oy, k=1):
    paste(g, icon("theme_maintab_ico_%s_%simage" % (name, "focused_" if foc else "")), ox, oy, k)


def avatar(g, x, y, sz=120):
    paste(g, icon("theme_profile_01_image"), x, y, sz / 240)


GROUND = None
PlainG = P.G


_tab_bar = P.tab_bar


def tab_bar(g, y, focus="friends"):
    """The phone paints the bar with theme_background_color, not the ground (spec section 6)."""
    g.rect(0, y, P.W, y + 144, KEYS["theme_background_color"])
    _tab_bar(g, y, focus)


P.tab_bar = tab_bar


class G2(P.G):
    def __init__(s, w, h, bg):
        super().__init__(w, h, bg)
        if GROUND is not None:
            s.im.paste(GROUND.resize((w * S, h * S), Image.BICUBIC))


def bubble_sheet():
    """Row 1: the cut 9-patch sources at 3x with stretch bands and padding box marked.
    Row 2: each stretched to a wide two-line bubble. Row 3: a tall one, where a seam between the
    fixed cells and the stretched bands would show."""
    k = 3
    cw, ch = 720, 560
    g = PlainG(4 * cw + 60, 3 * ch + 500, KEYS["sheet"])
    lab = lambda x, y, t, a="m": g.text(x, y, t, P.BAH, 28, A["muted"], a, track=.09)
    gc = A["cell_rim"]
    files = ("you_01", "you_02", "me_01", "me_02")
    lab(40, 50, "THE CUT PANE, 3X   BANDS AND PADDING MARKED", "l")
    for col, nm in enumerate(files):
        name = "theme_chatroom_bubble_%s_image" % nm
        src, m = cut(name)
        x0, y0 = 30 + col * cw, 90
        g.rect(x0, y0, x0 + cw - 20, y0 + ch - 60, A["haze"])
        bx, by = x0 + 40, y0 + 40
        big = src.resize((src.width * k * S, src.height * k * S), Image.NEAREST)
        g.im.paste(big, (bx * S, by * S), big)
        for a, b in m["x"]:
            g.rect(bx + a * k, by - 14, bx + b * k, by - 6, gc)
        for a, b in m["y"]:
            g.rect(bx - 14, by + a * k, bx - 6, by + b * k, gc)
        p = m["pad"]
        g.shape([(bx + p["l"] * k, by + p["t"] * k), (bx + (src.width - p["r"]) * k, by + p["t"] * k),
                 (bx + (src.width - p["r"]) * k, by + (src.height - p["b"]) * k), (bx + p["l"] * k, by + (src.height - p["b"]) * k)],
                line=gc, w=2)
        lab(x0 + (cw - 20) / 2, y0 + ch - 36, "BUBBLE_" + nm.upper() + "  %dx%d" % src.size)
    lab(40, 90 + ch, "THE SAME, STRETCHED TO A TWO-LINE BUBBLE AT 1X (SHOWN 2X)", "l")
    for col, nm in enumerate(files):
        name = "theme_chatroom_bubble_%s_image" % nm
        x0, y0 = 30 + col * cw, 130 + ch
        g.rect(x0, y0, x0 + cw - 20, y0 + ch - 60, A["haze"])
        tmp = PlainG(340, 230, A["haze"])
        draw_nine(tmp, name, 80, 70, 200, 104)
        tim = tmp.im.resize((340 * 2 * S, 230 * 2 * S), Image.LANCZOS)
        g.im.paste(tim, ((x0 + 10) * S, (y0 + 10) * S))
        lab(x0 + (cw - 20) / 2, y0 + ch - 36, "CONTENT 200x104")
    lab(40, 170 + 2 * ch, "STRETCHED TALL AT 1X: CONTENT 220x680", "l")
    for col, nm in enumerate(files):
        name = "theme_chatroom_bubble_%s_image" % nm
        x0, y0 = 30 + col * cw, 210 + 2 * ch
        g.rect(x0, y0, x0 + cw - 20, y0 + ch + 240, A["haze"])
        tmp = PlainG(340, 790, A["haze"])
        draw_nine(tmp, name, 60, 55, 220, 680)
        g.im.paste(tmp.im, ((x0 + 190) * S, (y0 + 5) * S))
    return g.done()


def icons_sheet():
    """Row 1: the tab bar at 1x on the haze, normal and each tab focused in turn (shown 2x).
    Row 2: every other icon at 2x on its own ground."""
    g = PlainG(2300, 2100, KEYS["sheet"])
    lab = lambda x, y, t, a="l": g.text(x, y, t, P.BAH, 28, A["muted"], a, track=.09)
    lab(40, 50, "TAB BAR 1X (SHOWN 2X): NORMAL, THEN EACH TAB FOCUSED", "l")
    for row, foc in enumerate(("", "friends", "chats", "local", "more")):
        y0 = 90 + row * 320
        tmp = G2(W, 144, A["haze"])
        P.tab_bar(tmp, 0, focus=foc)
        g.im.paste(tmp.im.resize((W * 2 * S, 144 * 2 * S), Image.LANCZOS), (40 * S, y0 * S))
    y0 = 90 + 5 * 320 + 20
    lab(40, y0, "PASSCODE SLOTS, PROFILE, ADD FRIEND (NORMAL / PRESSED), KEYPAD BACK, LAUNCHER   2X", "l")
    y0 += 40
    x = 40
    for i in range(4):
        for suf in ("", "_checked"):
            g.rect(x, y0, x + 132, y0 + 132, A["haze"])
            paste(g, icon("theme_passcode_%02d%s_image" % (i + 1, suf)), x, y0, 1)
            x += 142
    x += 20
    for name, w, h in (("theme_profile_01_image", 240, 240), ("theme_find_add_friend_button_image", 126, 102),
                       ("theme_find_add_friend_button_pressed_image", 126, 102),
                       ("thma11y_passlock_keypad_back_button_icon", 108, 108), ("icon", 144, 144)):
        g.rect(x, y0, x + w, y0 + h, A["haze"])
        paste(g, icon(name), x, y0, 1)
        x += w + 24
    return g.done()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k, v in KEYS.items():
        P.C[k] = v
    P.G = G2
    P.bubble = bubble
    P.tab_icon = tab_icon
    P.avatar = avatar
    gw, gh = W * S // 2, H * S // 2
    GROUND = ground_file(BG_CHAT, gw, gh)
    chat = P.chat_screen()
    chat.save(os.path.join(OUT, "chat.png"))
    GROUND.resize((1440, 2880), Image.BICUBIC).save(os.path.join(OUT, "ground.png"))
    bubble_sheet().save(os.path.join(OUT, "bubbles.png"))
    GROUND = ground_file(BG_LIST, gw, gh)
    P.friends_screen().save(os.path.join(OUT, "friends.png"))
    icons_sheet().save(os.path.join(OUT, "icons.png"))
    GROUND = ground_file(BG_CHAT, gw, gh)
    # side by side with the reference frame
    ref = Image.open(os.path.join(OUT, "..", "..", "ref", "arcane", "Anomaly.png")).convert("RGB")
    rh = H // 2
    ref = ref.resize((round(ref.width * rh / ref.height), rh), Image.LANCZOS)
    pad = 30
    sheet = Image.new("RGB", (ref.width + W // 2 + 3 * pad, rh + 2 * pad), P.rgba(KEYS["sheet"])[:3])
    sheet.paste(ref, (pad, pad))
    sheet.paste(chat.resize((W // 2, rh), Image.LANCZOS), (ref.width + 2 * pad, pad))
    sheet.save(os.path.join(OUT, "sheet.png"))
    print("wrote chat.png friends.png ground.png bubbles.png icons.png sheet.png")
