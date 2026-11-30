"""Loads a theme folder's theme.json and checks it against the contract.
Reads <theme dir>/theme.json; every file path in it (bubble, icon sheets, grounds, keystore) is
relative to the theme dir and comes back absolute. Raises SystemExit with a plain message on the
first thing that is missing or does not match: a colour key without a palette name, a palette name
that is not defined, an icon cell outside the sheet, a source file that is not there."""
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
    for k in ("scale", "x", "y", "edge", "inset", "file"):
        if k not in t["bubble"]:
            fail("bubble: missing '%s'" % k)
    ic = t["icons"]
    for k in ("sheets", "grid", "tabs", "passcode", "profile", "add_friend", "keypad_back", "launcher", "muted"):
        if k not in ic:
            fail("icons: missing '%s'" % k)
    cells = ic["grid"][0] * ic["grid"][1]
    photos = []
    for k in ("tabs", "passcode", "profile", "add_friend", "keypad_back", "launcher"):
        r = ic[k]
        if "photo" in r and k in ("profile", "launcher"):   # a photo instead of an emblem
            photos.append(r)
            continue
        if r.get("sheet") not in ic["sheets"]:
            fail("icons.%s: sheet '%s' is not in icons.sheets" % (k, r.get("sheet")))
        for c in r.get("cells", [r.get("cell")]):
            if c is None or not 0 <= c < cells:
                fail("icons.%s: cell %s is outside the %d-cell grid" % (k, c, cells))
        if k == "tabs":
            if "fill" not in r or len(r["cells"]) != len(contract.TABS):
                fail("icons.tabs: needs 'fill' and %d cells" % len(contract.TABS))
        elif k == "passcode":
            if "diam" not in r or len(r["cells"]) != 4:
                fail("icons.passcode: needs 'diam' and 4 cells")
        elif "diam" not in r:
            fail("icons.%s: missing 'diam'" % k)
        for p in ("plate", "pressed_plate"):
            if p in r and r[p] not in pal:
                fail("icons.%s.%s '%s' is not in the palette" % (k, p, r[p]))
    if ic["muted"] not in pal:
        fail("icons.muted '%s' is not in the palette" % ic["muted"])
    for n in contract.GROUND_NAMES:
        if n not in t["grounds"]:
            fail("grounds: no file for %s" % n)
    if "anchor" not in t["grounds"]:
        fail("grounds: missing 'anchor'")
    for k in ("keystore", "alias"):
        if k not in t["signing"]:
            fail("signing: missing '%s'" % k)
    if "password" in t["signing"]:   # it lives beside the keystore (apk.password_file)
        fail("signing: no 'password' here; put it in the keystore's .pass file")

    def rel(p):
        return os.path.normpath(os.path.join(theme_dir, p))
    t["bubble"]["file"] = rel(t["bubble"]["file"])
    ic["sheets"] = {k: rel(v) for k, v in ic["sheets"].items()}
    for r in photos:
        r["photo"] = rel(r["photo"])
    for n in contract.GROUND_NAMES:
        t["grounds"][n] = rel(t["grounds"][n])
    t["signing"]["keystore"] = rel(t["signing"]["keystore"])
    for f in [t["bubble"]["file"]] + list(ic["sheets"].values()) + [t["grounds"][n] for n in contract.GROUND_NAMES] + [r["photo"] for r in photos]:
        if files and not os.path.isfile(f):
            fail("source file %s not found" % f)
    return t


def rgb(t, name):
    """A palette entry as (r, g, b) ints."""
    h = t["palette"][name][1:]
    h = h[-6:]
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
