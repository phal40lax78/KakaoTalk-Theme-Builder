"""The four pictures a theme is made of, as slots a GUI can show and fill: home and chat ground,
profile photo, launcher icon. info() reads them from the raw theme.json (so a theme that fails the
contract still shows its slots); put() copies an image into <theme dir>/src/, rewrites that one
value in theme.json textually (the hand-made formatting survives), and loads the result to check
it, restoring the old text when the edit breaks a valid theme. No PIL here: the GUI calls this
without it."""
import json, os, re, shutil
from . import apk
from .manifest import load

SLOTS = {"home": "Home ground", "chat": "Chat ground", "profile": "Profile photo", "launcher": "Launcher icon"}
EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")
GROUND_KEY = {"home": "theme_background_image", "chat": "theme_chatroom_background_image"}


def source(raw, slot):
    """The slot's file as written in theme.json, or None (missing key, or an emblem cell)."""
    try:
        if slot in GROUND_KEY:
            return raw["grounds"][GROUND_KEY[slot]]
        r = raw["icons"][slot]
        return r.get("photo") or r.get("file")   # a cut-out on a plate is the slot's picture too
    except (KeyError, TypeError, AttributeError):
        return None


def checks(theme_dir):
    """(ok, error) of manifest.load. load assumes theme.json's shape, so a hand-broken file (a list
    where an object goes) raises TypeError or KeyError, not SystemExit: those count as refused too."""
    try:
        load(theme_dir)
        return True, None
    except SystemExit as e:
        return False, str(e)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as e:
        return False, "theme.json: malformed (%s: %s)" % (type(e).__name__, e)


def info(theme_dir):
    """The one-line report of the CLI: load result, apk path and the four slots. SystemExit when
    theme.json is missing or not JSON."""
    theme_dir = os.path.abspath(theme_dir)
    path = os.path.join(theme_dir, "theme.json")
    if not os.path.isfile(path):
        raise SystemExit("%s not found" % path)
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except ValueError as e:
        raise SystemExit("%s: %s" % (path, e))
    ok, error = checks(theme_dir)
    from . import form   # here: form imports this module
    try:
        name = form.app_id(theme_dir)   # a form's id, whatever the folder is called; else the folder's name
    except SystemExit:   # a broken form.json: info still answers
        name = os.path.basename(theme_dir)
    slots = {}
    for s, label in SLOTS.items():
        p = source(raw, s)
        f = os.path.normpath(os.path.join(theme_dir, p)) if isinstance(p, str) else None
        slots[s] = {"label": label, "file": f, "exists": bool(f) and os.path.isfile(f)}
    title = raw.get("title") if isinstance(raw, dict) else None
    version = raw.get("version") if isinstance(raw, dict) else None
    return {"ok": ok, "error": error, "dir": theme_dir, "name": name, "title": title,
            "package": raw.get("package") if isinstance(raw, dict) else None, "version": version,
            "apk": os.path.join(apk.DATA, "build", name, name + ".apk"), "slots": slots}


def same_bytes(a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return fa.read() == fb.read()


def into_src(theme_dir, image):
    """The name under src/ the image ends up with: copied there, reused when already there or
    identical, else suffixed _2, _3, ..."""
    src = os.path.join(theme_dir, "src")
    os.makedirs(src, exist_ok=True)
    image = os.path.abspath(image)
    if os.path.normcase(os.path.dirname(image)) == os.path.normcase(os.path.abspath(src)):
        return os.path.basename(image)
    stem, ext = os.path.splitext(os.path.basename(image))
    n = 1
    while True:
        name = stem + ext if n == 1 else "%s_%d%s" % (stem, n, ext)
        dest = os.path.join(src, name)
        if not os.path.exists(dest):
            shutil.copyfile(image, dest)
            return name
        if same_bytes(image, dest):
            return name
        n += 1


def put(theme_dir, slot, image):
    """Puts the image into the slot and returns info(); SystemExit with a plain message when the
    slot or image is wrong or the edit breaks a valid theme (theme.json is then as it was)."""
    theme_dir = os.path.abspath(theme_dir)
    if slot not in SLOTS:
        raise SystemExit("unknown slot '%s'; slots: %s" % (slot, ", ".join(SLOTS)))
    if not os.path.isfile(image):
        raise SystemExit("image %s not found" % image)
    if os.path.splitext(image)[1].lower() not in EXTS:
        raise SystemExit("image must be one of %s" % " ".join(EXTS))
    path = os.path.join(theme_dir, "theme.json")
    with open(path, encoding="utf-8", newline="") as f:
        old = f.read()
    if slot in GROUND_KEY:
        pat = r'("%s"\s*:\s*")[^"]*(")' % GROUND_KEY[slot]
    else:
        pat = r'"%s"\s*:\s*\{[^{}]*\}' % slot
    if len(re.findall(pat, old)) != 1:
        raise SystemExit("theme.json: cannot find the %s value to replace" % slot)
    name = into_src(theme_dir, image)
    val = "src/" + name
    if slot in GROUND_KEY:
        new = re.sub(pat, lambda m: m.group(1) + val + m.group(2), old)
    else:   # the old crop box was tuned to the old photo: dropped, so the new one centre-crops
        new = re.sub(pat, lambda m: '"%s": {"photo": "%s"}' % (slot, val), old)
    was_ok = checks(theme_dir)[0]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    # Refused only when the edit broke a valid theme: a theme already invalid (a fresh clone has no
    # src/, so every slot is missing) must stay fixable one slot at a time.
    ok, error = checks(theme_dir)
    if was_ok and not ok:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(old)
        raise SystemExit(error)
    return info(theme_dir)
