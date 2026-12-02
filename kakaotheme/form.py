"""The novice's form: a theme as a short list of choices (form.json) that compiles to theme.json.
The wizard (gui/ThemeBuilder) is a view on this: it calls the verbs below and shows the state they
print, so the theme rules live here only. Every picture is optional; one left out (null) is not
shipped and KakaoTalk keeps its own.

A theme folder holds form.json (what the user chose, the one hand-editable file), src/ (copies of
the pictures), theme.json (generated from form.json by compile(); never edited by hand) and, after
the first build, key.jks + key.jks.pass. The 13 colour roles and the bubble are described by
PRESETS and ROLE_OF below; manifest.load reads the generated theme.json like any other.

Verbs (CLI: python -I -X utf8 -u kakaotheme/__main__.py form <verb> ...); each prints ONE line of JSON,
the state, as its last stdout line and exits 0; bad arguments, an unknown key, an unreadable picture
or an existing id exit 1 with a plain message on stderr:
  new <parent dir> <id> [<title>]   <parent>/<id>/form.json from the kakao preset (KakaoTalk's own light theme)
  state <dir>                       the state, nothing written
  set <dir> <key> <json value>      one choice; a colour that is not #RRGGBB is kept and reported
  put <dir> <image key> <image>     copies the picture into src/ and points the key at it
  preset <dir> <light|dark|from_home>   the colours (and the bubble's) of a preset
  create <parent dir> [<title>]     like new, with the id made from the title (slug)
  preview <dir>                     compile, cut and draw the views (home, chat, lock, apps, bubbles; a PNG and a
                                    zones.json each) and the launcher PNG into data/preview/<id>/
State: dir, id, form, files {key: {path, exists}}, errors, warnings, ok, apk, apk_exists, preview.
Every error and warning has key, code and an English text the GUI replaces by its own wording.

form.json v1 may also carry `package` (a Java package name) and `signing` ({keystore, alias}); compile
passes them straight into theme.json instead of talk.theme.<id> and key.jks. Only import_theme writes
them: a hand-made theme turned into a form must stay the same app, signed with the same key.

The id is the form's own and is the app: it names the package talk.theme.<id>, the key's alias and the
build and preview folders. The folder's name is free, so a renamed or copied folder is still the same
app and its key.jks still signs it (a new theme has no real id until its first save; Save As makes a
new one). The working copy (serve.py) is a theme folder directly under data/work/."""
import colorsys, contextlib, datetime, io, json, os, re, shutil, unicodedata
from . import apk, contract, slots

ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,29}\Z")   # \Z: $ would let a trailing newline through
PKG_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")
WORK = os.path.join(apk.DATA, "work")
# Windows refuses these as folder names, so an id made from a title must not be one
RESERVED = frozenset(["con", "prn", "aux", "nul"] + ["com%d" % i for i in range(1, 10)] + ["lpt%d" % i for i in range(1, 10)])
# The id is a segment of the Java package talk.theme.<id>, so a Java keyword would fail javac at build time.
JAVA_WORDS = frozenset("abstract assert boolean break byte case catch char class const continue default do double else enum "
                       "extends final finally float for goto if implements import instanceof int interface long native new "
                       "package private protected public return short static strictfp super switch synchronized this throw "
                       "throws transient try void volatile while true false null".split())
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
HANGUL_RE = re.compile("[가-힣]")
EXTS = slots.EXTS

ROLES = ("bg", "chat_bg", "card", "pressed", "line", "text", "subtext", "accent", "accent2", "on_accent",
         "me_text", "you_text", "input_bar")
BUBBLE_COLORS = ("me_fill", "me_border", "you_fill", "you_border")
PRESETS = {
    "light": dict(bg="#F7F8FA", chat_bg="#EEF1F5", card="#FFFFFF", pressed="#E6E9EF", line="#D5DAE1",
                  text="#1F2329", subtext="#6B7380", accent="#3D7BF7", accent2="#F5B400", on_accent="#FFFFFF",
                  me_text="#1F2329", you_text="#1F2329", input_bar="#FFFFFF",
                  me_fill="#D9E6FF", me_border="#B5CCF7", you_fill="#FFFFFF", you_border="#DDE1E7"),
    "dark": dict(bg="#15171C", chat_bg="#1B1E24", card="#22262E", pressed="#2C313B", line="#333945",
                 text="#E9ECF1", subtext="#9AA3B2", accent="#6EA0FF", accent2="#FFC94D", on_accent="#0E1116",
                 me_text="#E9ECF1", you_text="#E9ECF1", input_bar="#1F232A",
                 me_fill="#2F4A7A", me_border="#4A6BA6", you_fill="#262A33", you_border="#3A404C"),
    # KakaoTalk's own light theme (26.10.2): the 13 roles and the bubble's colours closest to KAKAO_KEYS, so a
    # new theme starts out looking like the stock app. The bubble has no visible border (border = fill).
    "kakao": dict(bg="#FFFFFF", chat_bg="#ABC1D1", card="#F5F5F5", pressed="#F5F5F5", line="#949494",
                  text="#191919", subtext="#767676", accent="#FEE500", accent2="#424242", on_accent="#191919",
                  me_text="#191919", you_text="#191919", input_bar="#FFFFFF",
                  me_fill="#FEE500", me_border="#FEE500", you_fill="#FFFFFF", you_border="#FFFFFF"),
}
# What KakaoTalk 26.10.2 shows for each contract key with no theme applied. Mostly the light values of its
# theme_* colours (base.apk), but three of those are not what the stock app draws: the section titles are
# #191919 (not #595959), the More tab's ground #F5F5F5 (not #FFFFFF) and the unselected pills #F2F2F2 (not
# #F5F5F5). theme_body_cell_border_color draws no dividers: it tints only the chats list's muted-chat bell,
# #949494 in the stock app (its #1F000000 shows #8C8C8C). Those were measured on the phone: a probe theme with one colour per key shows which pixels a key
# paints, and the stock app's pixels there (screenshots are Display P3, converted to sRGB) give its value.
# An untouched form compiles to exactly these (see compile_form); a role the user changed recolours its keys.
KAKAO_KEYS = {
    "theme_background_color": "#FFFFFF", "theme_body_cell_color": "#FFFFFF",
    "theme_body_secondary_cell_color": "#F5F5F5", "theme_body_cell_pressed_color": "#0A000000",
    "theme_body_cell_border_color": "#949494", "theme_navigationbar_background_color": "#FFFFFF",
    "theme_navigationrail_background_color": "#FFFFFF", "theme_title_color": "#191919",
    "theme_title_pressed_color": "#191919", "theme_paragraph_color": "#767676",
    "theme_paragraph_pressed_color": "#767676", "theme_description_color": "#767676",
    "theme_description_pressed_color": "#767676", "theme_section_title_color": "#191919",
    "theme_header_cell_color": "#FFFFFF", "theme_header_color": "#191919",
    "thma11y_action_bar_title_font_color": "#191919", "theme_maintab_cell_color": "#FFFFFF",
    "thma11y_main_tab_bar_line_color": "#1F000000", "theme_feature_browse_tab_color": "#B8B8B8",
    "theme_feature_browse_tab_focused_color": "#191919", "theme_feature_primary_color": "#424242",
    "theme_feature_primary_pressed_color": "#2E2E2E", "theme_tab_bannerbadge_background_color": "#434A53",
    "theme_tab_lightbannerbadge_background_color": "#424242", "theme_chatroom_background_color": "#ABC1D1",
    "theme_chatroom_bubble_you_color": "#191919", "theme_chatroom_bubble_me_color": "#191919",
    "theme_chatroom_unread_count_color": "#FEE500", "theme_chatroom_input_bar_background_color": "#FFFFFF",
    "theme_chatroom_input_bar_color": "#191919", "theme_chatroom_input_bar_menu_button_color": "#0F000000",
    "theme_chatroom_input_bar_menu_icon_color": "#191919", "theme_chatroom_input_bar_send_button_color": "#FEE500",
    "theme_chatroom_input_bar_send_icon_color": "#191919", "theme_notification_background_color": "#FFFFFF",
    "theme_notification_background_pressed_color": "#0A000000", "theme_notification_color": "#191919",
    "theme_direct_share_background_color": "#424242", "theme_direct_share_button_color": "#FEE500",
    "theme_direct_share_color": "#FFFFFF", "theme_button_background_color": "#F2F2F2",
    "theme_button_pressed_background_color": "#F5F5F5", "theme_button_selected_background_color": "#191919",
    "theme_passcode_background_color": "#FFFFFF", "theme_passcode_color": "#191919",
    "theme_passcode_keypad_background_color": "#FFFFFF", "theme_passcode_keypad_color": "#191919",
    "theme_passcode_keypad_pressed_background_color": "#F5F5F5", "theme_passcode_keypad_pressed_color": "#B8B8B8",
    "theme_passcode_pattern_line_color": "#FEE500",
}
# The default bubble's `round`. KakaoTalk's chatroom_message_bubble_*_bg_n.9.png (xxhdpi, 110x113 px without
# the 9-patch border, the same px scale as ninepatch.draw_panes' 120x100 body) has corner arcs of radius ~40 px:
# fitting x = r - sqrt(r^2 - (r - y)^2) to the left edge of its top-left corner gives r = 40 (rows 6, 12, 18 and
# 24 sit at x = 21, 13, 8, 5 against 21.6, 13.5, 8.3, 4.8 for r = 40). ninepatch.draw_panes draws the radius as
# round * 36 px, so 40 px asks for 1.11: the scale's end, 1.0 (36 px), is the closest it can draw.
KAKAO_ROUND = 1.0
IMAGE_KEYS = (["home", "chat", "bubble.file"] + ["tabs." + t for t in contract.TABS]
              + ["passcode.%d" % i for i in range(4)] + ["keypad_back", "profile", "add_friend", "launcher"])

# contract key -> the role that colours it; CELL = transparent over a home picture, else the bg
ROLE_OF = {}
for _r, _keys in {
    "bg": "background_color passcode_background_color passcode_keypad_background_color",
    "CELL": "body_cell_color navigationbar_background_color navigationrail_background_color header_cell_color "
            "maintab_cell_color",
    "card": "body_secondary_cell_color direct_share_background_color button_background_color",
    "pressed": "body_cell_pressed_color direct_share_button_color button_pressed_background_color",
    "line": "body_cell_border_color",
    "text": "title_color title_pressed_color paragraph_pressed_color description_pressed_color header_color "
            "feature_browse_tab_focused_color chatroom_input_bar_color chatroom_input_bar_menu_icon_color "
            "direct_share_color passcode_color passcode_keypad_color",
    "subtext": "paragraph_color description_color feature_browse_tab_color",
    "accent": "section_title_color feature_primary_color tab_bannerbadge_background_color "
              "chatroom_unread_count_color chatroom_input_bar_send_button_color notification_background_color "
              "button_selected_background_color passcode_keypad_pressed_background_color "
              "passcode_pattern_line_color",
    "accent2": "feature_primary_pressed_color tab_lightbannerbadge_background_color "
               "notification_background_pressed_color",
    "on_accent": "chatroom_input_bar_send_icon_color notification_color passcode_keypad_pressed_color",
    "chat_bg": "chatroom_background_color",
    "you_text": "chatroom_bubble_you_color",
    "me_text": "chatroom_bubble_me_color",
    "input_bar": "chatroom_input_bar_background_color chatroom_input_bar_menu_button_color",
}.items():
    for _k in _keys.split():
        ROLE_OF["theme_" + _k] = _r
for _k in ("thma11y_action_bar_title_font_color",):
    ROLE_OF[_k] = "text"
ROLE_OF["thma11y_main_tab_bar_line_color"] = "line"
assert set(ROLE_OF) == set(contract.COLOR_KEYS), set(contract.COLOR_KEYS) ^ set(ROLE_OF)
assert set(KAKAO_KEYS) == set(contract.COLOR_KEYS), set(contract.COLOR_KEYS) ^ set(KAKAO_KEYS)


# ---- the form file -------------------------------------------------------------------------------

def new_form(id_, title=""):
    p = PRESETS["kakao"]
    ko, en = ("", "") if not title else (title, "") if HANGUL_RE.search(title) else ("", title)
    return {"form": 1, "id": id_, "title": {"ko": ko, "en": en}, "version": "1.0", "version_code": 1,
            "colors": {r: p[r] for r in ROLES}, "home": None, "chat": None, "anchor": 0.5,
            "bubble": dict(dict(style="drawn"), **{c: p[c] for c in BUBBLE_COLORS}, round=KAKAO_ROUND, tail=True, file=None,
                           size=1.0, x=[0.4, 0.6], y=[0.4, 0.6], pad=[0.2, 0.2, 0.2, 0.2]),
            "tabs": {t: None for t in contract.TABS}, "passcode": [None] * 4,
            "keypad_back": None, "profile": None, "add_friend": None, "launcher": None}


def with_defaults(form):
    """The form with every missing choice filled from a new form, so a hand-edited file never breaks
    compile; a value of the wrong type stays and is reported."""
    def merge(d, base):
        out = dict(base)
        for k, v in d.items():
            out[k] = merge(v, base[k]) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
        return out
    f = merge(form, new_form(form.get("id", "")))
    if isinstance(f["passcode"], list):
        f["passcode"] = (f["passcode"] + [None] * 4)[:4]
    return f


def read(d):
    path = os.path.join(d, "form.json")
    if not os.path.isfile(path):
        raise SystemExit("%s not found" % path)
    try:
        with open(path, encoding="utf-8") as f:
            form = json.load(f)
    except ValueError as e:
        raise SystemExit("%s: %s" % (path, e))
    if not isinstance(form, dict) or form.get("form") != 1:
        raise SystemExit("%s: not a version 1 form" % path)
    return with_defaults(form)


def write_json(path, obj):
    text = json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
    try:
        with open(path, encoding="utf-8", newline="") as f:
            if f.read() == text:   # unchanged: keep the file's time, so `install` can tell what is newer than the APK
                return
    except (OSError, ValueError):
        pass
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def get(form, key):
    a, _, b = key.partition(".")
    return form[a] if not b else form[a][int(b)] if a == "passcode" else form[a][b]


def put_key(form, key, v):
    a, _, b = key.partition(".")
    if not b:
        form[a] = v
    elif a == "passcode":
        form[a][int(b)] = v
    else:
        form[a][b] = v


# ---- colours -------------------------------------------------------------------------------------

def to_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def to_hex(c):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c)


def lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(v / 255) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def ensure(fg, c, target, toward):
    """`c` moved towards `toward` until `fg` reads on it at the `target` contrast."""
    for _ in range(12):
        if contrast(fg, c) >= target:
            break
        c = mix(c, toward, 0.12)
    return c


def home_palette(path):
    """The colours of the home picture, commonest first (6-colour median cut of a thumbnail)."""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im.thumbnail((160, 160))
    q = im.quantize(6, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    return [tuple(pal[i * 3:i * 3 + 3]) for n, i in sorted(q.getcolors(), reverse=True)]


def from_home(path):
    """Colours and bubble colours derived from the home picture: the background near its commonest
    colour, the ink black-ish or white-ish by contrast, the accent its most saturated colour, the rest
    mixed from those, each pair nudged until it reads (>= 3.5)."""
    cols = home_palette(path)
    ink, paper, white, black = (26, 28, 32), (245, 246, 248), (255, 255, 255), (0, 0, 0)
    bg = cols[0]
    text = max((ink, paper), key=lambda c: contrast(c, bg))
    dark = text == paper
    sat = lambda c: colorsys.rgb_to_hsv(*(v / 255 for v in c))
    # The most saturated colour that stands off the bg: a one-colour picture would otherwise give accent == bg.
    lively = sorted((c for c in cols if sat(c)[1] >= 0.2 and contrast(c, bg) >= 2), key=lambda c: -sat(c)[1] * sat(c)[2])
    accent = lively[0] if lively else to_rgb(PRESETS["dark" if dark else "light"]["accent"])   # a grey picture has none of its own
    accent = ensure(bg, accent, 3, text)
    h, s, v = sat(accent)
    accent2 = tuple(x * 255 for x in colorsys.hsv_to_rgb((h + 0.5) % 1, max(s, 0.6), max(v, 0.9)))
    toward = black if dark else white   # the far end of the surfaces: dark ones go darker, light ones lighter
    chat_bg = ensure(text, mix(bg, text, 0.06), 3.5, bg)
    card = ensure(text, mix(bg, paper, 0.08) if dark else mix(bg, white, 0.55), 3.5, bg)
    me_fill = ensure(text, mix(accent, black, 0.55) if dark else mix(accent, white, 0.72), 4, toward)
    out = {"bg": bg, "chat_bg": chat_bg, "card": card, "pressed": mix(bg, text, 0.10), "line": mix(bg, text, 0.20),
           "text": text, "accent": accent, "accent2": accent2,
           "on_accent": max((ink, paper), key=lambda c: contrast(c, accent)),
           "me_text": text, "you_text": text, "input_bar": card, "me_fill": me_fill,
           "me_border": mix(me_fill, text, 0.2), "you_fill": card, "you_border": mix(bg, text, 0.20)}
    sub = mix(text, bg, 0.35)   # the muted ink: as far from the text as it can be and still read on the bg
    for t in (0.35, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05, 0):
        sub = mix(text, bg, t)
        if contrast(sub, bg) >= 3.5 and contrast(sub, chat_bg) >= 3.5:
            break
    out["subtext"] = sub
    return {k: to_hex(c) for k, c in out.items()}


# ---- compile -------------------------------------------------------------------------------------

def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def compile_form(d, form):
    """(theme dict, errors, warnings) for the form in folder d. The theme is always complete: a
    choice that is wrong is replaced by its default there and reported in errors."""
    f = with_defaults(form)
    errors, warnings = [], []
    err = lambda key, code, text: errors.append({"key": key, "code": code, "text": text})
    base = new_form("")
    bad = set()

    def color(key, v, default):
        if isinstance(v, str) and HEX_RE.match(v):
            return v.upper()
        err(key, "color_format", "%s is not a colour like #RRGGBB" % key)
        bad.add(key)
        return default

    def num(key, v, lo, hi, default):
        if is_num(v):
            return min(max(v, lo), hi)
        err(key, "bad_value", "%s must be a number" % key)
        return default

    def nums(key, v, n, lo, hi, default):
        if isinstance(v, list) and len(v) == n and all(is_num(x) for x in v):
            return [min(max(x, lo), hi) for x in v]
        err(key, "bad_value", "%s must be %d numbers" % (key, n))
        return default

    id_ = f["id"] if isinstance(f["id"], str) else ""
    if not ID_RE.match(id_):
        err("id", "bad_value", "the id must be a-z, 0-9 and _, starting with a letter, 2-30 long")
    elif id_ in JAVA_WORDS:
        err("id", "bad_value", "'%s' is a Java keyword and cannot be an id; try my_%s" % (id_, id_))
    elif id_ in RESERVED:
        err("id", "bad_value", "'%s' is a name Windows keeps for itself and cannot be an id; try my_%s" % (id_, id_))
    title = f["title"] if isinstance(f["title"], dict) else {}
    ko, en = (str(title.get(k) or "").strip() for k in ("ko", "en"))
    if not ko and not en:
        err("title.ko", "title_empty", "the theme needs a name")
    ver = f["version"].strip() if isinstance(f["version"], str) else ""
    if not ver:
        err("version", "bad_value", "the version must be text such as 1.0")
        ver = "1.0"
    code = f["version_code"]
    if not isinstance(code, int) or isinstance(code, bool) or code < 1:
        err("version_code", "bad_value", "the version number must be a whole number from 1")
        code = 1
    cols = f["colors"] if isinstance(f["colors"], dict) else {}
    pal = {r: color("colors." + r, cols.get(r), PRESETS["kakao"][r]) for r in ROLES}
    b = f["bubble"] if isinstance(f["bubble"], dict) else {}
    for c in BUBBLE_COLORS:
        pal[c] = color("bubble." + c, b.get(c), PRESETS["kakao"][c])
    anchor = num("anchor", f["anchor"], 0, 1, 0.5)
    style = b.get("style")
    if style not in ("drawn", "image"):
        err("bubble.style", "bad_value", "the bubble style is 'drawn' or 'image'")
        style = "drawn"
    rnd = num("bubble.round", b.get("round"), 0, 1, KAKAO_ROUND)
    tail = b.get("tail")
    if not isinstance(tail, bool):
        err("bubble.tail", "bad_value", "bubble.tail is true or false")
        tail = True
    size = num("bubble.size", b.get("size"), 0.6, 1.6, 1.0)
    bx = nums("bubble.x", b.get("x"), 2, 0, 1, [0.4, 0.6])
    by = nums("bubble.y", b.get("y"), 2, 0, 1, [0.4, 0.6])
    pad = nums("bubble.pad", b.get("pad"), 4, 0, 0.45, [0.2] * 4)
    paths = {}
    for k in IMAGE_KEYS:
        v = get(f, k) if k != "bubble.file" else b.get("file")
        if v is None:
            continue
        if not isinstance(v, str) or not v.startswith("src/") or ".." in v:
            err(k, "bad_value", "%s must be a picture inside src/ (or null)" % k)
        elif not os.path.isfile(os.path.join(d, v)):
            err(k, "file_missing", "%s: the picture %s is gone" % (k, v))   # left out of the theme.json
        else:
            paths[k] = v
    # -- warnings
    def pair(ra, rb, ka, kb):
        a, b_ = pal[ra], pal[rb]
        # both KakaoTalk's own colours: its choice (the yellow accent on white), not the user's mistake
        if ka not in bad and kb not in bad and not (a == PRESETS["kakao"][ra] and b_ == PRESETS["kakao"][rb]):
            r = contrast(to_rgb(a), to_rgb(b_))
            if r < 3.0:
                warnings.append({"key": ka, "code": "low_contrast", "with": kb, "ratio": round(r, 2),
                                 "text": "%s on %s is hard to read (contrast %.1f, aim for 3 or more)" % (ka, kb, r)})
    pair("text", "bg", "colors.text", "colors.bg")
    pair("subtext", "bg", "colors.subtext", "colors.bg")
    pair("text", "chat_bg", "colors.text", "colors.chat_bg")
    pair("on_accent", "accent", "colors.on_accent", "colors.accent")
    pair("accent", "bg", "colors.accent", "colors.bg")   # section titles, send button, unread badge sit on the bg
    if style == "drawn" or not paths.get("bubble.file"):
        pair("me_text", "me_fill", "colors.me_text", "bubble.me_fill")
        pair("you_text", "you_fill", "colors.you_text", "bubble.you_fill")
    for k, p in paths.items():
        wh = image_size(os.path.join(d, p))
        if not wh:
            continue
        if k in ("home", "chat") and wh[0] * 2 < wh[1]:
            warnings.append({"key": k, "code": "narrow_image",
                             "text": "this picture is narrower than a phone screen; it is cropped top and bottom"})
        elif k not in ("home", "chat", "bubble.file") and min(wh) < 128:
            warnings.append({"key": k, "code": "small_image",
                             "text": "this picture is small (%dx%d); 256 px or more looks sharper" % wh})
    # -- the theme.json
    home = paths.get("home") or None
    palette = dict(pal, clear="#00" + pal["bg"][1:])
    # A key whose role still has KakaoTalk's own colour gets KakaoTalk's exact value for that key, in a palette
    # entry of its own ("accent@section_title_color"): the 13 roles are coarser than the stock theme (the accent
    # feeds a yellow send button and a grey section title), so mapping the key to the role would flatten it.
    # Once the user changes a role, all the keys it feeds follow it, as before. A cell over a home picture stays
    # clear; without one it is the bg's own colour, exact while the bg is KakaoTalk's.
    colors = {}
    for k, r in ROLE_OF.items():
        if r == "CELL":
            if home:
                colors[k] = "clear"
                continue
            r = "bg"
        if pal[r] == PRESETS["kakao"][r]:
            colors[k] = "%s@%s" % (r, re.sub(r"^(theme|thma11y)_", "", k))
            palette[colors[k]] = KAKAO_KEYS[k]
        else:
            colors[k] = r
    t = {"": en or ko or id_}
    if ko:
        t["ko"] = ko
    fit = style == "image" and paths.get("bubble.file")
    bubble = ({"style": "fit", "file": paths["bubble.file"], "height": round(112 * size), "x": bx, "y": by, "pad": pad}
              if fit else
              {"style": "drawn", "me": {"fill": "me_fill", "border": "me_border"},
               "you": {"fill": "you_fill", "border": "you_border"}, "round": rnd, "tail": tail})
    icons = {"muted": "subtext"}
    files = [paths.get("tabs." + n) for n in contract.TABS]
    if any(files):
        icons["tabs"] = {"files": files, "fill": 0.86}
    files = [paths.get("passcode.%d" % i) for i in range(4)]
    if any(files):
        icons["passcode"] = {"files": files, "diam": 80}
    if "profile" in paths:
        icons["profile"] = {"photo": paths["profile"]}
    if "add_friend" in paths:
        icons["add_friend"] = {"file": paths["add_friend"], "diam": 72, "plate": "card", "pressed_plate": "accent"}
    if "keypad_back" in paths:
        icons["keypad_back"] = {"file": paths["keypad_back"], "diam": 84}
    icons["launcher"] = ({"photo": paths["launcher"]} if "launcher" in paths
                         else {"drawn": {"plate": "accent", "ink": "on_accent"}})
    grounds = {n: paths[k] for n, k in zip(contract.GROUND_NAMES, ("home", "chat")) if k in paths}
    grounds["anchor"] = anchor
    package, signing = "talk.theme." + id_, {"keystore": "key.jks", "alias": id_}
    if "package" in f:   # the overrides of a converted hand-made theme (see the module docstring)
        p = f["package"]
        if isinstance(p, str) and PKG_RE.match(p) and not JAVA_WORDS.intersection(p.split(".")):
            package = p
        else:
            err("package", "bad_value", "the package must be a Java package name such as talk.theme.mine")
    if "signing" in f:
        s = f["signing"]
        if isinstance(s, dict) and all(isinstance(s.get(k), str) and s[k].strip() for k in ("keystore", "alias")):
            signing = {"keystore": s["keystore"], "alias": s["alias"]}
        else:
            err("signing", "bad_value", "signing needs a keystore file name and an alias")
    theme = {"package": package, "version": [code, ver], "title": t, "palette": palette,
             "colors": colors, "bubble": bubble,
             "icons": icons, "grounds": grounds, "signing": signing}
    theme["colors"] = {k: colors[k] for k in contract.COLOR_KEYS}
    return theme, errors, warnings


def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:   # not a picture, or no Pillow: the other checks speak for it
        return None


def save(d, form):
    """Writes form.json and the theme.json compiled from it; returns the state."""
    write_json(os.path.join(d, "form.json"), form)
    theme, errors, warnings = compile_form(d, form)   # once: the state reports what the theme.json was made with
    write_json(os.path.join(d, "theme.json"), theme)
    return state(d, form, compiled=(errors, warnings))


def app_id(d, form=None):
    """The id a build of folder d is named by: a form's own id, whatever the folder is called (an unsaved theme
    lives in _new_1 but is the app new_1), else the folder's name (a hand-made theme). An id that is not valid
    (the compile reports it) falls back to the folder too: it must not reach a path."""
    if form is not None or os.path.isfile(os.path.join(d, "form.json")):
        i = (read(d) if form is None else form).get("id")
        if valid_id(i):
            return i
    return os.path.basename(os.path.abspath(d))


def state(d, form=None, extra=(), compiled=None):
    d = os.path.abspath(d)
    form = read(d) if form is None else with_defaults(form)
    errors, warnings = compiled if compiled is not None else compile_form(d, form)[1:]
    errors = list(extra) + errors
    id_ = app_id(d, form)
    out = os.path.join(apk.DATA, "build", id_, id_ + ".apk")
    files = {}
    for k in IMAGE_KEYS:
        v = get(form, k)
        p = os.path.normpath(os.path.join(d, v)) if isinstance(v, str) else None
        files[k] = {"path": p, "exists": bool(p) and os.path.isfile(p)}
    return {"dir": d, "id": id_, "form": form, "files": files, "errors": errors, "warnings": warnings,
            "ok": not errors, "apk": out, "apk_exists": os.path.isfile(out), "preview": {}}


def build_ready(d):
    """Compiles the form of folder d for the build; SystemExit with every error when it has any."""
    form = read(d)
    st = save(d, form)
    if st["errors"]:
        raise SystemExit("the form has errors:\n" + "\n".join("  %s: %s" % (e["key"], e["text"]) for e in st["errors"]))
    for w in st["warnings"]:
        print("warning: %s: %s" % (w["key"], w["text"]))


# ---- the verbs -----------------------------------------------------------------------------------

def want(key, ok, what):
    if not ok:
        raise SystemExit("%s must be %s" % (key, what))


def frac_pair(v):
    a, b = sorted(min(max(x, 0), 1) for x in v)
    if b - a < 0.02:
        a = min(a, 0.98)
        b = a + 0.02
    return [round(a, 4), round(b, 4)]


def set_value(form, key, v):
    if key in IMAGE_KEYS:
        want(key, v is None, "null here (a picture is set with 'put'; null clears it)")
        put_key(form, key, None)
        return
    a, _, b = key.partition(".")
    if key in ("title.ko", "title.en"):
        want(key, v is None or isinstance(v, str), "text")
        form["title"][b] = (v or "").strip()
    elif key == "version":
        want(key, isinstance(v, str), "text")
        form["version"] = v.strip()
    elif key == "version_code":
        want(key, isinstance(v, int) and not isinstance(v, bool) and v >= 1, "a whole number from 1")
        form[key] = v
    elif a == "colors" and b in ROLES or key in ["bubble." + c for c in BUBBLE_COLORS]:
        want(key, isinstance(v, str), "a colour like #RRGGBB")
        v = v.strip()
        put_key(form, key, v.upper() if HEX_RE.match(v) else v)   # a bad one is kept and reported by compile
    elif key == "anchor" or key in ("bubble.round", "bubble.size"):
        want(key, is_num(v), "a number")
        lo, hi = (0.6, 1.6) if key == "bubble.size" else (0, 1)
        put_key(form, key, min(max(v, lo), hi))
    elif key == "bubble.tail":
        want(key, isinstance(v, bool), "true or false")
        form["bubble"]["tail"] = v
    elif key == "bubble.style":
        want(key, v in ("drawn", "image"), '"drawn" or "image"')
        form["bubble"]["style"] = v
    elif key in ("bubble.x", "bubble.y"):
        want(key, isinstance(v, list) and len(v) == 2 and all(is_num(x) for x in v), "two numbers [from, to]")
        form["bubble"][b] = frac_pair(v)
    elif key == "bubble.pad":
        want(key, isinstance(v, list) and len(v) == 4 and all(is_num(x) for x in v), "four numbers [l, t, r, b]")
        form["bubble"]["pad"] = [min(max(x, 0), 0.45) for x in v]
    else:
        raise SystemExit("unknown key '%s'" % key)


def longest_flat(a, lo, hi, tol=2.0):
    """The longest run of neighbouring columns of a (W x H x 4) that look the same, within the
    fractions lo..hi of the width: a stretch band that shows no seam. (start, end) fractions, or None."""
    import numpy as np
    d = np.abs(a[:, 1:].astype(float) - a[:, :-1].astype(float)).mean(axis=(0, 2)) if a.shape[1] > 1 else []
    n = a.shape[1]
    best, run0 = None, None
    for i in range(int(n * lo), int(n * hi)):
        if i < len(d) and d[i] <= tol:
            run0 = i if run0 is None else run0
            if best is None or i + 1 - run0 > best[1] - best[0]:
                best = (run0, i + 1)
        else:
            run0 = None
    return None if best is None or best[1] - best[0] < 2 else (best[0] / n, best[1] / n)


def guess_bubble(path):
    """x, y, pad of a bubble picture: the flattest central runs of columns and rows of the picture
    trimmed to its alpha, and the text box from those bands (the user nudges them after)."""
    import numpy as np
    from PIL import Image
    a = np.array(Image.open(path).convert("RGBA"))
    ys, xs = np.nonzero(a[..., 3] > 2)
    if len(xs):
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    x = longest_flat(a, 0.15, 0.85) or (0.4, 0.6)
    y = longest_flat(a.transpose(1, 0, 2), 0.15, 0.85) or (0.4, 0.6)
    pad = [x[0], y[0], 1 - x[1], 1 - y[1]]
    return [round(v, 3) for v in x], [round(v, 3) for v in y], [round(min(max(v, 0), 0.45), 3) for v in pad]


def put_image(d, key, image):
    from PIL import Image
    if key not in IMAGE_KEYS:
        raise SystemExit("unknown picture key '%s'; keys: %s" % (key, ", ".join(IMAGE_KEYS)))
    if not os.path.isfile(image):
        raise SystemExit("image %s not found" % image)
    if os.path.splitext(image)[1].lower() not in EXTS:
        raise SystemExit("image must be one of %s" % " ".join(EXTS))
    try:
        with Image.open(image) as im:
            im.load()
    except Exception as e:
        raise SystemExit("cannot read image %s: %s" % (image, e))
    form = read(d)
    path = "src/" + slots.into_src(d, image)
    if key == "bubble.file":
        form["bubble"]["style"] = "image"
        form["bubble"]["x"], form["bubble"]["y"], form["bubble"]["pad"] = guess_bubble(os.path.join(d, path))
    put_key(form, key, path)
    return save(d, form)


def preset(d, name):
    form = read(d)
    if name in PRESETS:
        p = PRESETS[name]
    elif name == "from_home":
        home = form["home"]
        if not home:
            return state(d, form, [{"key": "home", "code": "no_home", "text": "choose a home background first"}])
        path = os.path.join(d, home)
        if not os.path.isfile(path):
            raise SystemExit("the home picture %s is gone" % home)
        p = from_home(path)
    else:
        raise SystemExit("unknown preset '%s'; presets: light, dark, from_home" % name)
    form["colors"] = {r: p[r] for r in ROLES}
    form["bubble"].update({c: p[c] for c in BUBBLE_COLORS})
    return save(d, form)


def preview(d):
    from . import icons, manifest, ninepatch
    form = read(d)
    st = save(d, form)
    if any(e["code"] == "file_missing" for e in st["errors"]):
        return st
    try:
        theme = manifest.load(d)
    except SystemExit as e:
        st["errors"].append({"key": "", "code": "bad_value", "text": str(e)})
        st["ok"] = False
        return st
    theme["name"] = app_id(d, form)   # the app, not the folder (load names it by the folder)
    out = os.path.join(apk.DATA, "preview", theme["name"])   # its own folder: a preview shares nothing with data/build
    with contextlib.redirect_stdout(io.StringIO()):   # the cutters talk; the last stdout line must be the state
        ninepatch.run(theme, os.path.join(out, "cut"))
        icons.run(theme, os.path.join(out, "icons"))
    from . import preview as pv   # lazily: a state or set needs no drawing
    st["preview"] = pv.render(theme, out, out)
    return st


def carry_keystore(src_dir, keystore, work):
    """Copies a theme's keystore (path relative to src_dir) and its .pass into the working copy as
    key.jks, so a build of the copy signs with the theme's own key. True when there was one."""
    ks = os.path.normpath(os.path.join(src_dir, keystore))
    if not os.path.isfile(ks):
        return False
    shutil.copyfile(ks, os.path.join(work, "key.jks"))
    if os.path.isfile(ks + ".pass"):
        shutil.copyfile(ks + ".pass", os.path.join(work, "key.jks.pass"))
    return True


def keystore_warning(src_dir):
    return {"key": "signing", "code": "no_keystore",
            "text": "the keystore of %s is not there: the first build signs with a new key, so the app cannot update the installed one" % os.path.basename(src_dir)}


def import_theme(theme_dir, work_dir):
    """Turns a hand-made theme (theme.json, no form.json) into a form in work_dir; returns the warnings
    (a picture that is not in the folder, as in a clone, is left out). Lossy by nature: the 51 colour
    keys collapse to the 13 roles, so the preview of the result is what a save writes.
      colours   per role the commonest resolved colour of the contract keys it feeds (ROLE_OF read
                backwards); a cell that is `clear` stays the cell rule (clear over a home picture)
      pictures  the grounds' source files; the bubble as the cut picture (ninepatch run into a scratch
                folder) with its bands and padding as fractions; each icon the cut PNG icons.run makes
      kept      package, version, title and signing (a copy of the keystore is key.jks in work_dir)"""
    import collections, copy
    from . import icons, manifest, ninepatch
    t = manifest.load(theme_dir, files=False)
    work_dir = os.path.abspath(work_dir)
    stage = os.path.join(work_dir, ".import")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    warns = []
    has = lambda p: isinstance(p, str) and os.path.isfile(p)

    def warn(key, p):
        warns.append({"key": key, "code": "src_missing", "text": "%s: the picture %s is not in the theme folder" % (key, os.path.basename(p))})

    def keep(key, path):   # a picture file into src/ under a readable name, then the key
        put_key(f, key, "src/" + slots.into_src(work_dir, path))

    f = new_form(os.path.basename(work_dir))
    pal = t["palette"]
    votes = {r: collections.Counter() for r in ROLES}
    for k, r in ROLE_OF.items():
        h = pal[t["colors"][k]].lstrip("#")
        if r != "CELL" and not (len(h) == 8 and h[:2] == "00") and HEX_RE.match("#" + h[-6:]):
            votes[r]["#" + h[-6:].upper()] += 1
    for r in ROLES:
        if votes[r]:
            f["colors"][r] = votes[r].most_common(1)[0][0]
    ti = t["title"]
    f["title"] = {"ko": ti.get("ko", ""), "en": ti.get("", "")} if isinstance(ti, dict) else {"ko": "", "en": str(ti)}
    f["version_code"], f["version"] = t["version"][0], str(t["version"][1])
    f["package"] = t["package"]
    f["signing"] = {"keystore": "key.jks", "alias": t["signing"]["alias"]}
    if not carry_keystore(theme_dir, t["signing"]["keystore"], work_dir):   # the manifest made the path absolute: dir is moot
        warns.append(keystore_warning(theme_dir))
    g = t["grounds"]
    for key, n in zip(("home", "chat"), contract.GROUND_NAMES):
        if has(g.get(n)):
            keep(key, g[n])
        elif g.get(n):
            warn(key, g[n])
    if is_num(g.get("anchor")):
        f["anchor"] = min(max(g["anchor"], 0), 1)
    b = t["bubble"]
    fb = f["bubble"]
    if b.get("style") == "drawn":
        for side in ("me", "you"):
            for part in ("fill", "border"):
                h = pal[b[side][part]][-6:]
                if HEX_RE.match("#" + h):
                    fb["%s_%s" % (side, part)] = "#" + h.upper()
        fb["round"], fb["tail"] = min(max(b["round"], 0), 1), b["tail"]
    elif not has(b["file"]):
        warn("bubble.file", b["file"])
    else:
        with contextlib.redirect_stdout(io.StringIO()):
            ninepatch.run(t, os.path.join(stage, "cut"))
        with open(os.path.join(stage, "cut", "cut.json"), encoding="utf-8") as fh:
            m = json.load(fh)[contract.BUBBLE_FILES[0]]
        w, h = m["size"]
        wide = lambda bands: max(bands, key=lambda p: p[1] - p[0])   # one band is kept: the widest
        p = m["pad"]
        fb["x"], fb["y"] = frac_pair([wide(m["x"])[0] / w, wide(m["x"])[1] / w]), frac_pair([wide(m["y"])[0] / h, wide(m["y"])[1] / h])
        fb["pad"] = [round(min(max(v, 0), 0.45), 3) for v in (p["l"] / w, p["t"] / h, p["r"] / w, p["b"] / h)]
        if is_num(b.get("height")):
            fb["size"] = min(max(b["height"] / 112, 0.6), 1.6)
        fb["style"] = "image"
        os.replace(os.path.join(stage, "cut", contract.BUBBLE_FILES[0] + ".png"), os.path.join(stage, "bubble.png"))
        keep("bubble.file", os.path.join(stage, "bubble.png"))
    # icons: a recipe whose source is not there is dropped, and the rest are cut as the build cuts them
    ic = copy.deepcopy(t["icons"])
    ic["sheets"] = {k: p for k, p in ic.get("sheets", {}).items() if has(p)}
    keys = {"tabs": ["tabs." + n for n in contract.TABS], "passcode": ["passcode.%d" % i for i in range(4)],
            "profile": ["profile"], "add_friend": ["add_friend"], "keypad_back": ["keypad_back"], "launcher": ["launcher"]}
    for k, ks in keys.items():
        r = ic.get(k)
        if not r or "drawn" in r:
            continue
        if "files" in r:
            for i, p in enumerate(r["files"]):
                if p and not has(p):
                    warn(ks[i], p)
                    r["files"][i] = None
            ok = any(r["files"])
        else:
            p = r["photo"] if "photo" in r else r["file"] if "file" in r else ic["sheets"].get(r.get("sheet"))
            ok = bool(p) and has(p)
            if not ok:
                for key in ks:
                    warn(key, p or r.get("sheet", "?"))
        if not ok:
            del ic[k]
    with contextlib.redirect_stdout(io.StringIO()):
        icons.run(dict(t, icons=ic), os.path.join(stage, "icons"))
    with open(os.path.join(stage, "icons", "icons.json"), encoding="utf-8") as fh:
        where = json.load(fh)
    cut = {"theme_maintab_ico_%s_focused_image" % n: ("tabs." + n, "tab_" + n) for n in contract.TABS}
    cut.update({"theme_passcode_%02d_checked_image" % (i + 1): ("passcode.%d" % i, "passcode_%d" % i) for i in range(4)})
    cut.update({"theme_profile_01_image": ("profile", "profile"), "theme_find_add_friend_button_image": ("add_friend", "add_friend"),
                "thma11y_passlock_keypad_back_button_icon": ("keypad_back", "keypad_back"), "icon": ("launcher", "launcher")})
    for res, (key, nice) in cut.items():
        png = os.path.join(stage, "icons", res + ".png")
        if os.path.isfile(png) and where.get(res) != "drawn":   # a drawn launcher is the form's own default
            os.replace(png, os.path.join(stage, nice + ".png"))
            keep(key, os.path.join(stage, nice + ".png"))
    save(work_dir, f)
    shutil.rmtree(stage, ignore_errors=True)
    return warns


def new(parent, id_, title=""):
    if not ID_RE.match(id_):
        raise SystemExit("the id '%s' is not valid: a-z, 0-9 and _, starting with a letter, 2-30 long" % id_)
    if id_ in JAVA_WORDS:
        raise SystemExit("the id '%s' is a Java keyword; try my_%s" % (id_, id_))
    d = os.path.abspath(os.path.join(parent, id_))
    if os.path.exists(d):
        raise SystemExit("%s already exists" % d)
    os.makedirs(d)
    return save(d, new_form(id_, title.strip()))


def valid_id(i):
    """Whether i can be an id: it becomes a folder name under data/ and a segment of the Java package."""
    return isinstance(i, str) and bool(ID_RE.match(i)) and i not in JAVA_WORDS and i not in RESERVED


def ids_in(parent):
    """The ids of the form themes directly in folder parent; a folder's name may differ from its id."""
    out = set()
    for n in os.listdir(parent) if os.path.isdir(parent) else ():
        try:
            with open(os.path.join(parent, n, "form.json"), encoding="utf-8") as fh:
                i = json.load(fh).get("id")
        except (OSError, ValueError, AttributeError):   # no form, not JSON, not an object
            continue
        if isinstance(i, str):
            out.add(i)
    return out


def slug(title, parent=None):
    """A theme id made from a title: its ASCII letters and digits in lower case, at most 30 long. Fewer
    than 2 letters (a Korean title, say) gives theme_<yymmdd>; a start that is not a letter gets t_, a
    Java word (or a name Windows keeps for itself) my_. With a parent folder, an id taken there, as a
    folder's name or as a theme's id, gets _2, _3..."""
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    if sum(c.isalpha() for c in s) < 2:
        s = "theme_" + datetime.date.today().strftime("%y%m%d")
    elif not s[0].isalpha():
        s = "t_" + s
    if s in JAVA_WORDS or s in RESERVED:
        s = "my_" + s
    s = s[:30].rstrip("_")
    if parent:
        base, n, ids = s, 1, ids_in(parent)
        while os.path.exists(os.path.join(parent, s)) or s in ids:
            n += 1
            tail = "_%d" % n
            s = base[:30 - len(tail)].rstrip("_") + tail
    return s


def create(parent, title=""):
    """new() with the id made from the title (slug); the parent folder is made when it is not there."""
    os.makedirs(parent, exist_ok=True)
    return new(parent, slug(title, parent), title.strip())


def run(args):
    """The state (a dict) of the verb in args = [verb, ...]; SystemExit with a message on bad arguments."""
    verb, a = (args[0] if args else ""), args[1:]
    if verb == "new" and len(a) in (2, 3):
        return new(*a)
    if verb == "create" and len(a) in (1, 2):
        return create(*a)
    if verb == "state" and len(a) == 1:
        return state(a[0])
    if verb == "preview" and len(a) == 1:
        return preview(a[0])
    if verb == "preset" and len(a) == 2:
        return preset(*a)
    if verb == "put" and len(a) == 3:
        return put_image(os.path.abspath(a[0]), a[1], a[2])
    if verb == "set" and len(a) == 3:
        try:
            v = json.loads(a[2])
        except ValueError as e:
            raise SystemExit("the value must be JSON (text in quotes): %s" % e)
        d = os.path.abspath(a[0])
        form = read(d)
        set_value(form, a[1], v)
        return save(d, form)
    raise SystemExit("usage: form new <parent dir> <id> [<title>] | create <parent dir> [<title>] | state <dir> | set <dir> <key> <json> | "
                     "put <dir> <image key> <image> | preset <dir> <light|dark|from_home> | preview <dir>")
