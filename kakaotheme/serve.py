"""The GUI's worker: `python -I -X utf8 -u kakaotheme/__main__.py serve`. One process that keeps Python,
Pillow, the fonts and the caches warm, and answers JSON lines on stdin with JSON lines on stdout, one
request at a time. The GUI (Worker.cs) is the only client; the theme rules stay in form.py.

Framing. The first line is {"op":"hello","v":1,"exts":[...],"image_keys":[...],"views":[...]}. A request is
{"id": n, "op": ..., ...}; its reply is {"id": n, "ok": true, "rev": r, "state": {...}, ...} or
{"id": n, "ok": false, "error": "..."}; an error never ends the worker (a line that is not a JSON object
gets one too, with id null). Stdin closing ends it. The replies go out on a private dup of the original
stdout and sys.stdout (and fd 1) point at stderr, so a stray print in a cutter cannot corrupt the stream.

The document. At most one theme is open, always as a working copy in data/work/<id>/ (form.json,
theme.json, src/, key.jks*): every edit is made there, and only save and save_as write the theme folder.
The state has dir (the saved folder, null for a theme never saved), work, id, dirty (the copy differs from
the saved folder: any edit sets it, a save clears it), handmade_source (the folder a hand-made theme was
converted from, until it is saved as a form) and form.state's own fields.
  create parent title   a new unsaved theme in data/work/_new_1/; `parent` is where its first save goes
  open dir              copies a theme in; a folder with only a theme.json is converted (form.import_theme)
                        and opens dirty
  set values            {key: json value}: all through form.set_value, then one compile and one save; any
                        bad one refuses the lot
  put key file | preset name
  resume work saved dirty handmade
                        a restarted worker takes the working copy on disk as the document again
  view view             {state, view, w, h, image: <view>.bmp in data/preview/<id>/, zones, roles,
                        launcher: the cut launcher PNG, ms, cache}
  save | save_as title  save writes the folder (a new theme's id is made from its title here); save_as
                        writes a new folder with a fresh id and leaves the original, as another app:
                        the converted package and signing are dropped
  quit
`rev` goes up with every edit. The cutters run into data/preview/<id>/ (never data/build/), and are
skipped when what they read is what they last cut from: the key is the theme's `bubble` or `icons` with
each palette name replaced by its colour and each file by its stat, so a changed colour or picture cuts
again. The build output it left in cut/ and icons/ is checked too (a clean, or a CLI preview, redoes it)."""
import contextlib, io, json, os, shutil, sys, time, traceback
from . import apk, form, icons, manifest, ninepatch
from . import preview as pv

THEMES = os.path.join(apk.DATA, "themes")
KEYSTORE = ("key.jks", "key.jks.pass")


def cache_key(theme, part):
    """What the cutter for theme[part] (bubble or icons) reads: the section, the colour of every palette
    name in it, the stat of every file in it.
    Deferred: DEFERRED.md "Cutter caches keyed by stat, not content\""""
    pal, names, files = theme["palette"], {}, []

    def walk(o):
        if isinstance(o, dict):
            o = list(o.values())
        if isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            if o in pal:
                names[o] = pal[o]
            elif os.path.isabs(o) and os.path.isfile(o):
                st = os.stat(o)
                files.append((o, st.st_mtime_ns, st.st_size))
    walk(theme[part])
    return json.dumps([theme[part], names, files], sort_keys=True)


def put_file(src, dst):
    """Copies src over dst unless dst is already the same bytes (its time stays)."""
    if os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src):
        with open(src, "rb") as a, open(dst, "rb") as b:
            if a.read() == b.read():
                return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def fresh(d):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d, exist_ok=True)


def title_of(f):
    t = f["title"] if isinstance(f["title"], dict) else {}
    return str(t.get("en") or t.get("ko") or "")


class Worker:
    def __init__(s):
        s.rev, s.done = 0, False
        s.work = s.saved = s.handmade = s.base = None
        s.themes, s.dirty, s.warns = THEMES, False, []
        s.made = {}   # cut or icons folder -> (key, time of its json) of what was last cut there

    # ---------------------------------------------------------------- the document
    def need(s):
        if not s.work:
            raise SystemExit("no theme is open")

    def overlay(s, st):
        """form.state `st` with the document's fields. The conversion's warnings stay while their picture is
        still not there."""
        f = st["form"]

        def still(w):
            if w["code"] == "no_keystore":   # until a build makes the key, and only while the app keeps its id
                return ("signing" in f or "package" in f) and not os.path.isfile(os.path.join(s.work, KEYSTORE[0]))
            return form.get(f, w["key"]) is None
        return dict(st, id=f["id"], dir=s.saved, work=s.work, dirty=s.dirty, handmade_source=s.handmade,
                    warnings=st["warnings"] + [w for w in s.warns if still(w)])

    def reply(s, st=None):
        if st is not None:
            s.base = st
        return {"rev": s.rev, "state": s.overlay(s.base)}

    def edit(s, st):
        s.rev += 1
        s.dirty = True
        return s.reply(st)

    def build_copy(s, work, make):
        """Runs make() to build a new working copy in `work` and returns its result. The open document is kept
        on any failure: a copy of the same name is moved aside meanwhile and put back, and a half-built one is
        removed. The caller assigns the document's fields only after this returns."""
        aside = None
        if s.work and os.path.normcase(os.path.abspath(s.work)) == os.path.normcase(os.path.abspath(work)):
            aside = work + ".old"
            shutil.rmtree(aside, ignore_errors=True)
            os.replace(work, aside)
        try:
            fresh(work)
            result = make()
        except BaseException:   # SystemExit is how a refusal is raised
            shutil.rmtree(work, ignore_errors=True)
            if aside:
                os.replace(aside, work)
            raise
        if aside:
            shutil.rmtree(aside, ignore_errors=True)
        s.made.clear()   # the cache key has no content hash: a new copy of the same path cuts again
        return result

    def op_create(s, req):
        title = str(req.get("title") or "").strip()
        work = os.path.join(form.WORK, "_new_1")   # the one unsaved theme: a save moves it to its id
        st = s.build_copy(work, lambda: form.save(work, form.new_form("new_1", title)))
        s.work, s.saved, s.handmade, s.warns, s.dirty = work, None, None, [], False
        s.themes = os.path.abspath(req.get("parent") or THEMES)
        s.rev += 1
        return s.reply(st)

    def op_open(s, req):
        d = os.path.abspath(req["dir"])
        has_form = os.path.isfile(os.path.join(d, "form.json"))
        if has_form:
            f = form.read(d)   # what cannot be read is refused before the old copy is touched
        elif os.path.isfile(os.path.join(d, "theme.json")):
            manifest.load(d, files=False)
        else:
            raise SystemExit("%s has neither form.json nor theme.json" % d)
        base = os.path.basename(d)
        name = base if form.ID_RE.match(base) and base not in form.JAVA_WORDS else form.slug(base)
        if has_form and form.valid_id(f["id"]):
            name = f["id"]   # the form's id is the app: a renamed or copied folder keeps it, and its key's alias
        work = os.path.join(form.WORK, name)
        handmade = None if has_form else d

        def make():
            if not has_form:
                return form.import_theme(d, work), form.state(work)
            warns = []
            if os.path.isdir(os.path.join(d, "src")):
                shutil.copytree(os.path.join(d, "src"), os.path.join(work, "src"))
            f["id"] = name   # unchanged, unless the form's own id was not valid: then the folder's name mends it
            sign = f.get("signing")
            if isinstance(sign, dict):   # an override names its keystore relative to the saved folder
                kept = form.carry_keystore(d, str(sign.get("keystore")), work)
                sign["keystore"] = "key.jks"
            else:
                kept = form.carry_keystore(d, "key.jks", work)
            if not kept and (sign or f.get("package")):   # a build would make a new key: the app could not update
                warns.append(form.keystore_warning(d))
            return warns, form.save(work, f)

        warns, st = s.build_copy(work, make)
        s.work, s.saved, s.handmade, s.warns = work, d, handmade, warns
        s.themes, s.dirty = os.path.dirname(d), handmade is not None
        s.rev += 1
        return s.reply(st)

    def op_resume(s, req):
        """For a restarted worker: takes a working copy that is already on disk (every edit was saved there)
        as the document again. The GUI sends back what the last state said: saved, dirty, handmade."""
        work = os.path.abspath(req["work"])
        if os.path.dirname(work) != os.path.abspath(form.WORK):
            raise SystemExit("%s is not a working copy" % work)
        st = form.state(work)
        saved = req.get("saved")
        s.work, s.saved, s.handmade, s.warns = work, saved or None, req.get("handmade") or None, []
        s.themes = os.path.dirname(saved) if saved else THEMES
        s.dirty = bool(req.get("dirty"))
        s.made.clear()
        s.rev += 1
        return s.reply(st)

    def op_set(s, req):
        s.need()
        values = req["values"]
        if not isinstance(values, dict):
            raise SystemExit("values must be an object {key: value}")
        f = form.read(s.work)
        for k, v in values.items():
            form.set_value(f, k, v)
        return s.edit(form.save(s.work, f))

    def op_put(s, req):
        s.need()
        return s.edit(form.put_image(s.work, req["key"], req["file"]))

    def op_preset(s, req):
        s.need()
        st = form.preset(s.work, req["name"])
        if any(e["code"] == "no_home" for e in st["errors"]):   # nothing was changed: only the answer
            return {"rev": s.rev, "state": s.overlay(st)}
        return s.edit(st)

    def publish(s, f, dest):
        """Writes the working copy to the theme folder dest; the copy is renamed to the theme's id."""
        form.save(s.work, f)
        os.makedirs(dest, exist_ok=True)
        for n in ("form.json", "theme.json") + KEYSTORE:
            p = os.path.join(s.work, n)
            if os.path.isfile(p) and (n in ("form.json", "theme.json") or not os.path.isfile(os.path.join(dest, n))):
                put_file(p, os.path.join(dest, n))   # a keystore only when the folder has none: a build made it
        for root, _, names in os.walk(os.path.join(s.work, "src")):
            for n in names:   # copied, never deleted: a picture that was replaced stays behind (FUTURE_WORK)
                put_file(os.path.join(root, n), os.path.join(dest, os.path.relpath(os.path.join(root, n), s.work)))
        s.saved, s.dirty, s.handmade = dest, False, None
        s.themes = os.path.dirname(dest)
        name = f["id"]
        if os.path.basename(s.work) != name:   # the build and the preview are named by the copy: keep it the id
            new = os.path.join(form.WORK, name)
            try:
                shutil.rmtree(new, ignore_errors=True)
                os.replace(s.work, new)
                s.work = new
            except OSError:   # a locked file: the copy keeps its name, compile takes the id from the form
                pass
        return s.reply(form.state(s.work))

    def new_id(s, f, parent):
        """f is a different app from now on: its id is made from its title and the old key is of no use."""
        f["id"] = form.slug(title_of(f), parent)
        for n in KEYSTORE:
            if os.path.isfile(os.path.join(s.work, n)):
                os.remove(os.path.join(s.work, n))

    def op_save(s, req):
        s.need()
        f = form.read(s.work)
        if s.saved is None:
            s.new_id(f, s.themes)
            return s.publish(f, os.path.join(s.themes, f["id"]))
        return s.publish(f, s.saved)

    def op_save_as(s, req):
        s.need()
        title = str(req.get("title") or "").strip()
        parent = os.path.abspath(req.get("parent") or s.themes)
        f = form.read(s.work)
        if title:   # the new title replaces both languages: the other one named the old theme
            ko = bool(form.HANGUL_RE.search(title))
            f["title"] = {"ko": title if ko else "", "en": "" if ko else title}
        s.new_id(f, parent)
        f.pop("package", None)
        f.pop("signing", None)
        s.rev += 1
        return s.publish(f, os.path.join(parent, f["id"]))

    # ---------------------------------------------------------------- the picture
    def cut(s, theme, out, part, run, marker):
        """Runs a cutter into out/<part> unless it is what is there; "hit" or "miss"."""
        d, key = os.path.join(out, part), cache_key(theme, "bubble" if part == "cut" else "icons")
        mark = os.path.join(d, marker)
        when = os.stat(mark).st_mtime_ns if os.path.isfile(mark) else None
        if when is not None and s.made.get(d) == (key, when):
            return "hit"
        with contextlib.redirect_stdout(io.StringIO()):
            run(theme, d)
        s.made[d] = (key, os.stat(mark).st_mtime_ns)
        return "miss"

    def op_view(s, req):
        s.need()
        t0 = time.perf_counter()
        theme = manifest.load(s.work)
        theme["name"] = form.app_id(s.work)   # the app, not the copy's folder
        out = os.path.join(apk.DATA, "preview", theme["name"])
        cache = {"cut": s.cut(theme, out, "cut", ninepatch.run, "cut.json"),
                 "icons": s.cut(theme, out, "icons", icons.run, "icons.json")}
        im, meta = pv.render_one(pv.Preview(theme, out), req["view"])
        path = os.path.join(out, req["view"] + ".bmp")   # the GUI loads it before its next request
        im.save(path, "BMP")
        launcher = os.path.join(out, "icons", "icon.png")
        return dict(s.reply(), view=meta["view"], w=meta["w"], h=meta["h"], image=path, zones=meta["zones"],
                    roles=meta["roles"], launcher=launcher if os.path.isfile(launcher) else None,
                    ms=round((time.perf_counter() - t0) * 1000), cache=cache)

    def op_quit(s, req):
        s.done = True
        return {}

    def handle(s, req):
        fn = getattr(s, "op_" + req["op"], None) if isinstance(req.get("op"), str) else None
        if fn is None:
            raise SystemExit("unknown op %r" % (req.get("op"),))
        return fn(req)


def run():
    out = os.fdopen(os.dup(1), "wb", buffering=0)   # ours alone: the GUI reads this pipe
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    for size in range(13, 41):   # the fonts, loaded before the first view needs them
        pv.font(size)
        pv.font(size, True)

    def send(obj):
        out.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))

    w = Worker()
    send({"op": "hello", "v": 1, "exts": list(form.EXTS), "image_keys": list(form.IMAGE_KEYS), "views": list(pv.VIEWS)})
    try:
        for raw in sys.stdin.buffer:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            rid = None
            try:
                req = json.loads(line)
                if not isinstance(req, dict):
                    raise ValueError("a request is a JSON object")
                rid = req.get("id")
                reply = dict(w.handle(req), ok=True)
            except SystemExit as e:   # the verbs' way of refusing: a plain message
                reply = {"ok": False, "error": e.code if isinstance(e.code, str) else "exit %s" % e.code, "rev": w.rev}
            except Exception as e:
                traceback.print_exc()
                reply = {"ok": False, "error": "%s: %s" % (type(e).__name__, e), "rev": w.rev}
            send(dict(reply, id=rid))
            if w.done:
                break
    except BrokenPipeError:   # the GUI is gone
        pass
