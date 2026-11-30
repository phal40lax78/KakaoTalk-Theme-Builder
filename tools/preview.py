"""Preview renderer for the KakaoTalk theme in docs/kakao-theme-needs.md.
Pillow only. Draws at 2x and downsamples. All coordinates are 1x (xxhdpi) pixels.
Colours are section 2 of the spec; bubble shape is card.rs msg_bubble x3 (section 3).
No glow, halo or bloom anywhere: reply.html draws none.
Run: python -I preview.py  ->  ../data/preview/*.png"""
import math, os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "preview")
FD = "C:/Windows/Fonts/"
BAH, SEG, SEGB, MAL = FD + "bahnschrift.ttf", FD + "segoeui.ttf", FD + "seguisb.ttf", FD + "malgun.ttf"
S = 2
W, H = 1080, 2340

# Spec section 2 (61 keys). A *_selector key shows its normal-state colour.
C = {
    # ground
    "theme_background_color": "#0A0C10", "theme_body_cell_color": "#0A0C10",
    "theme_body_secondary_cell_color": "#0B1A1C", "theme_body_cell_pressed_color": "#12262A",
    "theme_body_cell_border_color": "#2E4A4A", "theme_navigationbar_background_color": "#0A0C10",
    "theme_navigationrail_background_color": "#0A0C10",
    # text
    "theme_title_color": "#C4E6E2", "theme_title_pressed_color": "#C4E6E2", "theme_title_color_selector": "#C4E6E2",
    "theme_paragraph_color": "#8FB0AC", "theme_paragraph_pressed_color": "#C4E6E2", "theme_paragraph_color_selector": "#8FB0AC",
    "theme_description_color": "#8FB0AC", "theme_description_pressed_color": "#C4E6E2", "theme_description_color_selector": "#8FB0AC",
    "theme_section_title_color": "#FFF850",
    # header
    "theme_header_cell_color": "#0A0C10", "theme_header_color": "#5EF6FF",
    "thma11y_action_bar_title_font_color": "#FFF850", "thma11y_title_color_selector": "#C4E6E2",
    # tabs
    "theme_maintab_cell_color": "#0A0C10", "thma11y_main_tab_bar_line_color": "#2E4A4A",
    "theme_feature_browse_tab_color": "#8FB0AC", "theme_feature_browse_tab_focused_color": "#5EF6FF",
    "theme_feature_primary_color": "#5EF6FF", "theme_feature_primary_pressed_color": "#FFF850",
    "theme_feature_primary_color_selector": "#5EF6FF", "theme_feature_gift_color_selector": "#5EF6FF",
    "theme_feature_music_color_selector": "#5EF6FF",
    "theme_tab_bannerbadge_background_color": "#FF5D54", "theme_tab_lightbannerbadge_background_color": "#FFF850",
    # chat room
    "theme_chatroom_background_color": "#0A0C10", "theme_chatroom_bubble_you_color": "#C4E6E2",
    "theme_chatroom_bubble_me_color": "#7DF2BE", "theme_chatroom_unread_count_color": "#FFF850",
    # input bar
    "theme_chatroom_input_bar_background_color": "#0B0B0D", "theme_chatroom_input_bar_color": "#C4E6E2",
    "theme_chatroom_input_bar_menu_button_color": "#0B0B0D", "theme_chatroom_input_bar_menu_icon_color": "#5EF6FF",
    "theme_chatroom_input_bar_send_button_color": "#5EF6FF", "theme_chatroom_input_bar_send_icon_color": "#0A0C10",
    "thma11y_chat_tool_icon_bg": "#0C1618", "thma11y_chat_tool_text_color": "#5EF6FF",
    # notification bar
    "theme_notification_background_color": "#FFF850", "theme_notification_background_pressed_color": "#F0B537",
    "theme_notification_color": "#0A0C10",
    # share sheet
    "theme_direct_share_background_color": "#0C1618", "theme_direct_share_button_color": "#12262A",
    "theme_direct_share_color": "#C4E6E2",
    # buttons
    "theme_button_background_color": "#0C1618", "theme_button_pressed_background_color": "#12262A",
    "theme_button_selected_background_color": "#FFF850",
    # lock screen
    "theme_passcode_background_color": "#0A0C10", "theme_passcode_color": "#5EF6FF",
    "theme_passcode_keypad_background_color": "#0A0C10", "theme_passcode_keypad_color": "#C4E6E2",
    "theme_passcode_keypad_color_selector": "#C4E6E2", "theme_passcode_keypad_pressed_background_color": "#FFF850",
    "theme_passcode_keypad_pressed_color": "#0A0C10", "theme_passcode_pattern_line_color": "#FF5D54",
    # section 3 bubbles and section 4 image-only colours
    "bubble_you_fill": "#0A1618", "bubble_you_edge": "#6E9C98",
    "bubble_me_fill": "#143129", "bubble_me_edge": "#3FD99A",
    "q_dim": "#6E9C98", "card": "#0C1618", "sheet": "#05060A",
}
assert sum(1 for k in C if k.startswith(("theme_", "thma11y_"))) == 61


def rgba(h, a=255):
    h = h.lstrip("#")
    if len(h) == 8:                     # Android's #AARRGGBB
        a, h = int(h[0:2], 16), h[2:]
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


_fc = {}


def font(path, size):
    if (path, size) not in _fc:
        f = ImageFont.truetype(path if os.path.exists(path) else SEG, size)
        if path == BAH:
            try:
                f.set_variation_by_name("SemiCondensed")
            except Exception:
                pass
        _fc[(path, size)] = f
    return _fc[(path, size)]


def tpath(t, path):  # Korean sample text needs malgun
    return MAL if any(ord(c) > 0x2E80 for c in t) else path


def tw(t, path, size):
    return font(tpath(t, path), round(size * S)).getlength(t) / S


def wrap(t, path, size, maxw):
    out, cur = [], ""
    for wd in t.split():
        trial = (cur + " " + wd).strip()
        if cur and tw(trial, path, size) > maxw:
            out.append(cur)
            cur = wd
        else:
            cur = trial
    return out + [cur]


class G:
    def __init__(s, w, h, bg):
        s.w, s.h = w, h
        s.im = Image.new("RGB", (w * S, h * S), rgba(bg)[:3])
        s.d = ImageDraw.Draw(s.im, "RGBA")

    def _p(s, pts):
        return [(x * S, y * S) for x, y in pts]

    def poly(s, pts, fill, a=255):
        s.d.polygon(s._p(pts), fill=rgba(fill, a))

    def line(s, pts, c, w, a=255):
        # mitred joins, never round: stroke built from quads plus corner wedges into one mask
        P = s._p(pts)
        hw = max(1, round(w * S)) / 2
        closed = len(P) > 2 and P[0] == P[-1]
        if closed:
            P = P[:-1]
        n = len(P)
        polys = []
        for i in range(n if closed else n - 1):
            (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]
            dx, dy = x1 - x0, y1 - y0
            ln = (dx * dx + dy * dy) ** .5
            if not ln:
                continue
            nx, ny = -dy / ln * hw, dx / ln * hw
            polys.append([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])
        for i in (range(n) if closed else range(1, n - 1)):
            (ax, ay), (bx, by), (cx, cy) = P[i - 1], P[i], P[(i + 1) % n]
            d1 = (bx - ax, by - ay)
            d2 = (cx - bx, cy - by)
            l1, l2 = (d1[0] ** 2 + d1[1] ** 2) ** .5, (d2[0] ** 2 + d2[1] ** 2) ** .5
            if not l1 or not l2:
                continue
            n1 = (-d1[1] / l1 * hw, d1[0] / l1 * hw)
            n2 = (-d2[1] / l2 * hw, d2[0] / l2 * hw)
            for sg in (1, -1):
                p1 = (bx + sg * n1[0], by + sg * n1[1])
                p2 = (bx + sg * n2[0], by + sg * n2[1])
                mx, my = n1[0] + n2[0], n1[1] + n2[1]
                m2 = mx * mx + my * my
                if m2 < 1e-9:
                    polys.append([(bx, by), p1, p2])
                    continue
                k = 2 * hw * hw / m2  # miter tip = b + sg * m * k
                if k * m2 ** .5 > 3 * hw:  # very sharp: bevel instead
                    polys.append([(bx, by), p1, p2])
                else:
                    polys.append([(bx, by), p1, (bx + sg * mx * k, by + sg * my * k), p2])
        if not polys:
            return
        allp = [p for poly in polys for p in poly]
        x0 = max(0, int(min(p[0] for p in allp)) - 2)
        y0 = max(0, int(min(p[1] for p in allp)) - 2)
        x1 = min(s.im.width, int(max(p[0] for p in allp)) + 3)
        y1 = min(s.im.height, int(max(p[1] for p in allp)) + 3)
        if x1 <= x0 or y1 <= y0:
            return
        mask = Image.new("L", (x1 - x0, y1 - y0), 0)
        md = ImageDraw.Draw(mask)
        for poly in polys:
            md.polygon([(px - x0, py - y0) for px, py in poly], fill=a)
        s.im.paste(Image.new("RGB", mask.size, rgba(c)[:3]), (x0, y0), mask)

    def rect(s, x0, y0, x1, y1, fill):
        s.d.rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], fill=rgba(fill))

    def ellipse(s, cx, cy, r, fill):
        s.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=rgba(fill))

    def shape(s, pts, fill=None, line=None, w=3, closed=True):
        cp = pts + [pts[0]] if closed else pts
        if fill and closed:
            s.poly(pts, fill)
        if line:
            s.line(cp, line, w)

    def text(s, x, y, t, path, size, c, anchor="l", v="m", track=0):
        f = font(tpath(t, path), round(size * S))
        if not track:
            s.d.text((x * S, y * S), t, anchor=anchor + v, font=f, fill=rgba(c))
            return
        adv = [f.getlength(ch) + track * size * S for ch in t]
        tot = sum(adv) - track * size * S
        cx = x * S - (tot if anchor == "r" else tot / 2 if anchor == "m" else 0)
        for ch, a in zip(t, adv):
            s.d.text((cx, y * S), ch, anchor="l" + v, font=f, fill=rgba(c))
            cx += a

    def done(s):
        return s.im.resize((s.w, s.h), Image.LANCZOS)


def cut_tr_bl(x0, y0, x1, y1, c):
    """the reply.html .row / .primary shape: top-right and bottom-left corners cut."""
    return [(x0, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1), (x0 + c, y1), (x0, y1 - c)]


def cut_bl(x0, y0, x1, y1, c):
    """the .qb badge: bottom-left corner cut only."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0 + c, y1), (x0, y1 - c)]


def cut_plate(g, x0, y0, x1, y1, c, fill=None, edge=None, w=3):
    i = w / 2 if edge else 0  # edge stroke sits inside the box
    g.shape(cut_tr_bl(x0 + i, y0 + i, x1 - i, y1 - i, max(1, c - 0.414 * i)), fill, edge, w)


# ---------------------------------------------------------------- tab icons
def handset(cx, cy, ang, sc=1.0):
    base = [(-21, -6), (26, -6), (26, 5), (21, 10), (16, 10), (16, 2), (-16, 2), (-16, 10), (-26, 10), (-26, -1)]
    a = math.radians(ang)
    return [(cx + (x * math.cos(a) - y * math.sin(a)) * sc, cy + (x * math.sin(a) + y * math.cos(a)) * sc) for x, y in base]


def arc(cx, cy, r, a0, a1, n=10):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def env_pts(x, y, w, h, cut):
    return [(x, y), (x + w, y), (x + w, y + h - cut), (x + w - cut, y + h), (x, y + h)]


def tab_icon(g, name, foc, ox, oy, k=1):
    """84x84 icon box at (ox,oy), scaled by k. Normal = 3 px outline in --muted, focused = solid cyan (call: --bad)."""
    col = C["theme_feature_browse_tab_color"]
    if foc:
        col = C["theme_tab_bannerbadge_background_color"] if name == "call" else C["theme_feature_browse_tab_focused_color"]
    DK = C["theme_background_color"]
    P = lambda pts: [(ox + x * k, oy + y * k) for x, y in pts]

    def sh(pts, fill=None, line=None, w=3, closed=True):
        g.shape(P(pts), fill, line, w * k, closed)

    def body(pts):  # outline when idle, solid when focused
        sh(pts, fill=col if foc else None, line=None if foc else col)

    if name == "friends":
        body(handset(42, 40, -30))
    elif name == "chats":
        body(env_pts(15, 19, 54, 38, 8))
        sh([(15, 19), (42, 40), (69, 19)], line=DK if foc else col, w=3, closed=False)
    elif name == "now":
        sh(box(31, 47, 41, 57), fill=col)
        for r in (16, 28):
            sh(arc(36, 52, r, -90, 0), line=col, w=3, closed=False)
    elif name == "shopping":
        body([(32, 30), (60, 30), (67, 52), (59, 60), (16, 60), (22, 38)])
        sh([(36, 30), (36, 18), (48, 18), (48, 30)], line=col, w=3, closed=False)
        if foc:
            sh([(36, 36), (36, 44), (48, 44), (48, 36)], line=DK, w=3, closed=False)
    elif name == "local":
        body([(42, 19), (57, 34), (42, 49), (27, 34)])
        sh([(42, 49), (42, 69)], line=col, w=3, closed=False)
        if foc:
            sh(box(38, 30, 46, 38), fill=DK)
    elif name == "call":
        body(handset(42, 52, 0, 1.25))
        for x in (32, 42, 52):
            sh([(x, 26), (x, 36)], line=col, w=3, closed=False)
    elif name == "more":
        for ln, y in ((28, 30), (44, 44), (36, 58)):
            sh(box(20, y, 20 + ln, y + 4), fill=col)
    elif name == "piccoma":
        body([(22, 24), (40, 24), (40, 58), (16, 58), (16, 30)])
        body([(44, 24), (68, 24), (68, 52), (62, 58), (44, 58)])
        if foc:
            sh([(42, 24), (42, 58)], line=DK, w=2, closed=False)


TABS = ["friends", "chats", "now", "shopping", "local", "call", "more", "piccoma"]

# ---------------------------------------------------------------- bubbles
# card.rs msg_bubble x3 (xxhdpi): nick 6 at both top corners, bevel 18 at the far foot corner,
# tail = side runs 12 below the foot then slants 15 in to the foot. Edge 3 px, text padding 30/21.
NICK, BEVEL, TAIL_H, TAIL_W, EDGE, PADX, PADY = 6, 18, 12, 15, 3, 30, 21


def bubble_pts(x, y, w, h, sent, tail):
    """Mirror of msg_bubble, with the stroke centred half an edge inside the (x,y,w,h) body box.
    The tail hangs TAIL_H below the body; a _02 bubble has a flat foot and keeps the bevel."""
    i = EDGE / 2
    l, t, r, b = x + i, y + i, x + w - i, y + h - i
    n, v, tl, th = NICK, BEVEL, TAIL_W, TAIL_H
    if sent:
        near = [(r, b + th), (r - tl, b)] if tail else [(r, b)]
        far = [(l + v, b), (l, b - v)]
    else:
        near = [(l + tl, b), (l, b + th)] if tail else [(l, b)]
        far = [(r, b - v), (r - v, b)]
    pts = [(l, t + n), (l + n, t), (r - n, t), (r, t + n)]
    return pts + (near + far if sent else far + near)


def bubble(g, kind, x, y, w, h, tail=True):
    me = kind == "me"
    fill, edge = (C["bubble_me_fill"], C["bubble_me_edge"]) if me else (C["bubble_you_fill"], C["bubble_you_edge"])
    g.shape(bubble_pts(x, y, w, h, me, tail), fill, edge, EDGE)


# ---------------------------------------------------------------- shared pieces
def avatar(g, x, y, sz=120):
    u = sz / 240
    g.rect(x, y, x + sz, y + sz, C["card"])
    g.ellipse(x + 120 * u, y + 100 * u, 28 * u, C["q_dim"])
    g.poly([(x + a * u, y + b * u) for a, b in [(76, 184), (86, 152), (106, 138), (134, 138), (154, 152), (164, 184)]], C["q_dim"])


def statusbar(g, bg, c):
    g.rect(0, 0, W, 66, bg)
    g.text(40, 33, "9:41", SEGB, 30, c)
    g.shape(box(950, 24, 1004, 44), line=c, w=2)
    g.rect(954, 28, 986, 40, c)


def navbar(g, y, bg):
    g.rect(0, y, W, H, bg)


def tab_bar(g, y, focus="friends"):
    g.rect(0, y, W, y + 144, C["theme_maintab_cell_color"])
    g.rect(0, y, W, y + 3, C["thma11y_main_tab_bar_line_color"])  # theme_maintab_cell_image: 3 px --line rule
    for i, n in enumerate(TABS):
        tab_icon(g, n, n == focus, (i + .5) * W / 8 - 42, y + 30)
    bx = 1.5 * W / 8 + 14  # count badge on Chats
    g.rect(bx, y + 18, bx + 38, y + 48, C["theme_tab_bannerbadge_background_color"])
    g.text(bx + 19, y + 33, "3", SEGB, 22, C["theme_background_color"], "m")


def header(g, title, back=False):
    g.rect(0, 66, W, 190, C["theme_header_cell_color"])
    hc = C["theme_header_color"]
    x = 40
    if back:
        g.shape([(66, 104), (46, 128), (66, 152)], line=hc, w=4, closed=False)
        x = 100
    g.text(x, 126, title.upper(), BAH, 46, hc, track=.06)  # cyan caps like the chat header
    return hc


def search_icon(g, cx, cy, c):
    oc = [(cx + 15 * math.cos(math.radians(a)), cy - 4 + 15 * math.sin(math.radians(a))) for a in range(0, 360, 45)]
    g.shape(oc, line=c, w=4)
    g.shape([(cx + 11, cy + 7), (cx + 24, cy + 20)], line=c, w=5, closed=False)


def plus(g, cx, cy, r, c, w=4):
    g.shape([(cx - r, cy), (cx + r, cy)], line=c, w=w, closed=False)
    g.shape([(cx, cy - r), (cx, cy + r)], line=c, w=w, closed=False)


def section_head(g, x, y, label, c, rule_to=W - 36):
    """reply.html .shead: yellow caps, a small rotated-square diamond before, a rule fading out after."""
    d = 9  # half-diagonal of the 6 css px square, rotated 45 degrees
    cx = x + d
    g.shape([(cx, y - d), (cx + d, y), (cx, y + d), (cx - d, y)], line=c, w=3)
    tx = x + 2 * d + 24
    g.text(tx, y, label, BAH, 34, c, track=.14)
    rx = tx + tw(label, BAH, 34) + label.__len__() * .14 * 34 + 24
    n = max(1, int((rule_to - rx) // 8))
    for i in range(n):  # linear fade from currentColor to transparent, at .45 opacity
        g.line([(rx + i * 8, y), (rx + i * 8 + 9, y)], c, 3, int(255 * .45 * (1 - i / n)))


# ---------------------------------------------------------------- screens
def friends_screen():
    g = G(W, H, C["theme_background_color"])
    statusbar(g, C["theme_header_cell_color"], C["theme_header_color"])
    hc = header(g, "Friends")
    search_icon(g, 880, 128, hc)
    # theme_find_add_friend_button_image: --card plate, top-right and bottom-left cut, + in cyan
    cut_plate(g, 940, 98, 1040, 158, 21, fill=C["card"])
    plus(g, 990, 128, 12, C["theme_header_color"], 4)

    def row(y, name, status, pressed=False, h=156):  # KakaoTalk rows stay rectangular
        g.rect(0, y, W, y + h, C["theme_body_cell_pressed_color"] if pressed else C["theme_body_cell_color"])
        avatar(g, 36, y + 18)
        g.text(186, y + 56, name, SEGB, 38, C["theme_title_pressed_color"] if pressed else C["theme_title_color"])
        g.text(186, y + 106, status, SEG, 30, C["theme_description_pressed_color"] if pressed else C["theme_description_color"])
        if not pressed:
            g.rect(186, y + h - 2, W, y + h, C["theme_body_cell_border_color"])

    sc = C["theme_section_title_color"]
    row(190, "Minseo Kim", "Building the night theme")
    section_head(g, 36, 380, "FAVORITES", sc)
    y = 414
    for n, st in (("Aera", "Out of office until Monday"), ("Dana Reyes", "Coffee later?")):
        row(y, n, st)
        y += 156
    section_head(g, 36, y + 30, "FRIENDS 12", sc)
    y += 64
    fr = [("Alex", "Busy"), ("Aguilar", "On the road"), ("Ana Friedman", "Back in five"), ("Bugbear", "Pressed row, hold to see it"),
          ("하나", "오늘도 화이팅"), ("Chris Park", "Offline"), ("Evelyn", "Reading"), ("Frank", "No status")]
    for i, (n, st) in enumerate(fr):
        row(y, n, st, pressed=(i == 3))
        y += 156
    tab_bar(g, 2136)
    navbar(g, 2280, C["theme_navigationbar_background_color"])
    return g.done()


MSGS = [("you", "Hey, are you free tonight? I found a place you will like."), ("you", "Got something to show you."),
        ("me", "Sure. Where?"), ("me", "Give me ten minutes."), ("you", "Rooftop, the usual spot. Bring a jacket, it gets windy up there."),
        ("me", "내가 먼저 도착할게"), ("you", "좋아, 곧 봐요"), ("you", "Bring the keys.")]
LH = 52  # text line height


def chat_screen():
    g = G(W, H, C["theme_chatroom_background_color"])
    statusbar(g, C["theme_header_cell_color"], C["theme_header_color"])
    hc = C["theme_header_color"]
    g.rect(0, 66, W, 190, C["theme_header_cell_color"])
    g.shape([(66, 104), (46, 128), (66, 152)], line=hc, w=4, closed=False)
    # .chat .talk::before: "MESSAGES > name" in cyan caps, 2 px underline (6 px at xxhdpi)
    head = "MESSAGES \u203A EMILY"
    g.text(100, 126, head, BAH, 46, hc, track=.06)
    hw = tw(head, BAH, 46) + len(head) * .06 * 46
    g.rect(100, 156, 100 + hw, 162, hc)
    search_icon(g, 900, 128, hc)
    for i in range(3):
        g.shape([(968, 114 + i * 14), (1012 - (8 if i == 1 else 0), 114 + i * 14)], line=hc, w=4, closed=False)
    g.rect(330, 292, 750, 348, C["card"])
    g.text(540, 320, "Saturday, November 28, 2026", SEG, 28, C["theme_description_color"], "m")
    y = 390
    for i, (who, t) in enumerate(MSGS):
        first = i == 0 or MSGS[i - 1][0] != who
        last = i == len(MSGS) - 1 or MSGS[i + 1][0] != who
        lines = wrap(t, SEG, 40, 520)
        bw, bh = max(tw(l, SEG, 40) for l in lines) + 2 * PADX, LH * len(lines) + 2 * PADY
        if who == "you":
            bx, by = 146, y
            if first:
                avatar(g, 30, y, 96)
                g.text(146, y + 14, "Emily", SEG, 28, C["theme_description_color"])
                by = y + 40
            bubble(g, "you", bx, by, bw, bh, tail=first)
            tc = C["theme_chatroom_bubble_you_color"]
            if last:
                g.text(bx + bw + 14, by + bh - 14, "9:41 PM", SEG, 28, C["theme_description_color"])
        else:
            bx, by = 1050 - bw, y
            bubble(g, "me", bx, by, bw, bh, tail=first)
            tc = C["theme_chatroom_bubble_me_color"]
            g.text(bx - 14, by + bh - (50 if last else 16), "1", SEGB, 26, C["theme_chatroom_unread_count_color"], "r")
            if last:
                g.text(bx - 14, by + bh - 16, "9:42 PM", SEG, 28, C["theme_description_color"], "r")
        for j, l in enumerate(lines):
            g.text(bx + PADX, by + PADY + LH / 2 + LH * j, l, SEG, 40, tc)
        y = by + bh + (TAIL_H if first else 0) + (14 if not last else 36)
    # new-message bar
    g.rect(30, 2012, 1050, 2100, C["theme_notification_background_color"])
    g.text(66, 2056, "Emily", SEGB, 32, C["theme_notification_color"])
    g.text(176, 2056, "Bring the keys.", SEG, 32, C["theme_notification_color"])
    g.shape([(980, 2044), (994, 2060), (1008, 2044)], line=C["theme_notification_color"], w=4, closed=False)
    # input bar
    iy = 2130
    g.rect(0, iy, W, 2280, C["theme_chatroom_input_bar_background_color"])
    g.rect(24, iy + 33, 108, iy + 117, C["theme_chatroom_input_bar_menu_button_color"])
    plus(g, 66, iy + 75, 17, C["theme_chatroom_input_bar_menu_icon_color"])
    g.shape(box(126, iy + 33, 790, iy + 117), fill=C["thma11y_chat_tool_icon_bg"], line=C["theme_body_cell_border_color"], w=3)
    txt = "On my way, five minutes"
    g.text(160, iy + 75, txt, SEG, 38, C["theme_chatroom_input_bar_color"])
    cx = 160 + tw(txt, SEG, 38) + 6
    g.rect(cx, iy + 52, cx + 4, iy + 98, C["theme_chatroom_input_bar_color"])
    # reply.html .chat .primary: cyan disc with a dark "A", the name in red caps beside it.
    # KakaoTalk itself draws its own send glyph in theme_chatroom_input_bar_send_button_color;
    # the "A" and the red SEND word are only the reply.html look, not theme resources.
    g.ellipse(838, iy + 75, 30, C["theme_chatroom_input_bar_send_button_color"])
    g.text(838, iy + 75, "A", BAH, 36, C["theme_chatroom_input_bar_send_icon_color"], "m")
    g.text(882, iy + 75, "SEND", BAH, 44, C["theme_tab_bannerbadge_background_color"], track=.08)
    navbar(g, 2280, C["theme_navigationbar_background_color"])
    return g.done()


def lock_screen():
    g = G(W, H, C["theme_passcode_background_color"])
    ex, ey = 540 - 200, 430
    cy_ = C["theme_passcode_color"]
    g.shape([(ex + a, ey + b) for a, b in env_pts(0, 0, 64, 46, 10)], fill=cy_)
    g.shape([(ex, ey), (ex + 32, ey + 26), (ex + 64, ey)], line=C["theme_passcode_background_color"], w=3, closed=False)
    g.text(ex + 100, ey + 24, "LOCKED", BAH, 90, cy_, track=.10)
    g.text(540, 640, "Enter passcode", SEG, 40, C["theme_passcode_color"], "m")
    g.line([(276 + 66, 780 + 66), (276 + 132 + 66, 780 + 66)], C["theme_passcode_pattern_line_color"], 6)  # pattern line, red
    for i in range(4):  # theme_passcode_0N(_checked)_image: 132 box, 56 square, 3 px outline, bottom-left cut 21
        bx, by, on = 276 + i * 132, 780, i < 2
        x0, y0, x1, y1 = bx + 38, by + 38, bx + 94, by + 94
        if on:
            g.poly(cut_bl(x0, y0, x1, y1, 21), C["theme_passcode_keypad_pressed_background_color"])
        g.line(cut_bl(x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5, 21 - 0.62) + [(x0 + 1.5, y0 + 1.5)], C["q_dim"], 3)
    ky = 1260
    g.rect(0, ky, W, H, C["theme_passcode_keypad_background_color"])
    rh = (2280 - ky) / 4
    keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "<"]
    for i, kk in enumerate(keys):
        cx, cy = (i % 3 + .5) * 360, ky + (i // 3 + .5) * rh
        if kk == "5":  # pressed key flashes yellow
            g.rect(cx - 150, cy - 95, cx + 150, cy + 95, C["theme_passcode_keypad_pressed_background_color"])
        if kk == "<":  # theme_passlock_keypad_back_button_icon: outline in --bad
            tag = [(cx - 30, cy), (cx - 14, cy - 20), (cx + 30, cy - 20), (cx + 30, cy + 20), (cx - 14, cy + 20)]
            bad = C["theme_tab_bannerbadge_background_color"]
            g.shape(tag, line=bad, w=3)
            for s_ in (1, -1):
                g.shape([(cx - 3, cy - 7 * s_), (cx + 17, cy + 7 * s_)], line=bad, w=3, closed=False)
        elif kk:
            g.text(cx, cy, kk, SEG, 84, C["theme_passcode_keypad_pressed_color"] if kk == "5" else C["theme_passcode_keypad_color"], "m")
    navbar(g, 2280, C["theme_passcode_keypad_background_color"])
    return g.done()


def launcher(g, x, y, k=1):
    """icon: --bg, --accent border, .primary cut (top-right, bottom-left 30 px), envelope in cyan."""
    acc, cy_ = C["theme_notification_background_color"], C["theme_header_color"]
    g.shape(cut_tr_bl(x + 1.5 * k, y + 1.5 * k, x + 144 * k - 1.5 * k, y + 144 * k - 1.5 * k, 30 * k - 0.6 * k),
            fill=C["theme_background_color"], line=acc, w=3 * k)
    ex, ey = x + 40 * k, y + 40 * k
    g.shape([(ex + a * k, ey + b * k) for a, b in env_pts(0, 0, 64, 46, 10)], fill=cy_)
    g.shape([(ex, ey), (ex + 32 * k, ey + 26 * k), (ex + 64 * k, ey)], line=C["theme_background_color"], w=3 * k, closed=False)


def tabs_sheet():
    cw = 360
    g = G(8 * cw + 120, 1800, C["sheet"])
    lab = lambda x, y, t, a="l": g.text(x, y, t, BAH, 30, C["theme_description_color"], a, track=.09)
    lab(60, 60, "TAB ICONS 4X  NORMAL / FOCUSED")
    for row, foc in enumerate((False, True)):
        y0 = 120 + row * 440
        for i, n in enumerate(TABS):
            x0 = 60 + i * cw
            g.rect(x0, y0, x0 + 336, y0 + 336, C["theme_maintab_cell_color"])
            tab_icon(g, n, foc, x0, y0, 4)
            lab(x0 + 168, y0 + 366, n.upper() + (" ON" if foc else ""), "m")
    lab(60, 1030, "BUBBLES 2X, PASSCODE SLOTS, ADD-FRIEND, LAUNCHER")
    for i, (nm, kind, tail) in enumerate((("me_01", "me", True), ("me_02", "me", False),
                                           ("you_01", "you", True), ("you_02", "you", False))):
        x0, y0 = 60 + i * 330, 1080
        g.rect(x0, y0, x0 + 244, y0 + 224, C["theme_chatroom_background_color"])
        # bubble drawn at 2x via a scaled point list
        pts = [(x0 + 8 + px * 2, y0 + 8 + py * 2) for px, py in bubble_pts(0, 0, 114, 90, kind == "me", tail)]
        fill, edge = (C["bubble_me_fill"], C["bubble_me_edge"]) if kind == "me" else (C["bubble_you_fill"], C["bubble_you_edge"])
        g.shape(pts, fill, edge, EDGE * 2)
        lab(x0 + 122, y0 + 254, "BUBBLE_" + nm.upper(), "m")
    for j, on in enumerate((False, True)):
        sx = 1500 + j * 200
        x0, y0, x1, y1 = sx + 38 * 2, 1080 + 38 * 2, sx + 94 * 2, 1080 + 94 * 2
        if on:
            g.poly(cut_bl(x0, y0, x1, y1, 42), C["theme_passcode_keypad_pressed_background_color"])
        g.line(cut_bl(x0 + 3, y0 + 3, x1 - 3, y1 - 3, 42 - 1.2) + [(x0 + 3, y0 + 3)], C["q_dim"], 6)
        lab((x0 + x1) / 2, 1080 + 254, "PASSCODE ON" if on else "PASSCODE", "m")
    cut_plate(g, 1500, 1380, 1500 + 126 * 2, 1380 + 102 * 2, 42, fill=C["card"])
    plus(g, 1500 + 126, 1380 + 102, 24, C["theme_header_color"], 8)
    lab(1500 + 126, 1380 + 230, "ADD FRIEND", "m")
    launcher(g, 1900, 1380, 2)
    lab(1900 + 144, 1380 + 310, "LAUNCHER ICON", "m")
    cut_plate(g, 2300, 1380, 2300 + 126 * 2, 1380 + 102 * 2, 42, fill=C["theme_notification_background_color"])
    plus(g, 2300 + 126, 1380 + 102, 24, C["theme_header_cell_color"], 8)  # accent-fg
    lab(2300 + 126, 1380 + 230, "ADD FRIEND PRESSED", "m")
    mc = C["theme_description_color"]  # --muted chevrons, 18x36 and 36x18 at 4x
    g.rect(2680, 1380, 2680 + 72, 1380 + 144, C["theme_background_color"])
    g.shape([(2680 + 12, 1380 + 20), (2680 + 60, 1380 + 72), (2680 + 12, 1380 + 124)], line=mc, w=8, closed=False)
    lab(2680 + 36, 1380 + 174, "ARROW RIGHT", "m")
    g.rect(2820, 1380 + 36, 2820 + 144, 1380 + 108, C["theme_background_color"])
    g.shape([(2820 + 20, 1380 + 36 + 60), (2820 + 72, 1380 + 36 + 12), (2820 + 124, 1380 + 36 + 60)], line=mc, w=8, closed=False)
    lab(2820 + 72, 1380 + 174, "ARROW UP", "m")
    return g.done()


def sheet(imgs):
    pad = 30
    im = Image.new("RGB", (len(imgs) * (W // 2 + pad) + pad, H // 2 + 2 * pad), rgba(C["sheet"])[:3])
    for i, s_ in enumerate(imgs):
        im.paste(s_.resize((W // 2, H // 2), Image.LANCZOS), (pad + i * (W // 2 + pad), pad))
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    f, c, l = friends_screen(), chat_screen(), lock_screen()
    for n, im in (("friends", f), ("chat", c), ("lock", l), ("tabs", tabs_sheet()), ("sheet", sheet([f, c, l]))):
        im.save(os.path.join(OUT, n + ".png"))
        print("wrote", n + ".png", im.size)
