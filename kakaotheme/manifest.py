"""Loads a theme folder's theme.json and checks it against the contract.
Reads <theme dir>/theme.json; every file path in it (bubble, icon sheets, grounds, keystore) is
relative to the theme dir and comes back absolute. Raises SystemExit with a plain message on the
first thing that is missing or does not match: a colour key without a palette name, a palette name
that is not defined, an icon cell outside the sheet, a source file that is not there.
Both the hand-made form (anomaly: sheets, one bubble pane) and the generated one (form.py: files,
a drawn or fitted bubble, any picture left out) load; whatever is left out is not shipped."""
import json, os
from . import contract


def fail(msg):
    raise SystemExit("theme.json: " + msg)


def load(theme_dir, files=True):
    """files=False skips the last check, that the source files exist: a public checkout has no
    themes/<name>/src/ (the art is kept private), but its theme.json still checks."""
    theme_dir = os.path.abspath(theme_dir)
    path = os.path.join(theme_dir, "theme.json")
    if not os.path.isfile(path):
        fail("%s not found" % path)
    with open(path, encoding="utf-8") as f:
        t = json.load(f)
    t["dir"] = theme_dir
    t["name"] = os.path.basename(theme_dir)
    for k in ("package", "version", "title", "palette", "colors", "bubble", "icons", "grounds", "signing"):
        if k not in t:
            fail("missing '%s'" % k)
    pal = t["palette"]
    for k in contract.COLOR_KEYS:
        if k not in t["colors"]:
            fail("colour key '%s' has no palette name" % k)
    for k, v in t["colors"].items():
        if k not in contract.COLOR_KEYS:
            fail("'%s' is not a colour key of the contract" % k)
        if v not in pal:
            fail("colour '%s' names '%s', which is not in the palette" % (k, v))
    check_bubble(t["bubble"], pal)
    ic = t["icons"]
    if "muted" not in ic:
        fail("icons: missing 'muted'")
    if ic["muted"] not in pal:
        fail("icons.muted '%s' is not in the palette" % ic["muted"])
    cells = ic["grid"][0] * ic["grid"][1] if "grid" in ic else 0
    srcs = []   # every source file, made absolute below and checked to exist

    def rel(p):
        return os.path.normpath(os.path.join(theme_dir, p))

    def fix(d, k):
        d[k] = rel(d[k])
        srcs.append(d[k])

    def fix_list(d, k, n):
        if not isinstance(d[k], list) or len(d[k]) != n:
            fail("icons: '%s' needs a list of %d" % (k, n))
        d[k] = [None if p is None else rel(p) for p in d[k]]   # null = KakaoTalk keeps its own
        srcs.extend(p for p in d[k] if p)

    for k in ("tabs", "passcode", "profile", "add_friend", "keypad_back", "launcher"):
        if k not in ic:
            continue   # not shipped: KakaoTalk keeps its own (the launcher gets a drawn one)
        r = ic[k]
        if k == "launcher" and "drawn" in r:
            for p in ("plate", "ink"):
                if r["drawn"].get(p) not in pal:
                    fail("icons.launcher.drawn.%s '%s' is not in the palette" % (p, r["drawn"].get(p)))
            continue
        if "photo" in r and k in ("profile", "launcher"):   # a photo instead of an emblem
            fix(r, "photo")
            continue
        if k in ("tabs", "passcode") and "files" in r:   # emblems from files, one per tab / slot
            fix_list(r, "files", len(contract.TABS) if k == "tabs" else 4)
        elif k not in ("tabs", "passcode") and "file" in r:
            fix(r, "file")
        else:   # emblems cut from a sheet
            if "sheets" not in ic or "grid" not in ic:
                fail("icons.%s: a sheet recipe needs icons.sheets and icons.grid" % k)
            if r.get("sheet") not in ic["sheets"]:
                fail("icons.%s: sheet '%s' is not in icons.sheets" % (k, r.get("sheet")))
            for c in r.get("cells", [r.get("cell")]):
                if c is None or not 0 <= c < cells:
                    fail("icons.%s: cell %s is outside the %d-cell grid" % (k, c, cells))
            if k == "tabs" and len(r["cells"]) != len(contract.TABS):
                fail("icons.tabs: needs %d cells" % len(contract.TABS))
            if k == "passcode" and len(r["cells"]) != 4:
                fail("icons.passcode: needs 4 cells")
        if k == "tabs":
            if "fill" not in r:
                fail("icons.tabs: needs 'fill'")
        elif "diam" not in r:
            fail("icons.%s: needs 'diam'" % k)
        if "photo" not in r and k in ("profile", "add_friend", "launcher") and "plate" not in r:
            fail("icons.%s: needs 'plate'" % k)
        if k == "add_friend" and "pressed_plate" not in r:
            fail("icons.add_friend: needs 'pressed_plate'")
        for p in ("plate", "pressed_plate"):
            if p in r and r[p] not in pal:
                fail("icons.%s.%s '%s' is not in the palette" % (k, p, r[p]))
    g = t["grounds"]   # each ground is optional: one that is not named is not shipped
    g.setdefault("anchor", 0.5)
    for n in contract.GROUND_NAMES + (contract.PASSCODE_GROUND,):
        if g.get(n):
            fix(g, n)
    for k in ("keystore", "alias"):
        if k not in t["signing"]:
            fail("signing: missing '%s'" % k)
    if "password" in t["signing"]:   # it lives beside the keystore (apk.password_file)
        fail("signing: no 'password' here; put it in the keystore's .pass file")
    t["signing"]["keystore"] = rel(t["signing"]["keystore"])
    if "file" in t["bubble"]:
        fix(t["bubble"], "file")
    if "sheets" in ic:
        ic["sheets"] = {k: rel(v) for k, v in ic["sheets"].items()}
        srcs.extend(ic["sheets"].values())
    for f in srcs:
        if files and not os.path.isfile(f):
            fail("source file %s not found" % f)
    return t


def check_bubble(b, pal):
    """The three forms: the old one pane (no 'style'), 'drawn' (the builder draws it) and 'fit' (one picture)."""
    style = b.get("style")
    if style is None:
        for k in ("scale", "x", "y", "edge", "inset", "file"):
            if k not in b:
                fail("bubble: missing '%s'" % k)
    elif style == "drawn":
        for side in ("me", "you"):
            for p in ("fill", "border"):
                if b.get(side, {}).get(p) not in pal:
                    fail("bubble.%s.%s '%s' is not in the palette" % (side, p, b.get(side, {}).get(p)))
        if not isinstance(b.get("round"), (int, float)) or not isinstance(b.get("tail"), bool):
            fail("bubble: drawn needs a number 'round' and a true/false 'tail'")
    elif style == "fit":
        for k in ("file", "height", "x", "y", "pad"):
            if k not in b:
                fail("bubble: missing '%s'" % k)
        if len(b["x"]) != 2 or len(b["y"]) != 2 or len(b["pad"]) != 4 or not b["height"] > 0:
            fail("bubble: fit needs a 'height', x and y as [from, to] and 'pad' as [l, t, r, b]")
    else:
        fail("bubble: unknown style '%s'" % style)


def rgb(t, name):
    """A palette entry as (r, g, b) ints."""
    h = t["palette"][name][1:]
    h = h[-6:]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
