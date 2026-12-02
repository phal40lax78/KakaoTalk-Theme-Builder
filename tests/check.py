"""The repo's checks, headless: python -I tests/check.py [step ...] (TESTING.md "Running the checks").
Runs the steps named, in order, from the repo root whatever the current folder, and stops at the
first that fails; the exit code is that step's count of failures, 0 when all pass. No step named
is `quick`.
  compile  every .py in kakaotheme/, tools/ and tests/ compiles (Tier 0)
  themes   every themes/<name>/theme.json loads and checks against the contract (Tier 0)
  slots    the info/slot commands on a throwaway theme in data/test/slots/ (Tier 0, no Pillow)
  form     the novice form's verbs and the engine behind them on a throwaway theme in data/test/form/:
           compile to the contract's colours, set/put/preset, errors and warnings, the drawn and the
           fitted bubble cut to 9-patches, a theme with two tab icons and no launcher staged; ids made
           from titles, the package and signing overrides, a hand-made theme turned into a form, the
           install exit codes on canned adb output, build --progress (Tier 0, needs Pillow and numpy)
  preview  the preview's speed-ups are bit-identical to the code they replaced (erode, draw_pane, the
           ground cache, form.save compiling once) and every view's zones.json is well formed and
           complete: all picture slots and colour roles, the centre pixel of every flat zone, the pan
           and states, on the sample theme and on one with pictures (Tier 0, needs Pillow and numpy)
  serve    the GUI's worker (`serve`) as a client sees it, on copies under data/test/serve/: hello, create,
           save (the id made from the title), set, put, preset, view (a 720x1440 BMP, the cutters cached),
           a bad line, a hand-made theme (a clone of anomaly) converted to a form and saved over and as a
           new theme, and a warm worker's frames equal a fresh one's (Tier 0, needs Pillow and numpy)
  gui      the Loc audit (every key the code names is in Loc.cs, every key in it is named), dotnet build
           of gui/ThemeBuilder/ThemeBuilder.csproj, then `ThemeBuilder.exe --selftest` on a copy of
           themes/sample in data/test/gui/: hit testing, the worker's hello, a frame per view, an edit
           that changes the picture, prefetch of the other views after it, merged edits, a killed worker that resumes, put good and bad (Tier 0, needs
           the .NET SDK; no window opens)
  quick    compile, themes, slots, form, preview, serve, gui: what CI runs (Tier 0)
  build    builds every theme's APK into data/build/<name>/, installing nothing (Tier 1: the
           Android SDK and the JDK in data/tools/, ask first)
  bundle   the Play bundle of a copy of themes/sample in data/test/bundle/ (its build under data/build/
           is removed after), read back with bundletool (fetched into data/tools/ on first use) and aapt:
           target SDK 36, validate, the universal APK's resource names equal the plain APK's, a plain
           build still targets 33 and --target-sdk 34 says 34, 35 refused (Tier 1, ask first)"""
import contextlib, glob, io, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)   # -I drops the cwd and the script's folder; the package lives at the root


def themes():
    return sorted(d for d in glob.glob(os.path.join(ROOT, "themes", "*")) if os.path.isfile(os.path.join(d, "theme.json")))


def copy_sample(dest):
    """themes/sample copied to dest under the id of dest's name: a copy keeps its form's id, and the sample's
    own (sample) would share data/work/, data/preview/ and data/build/ with a real copy of it."""
    import shutil
    shutil.copytree(os.path.join(ROOT, "themes", "sample"), dest)
    p = os.path.join(dest, "form.json")
    with open(p, encoding="utf-8") as f:
        fm = json.load(f)
    fm["id"] = os.path.basename(dest)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(fm, f, indent=1, ensure_ascii=False)


def step_compile():
    bad = 0
    for d in ("kakaotheme", "tools", "tests"):
        for f in sorted(glob.glob(os.path.join(ROOT, d, "*.py"))):
            try:   # compile() writes no .pyc, so the check leaves nothing behind
                with open(f, "rb") as src:
                    compile(src.read(), f, "exec")
            except (SyntaxError, ValueError) as e:   # ValueError: a null byte in the source
                print("FAIL compile %s\n  %s" % (os.path.relpath(f, ROOT), e))
                bad += 1
    return bad


def step_themes():
    from kakaotheme.manifest import load
    bad = 0
    found = themes()
    if not found:
        print("FAIL themes: no themes/<name>/theme.json")
        return 1
    for d in found:
        # private art is absent from a public checkout; a form theme can have no pictures at all
        art = os.path.isdir(os.path.join(d, "src")) or os.path.isfile(os.path.join(d, "form.json"))
        try:
            load(d, files=art)
            print("ok   theme %s%s" % (os.path.basename(d), "" if art else " (no src/: source files not checked)"))
        except SystemExit as e:
            print("FAIL theme %s\n  %s" % (os.path.basename(d), e))
            bad += 1
    return bad


def step_build():
    bad = 0
    main = os.path.join(ROOT, "kakaotheme", "__main__.py")
    for d in themes():
        r = subprocess.run([sys.executable, "-I", main, "build", d, "--no-install"])
        if r.returncode:
            print("FAIL build %s (exit %d)" % (os.path.basename(d), r.returncode))
            bad += 1
    return bad


def step_bundle():
    """The Play bundle of a copy of the sample, read back with bundletool and aapt: the target SDK, the
    universal APK's resource names against the plain APK's, and --target-sdk below Play's floor refused."""
    import re, shutil, zipfile
    from kakaotheme import apk, contract
    main = os.path.join(ROOT, "kakaotheme", "__main__.py")
    base = os.path.join(ROOT, "data", "test", "bundle")
    shutil.rmtree(base, ignore_errors=True)
    copy = os.path.join(base, "bsample")
    copy_sample(copy)
    for n in ("key.jks", "key.jks.pass"):   # the sample's own key, if it has built here, has the sample's alias
        if os.path.isfile(os.path.join(copy, n)):
            os.remove(os.path.join(copy, n))
    java = os.path.join(apk.jdk(), "bin", "java.exe")
    build = os.path.join(apk.DATA, "build", "bsample")
    aab, plain = os.path.join(build, "bsample.aab"), os.path.join(build, "bsample.apk")
    bad = 0

    def check(what, ok):
        nonlocal bad
        print("%s %s" % ("ok  " if ok else "FAIL", what))
        bad += not ok

    def cli(*args):
        return subprocess.run([sys.executable, "-I", main, *args], capture_output=True, text=True).returncode

    def bt(*args):
        r = subprocess.run([java, "-jar", apk.bundletool(), *args], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def names(path):   # resource names only: ids differ between a bundle's APK and a plain one
        r = subprocess.run([os.path.join(apk.BT, "aapt.exe"), "dump", "resources", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return set(re.findall(r"spec resource 0x[0-9a-f]+ [\w.]+:(\w+/\w+):", r.stdout))

    def badging(path):
        r = subprocess.run([os.path.join(apk.BT, "aapt.exe"), "dump", "badging", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.stdout

    try:
        check("bundle: --target-sdk below Play's floor is refused", cli("bundle", copy, "--target-sdk", str(contract.PLAY_TARGET_SDK - 1)) != 0)
        check("bundle: --target-sdk with no number stops", cli("bundle", copy, "--target-sdk") != 0)
        check("bundle: builds", cli("bundle", copy) == 0 and os.path.isfile(aab))
        if not os.path.isfile(aab):
            return bad
        code, manifest = bt("dump", "manifest", "--bundle=" + aab)
        check("bundle: manifest targets %d and has the package" % contract.PLAY_TARGET_SDK,
              code == 0 and 'android:targetSdkVersion="%d"' % contract.PLAY_TARGET_SDK in manifest and 'package="talk.theme.bsample"' in manifest)
        check("bundle: bundletool validate", bt("validate", "--bundle=" + aab)[0] == 0)
        from kakaotheme.manifest import load
        sign = load(copy)["signing"]
        apks = os.path.join(base, "universal.apks")
        code, _ = bt("build-apks", "--bundle=" + aab, "--output=" + apks, "--mode=universal", "--ks=" + sign["keystore"],
                     "--ks-pass=file:" + sign["keystore"] + ".pass", "--ks-key-alias=" + sign["alias"])
        check("bundle: bundletool build-apks universal", code == 0 and os.path.isfile(apks))
        universal = os.path.join(base, "universal")
        if os.path.isfile(apks):
            with zipfile.ZipFile(apks) as z:
                z.extract("universal.apk", universal)
        check("build: plain build", cli("build", copy, "--no-install") == 0 and os.path.isfile(plain))
        uni = os.path.join(universal, "universal.apk")
        if os.path.isfile(plain) and os.path.isfile(uni):
            a, b = names(uni) - {"xml/splits0"}, names(plain)   # splits0: the one resource bundletool adds
            check("bundle: universal APK has the plain APK's resource names (%d, bundletool's xml/splits0 aside)" % len(b), bool(b) and a == b)
            check("build: manifest still targets %d" % contract.TARGET_SDK, "targetSdkVersion:'%d'" % contract.TARGET_SDK in badging(plain))
            check("build: --target-sdk 34 says 34", cli("build", copy, "--no-install", "--target-sdk", "34") == 0
                  and "targetSdkVersion:'34'" in badging(plain))
        else:
            check("bundle: universal and plain APKs both made", False)
    finally:
        shutil.rmtree(build, ignore_errors=True)
    return bad


def step_slots():
    import json, re, shutil
    main = os.path.join(ROOT, "kakaotheme", "__main__.py")
    base = os.path.join(ROOT, "data", "test", "slots")
    shutil.rmtree(base, ignore_errors=True)   # runtime files live under data/, never in %TEMP%
    d = os.path.join(base, "anomaly")
    os.makedirs(os.path.join(d, "src"))
    orig_path = os.path.join(ROOT, "themes", "anomaly", "theme.json")
    shutil.copyfile(orig_path, os.path.join(d, "theme.json"))
    with open(orig_path, encoding="utf-8", newline="") as f:
        orig = f.read()
    t = json.loads(orig)
    refs = [t["bubble"]["file"]] + list(t["icons"].get("sheets", {}).values()) + [v for k, v in t["grounds"].items() if k != "anchor"]
    refs += [t["icons"][k]["photo"] for k in ("profile", "launcher") if "photo" in t["icons"][k]]
    refs += t["icons"]["passcode"].get("files", []) + t["icons"]["tabs"].get("files", [])
    refs += [t["icons"][k]["file"] for k in ("profile", "add_friend", "keypad_back") if "file" in t["icons"].get(k, {})]
    for r in refs:   # manifest.load only checks that the files are there
        p = os.path.join(d, r)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b"old")
    outside = os.path.join(base, "outside")
    os.makedirs(outside)
    bad = 0

    def run(*a):
        return subprocess.run([sys.executable, "-I", main] + list(a), capture_output=True, text=True, encoding="utf-8")

    def text():
        with open(os.path.join(d, "theme.json"), encoding="utf-8", newline="") as f:
            return f.read()

    def check(what, cond):
        nonlocal bad
        if not cond:
            print("FAIL slots " + what)
            bad += 1

    def img(name, data):
        p = os.path.join(outside, name)
        with open(p, "wb") as f:
            f.write(data)
        return p

    r = run("info", d)
    j = json.loads(r.stdout) if r.returncode == 0 else {}
    check("info ok", j.get("ok") is True and list(j.get("slots", {})) == ["home", "chat", "profile", "launcher"])
    check("info slots exist", all(s["exists"] for s in j.get("slots", {}).values()))
    new = img("new.png", b"new")
    r = run("slot", d, "home", new)
    check("slot home exit", r.returncode == 0)
    check("slot home copied", os.path.isfile(os.path.join(d, "src", "new.png")))
    a, b = orig.splitlines(), text().splitlines()
    diff = [x for x, y in zip(a, b) if x != y]
    check("slot home touches one line", len(a) == len(b) and len(diff) == 1 and "theme_background_image" in diff[0] and "src/new.png" in text())
    r = run("slot", d, "profile", new)
    m = re.search(r'"profile"\s*:\s*(\{[^{}]*\})', text())
    check("slot profile photo only", r.returncode == 0 and m and json.loads(m.group(1)) == {"photo": "src/new.png"})
    clash = img("orb1_b.png", b"different")
    r = run("slot", d, "launcher", clash)
    check("slot launcher _2 suffix", r.returncode == 0 and os.path.isfile(os.path.join(d, "src", "orb1_b_2.png")) and "src/orb1_b_2.png" in text())
    before = text()
    r = run("slot", d, "nope", new)
    check("bad slot refused", r.returncode != 0 and text() == before)
    r = run("slot", d, "home", img("notes.txt", b"x"))
    check("non-image refused", r.returncode != 0 and text() == before)
    os.remove(os.path.join(d, t["grounds"]["theme_chatroom_background_image"]))   # an invalid theme...
    r = run("slot", d, "home", img("fix.png", b"fix"))
    j = json.loads(r.stdout) if r.returncode == 0 else {}
    check("invalid theme still fixable", j.get("ok") is False and "src/fix.png" in text())
    with open(os.path.join(d, "theme.json"), "w", encoding="utf-8") as f:
        f.write("[]")   # valid JSON, wrong shape
    r = run("info", d)
    j = json.loads(r.stdout) if r.returncode == 0 else {}
    check("malformed theme reported", j.get("ok") is False and list(j.get("slots", {})) == ["home", "chat", "profile", "launcher"])
    return bad


def step_form():
    import datetime, json, shutil, time
    import numpy as np
    from PIL import Image, ImageDraw
    from kakaotheme import __main__ as app, apk, contract, form, icons, ninepatch, preview, resources
    from kakaotheme.ground import ground
    from kakaotheme.manifest import load
    main = os.path.join(ROOT, "kakaotheme", "__main__.py")
    base = os.path.join(ROOT, "data", "test", "form")
    shutil.rmtree(base, ignore_errors=True)   # runtime files live under data/, never in %TEMP%
    src = os.path.join(base, "in")
    os.makedirs(src)
    bad = 0

    def check(what, cond):
        nonlocal bad
        if not cond:
            print("FAIL form " + what)
            bad += 1

    def png(name, w, h, draw):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw(ImageDraw.Draw(im))
        p = os.path.join(src, name)
        im.save(p)
        return p

    bub = png("bubble.png", 200, 140, lambda d: d.rounded_rectangle([10, 10, 189, 129], 30, fill=(120, 160, 250, 255),
                                                                    outline=(40, 60, 120, 255), width=4))
    emb = png("emblem.png", 300, 300, lambda d: d.ellipse([40, 60, 260, 250], fill=(200, 80, 60, 255)))
    tiny = png("tiny.png", 64, 64, lambda d: d.ellipse([4, 4, 60, 60], fill=(10, 200, 90, 255)))
    wide = os.path.join(src, "wide.png")   # warm and saturated: the accent has something to find
    Image.fromarray(np.dstack([np.tile(np.linspace(180, 250, 400), (800, 1)), np.full((800, 400), 140.0),
                               np.full((800, 400), 90.0)]).astype(np.uint8)).save(wide)
    narrow = os.path.join(src, "narrow.png")
    Image.new("RGB", (100, 400), (30, 40, 90)).save(narrow)

    def cli(*a):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", main, "form"] + list(a), capture_output=True,
                           text=True, encoding="utf-8")
        return r.returncode, (json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else r.stderr)

    def cut_to(d, out):
        with contextlib.redirect_stdout(io.StringIO()):   # the cutters print what they made
            ninepatch.run(load(d), os.path.join(out, "cut"))

    def nine_ok(cutdir):
        """Each .9.png: a 1 px border of opaque black marks only, a mark on every side, clear corners."""
        ok = True
        for n in contract.BUBBLE_FILES:
            a = np.array(Image.open(os.path.join(cutdir, n + ".9.png")).convert("RGBA"))
            edge = [a[0, 1:-1], a[1:-1, 0], a[1:-1, -1], a[-1, 1:-1]]
            ok &= all(((e[:, 3] == 0) | ((e[:, :3] == 0).all(1) & (e[:, 3] == 255))).all() and (e[:, 3] == 255).any() for e in edge)
            ok &= not (a[0, 0, 3] or a[0, -1, 3] or a[-1, 0, 3] or a[-1, -1, 3])
        return bool(ok)

    rc, st = cli("new", os.path.join(base, "themes"), "t1", "Test")
    check("new ok", rc == 0 and st["ok"] and st["form"]["title"] == {"ko": "", "en": "Test"})
    d = st["dir"]
    check("new twice refused", cli("new", os.path.join(base, "themes"), "t1")[0] == 1)
    check("bad id refused", cli("new", os.path.join(base, "themes"), "Bad-Id")[0] == 1)
    check("java keyword id refused (it is a package segment)", cli("new", os.path.join(base, "themes"), "default")[0] == 1)
    one = os.path.join(src, "one.png")   # one orange with a little blue: the commonest colour is also the most saturated
    im = Image.new("RGB", (400, 800), (200, 120, 30))
    im.paste((30, 60, 200), (0, 0, 40, 40))
    im.save(one)
    rc, st = cli("new", os.path.join(base, "themes"), "t2", "One")
    cli("put", st["dir"], "home", one)
    rc, st = cli("preset", st["dir"], "from_home")
    col = st["form"]["colors"]
    check("from_home accent stands off the bg", rc == 0 and col["accent"] != col["bg"]
          and form.contrast(form.to_rgb(col["accent"]), form.to_rgb(col["bg"])) >= 3
          and not [x for x in st["warnings"] if x["code"] == "low_contrast"])

    def theme():
        with open(os.path.join(d, "theme.json"), encoding="utf-8") as f:
            return json.load(f)
    # -- a new theme is KakaoTalk's own light theme: every key its exact colour, no warning, no error
    def resolved(th):   # contract key -> "#AARRGGBB" through the palette
        out = {}
        for k_ in contract.COLOR_KEYS:
            h = th["palette"][th["colors"][k_]][1:]
            out[k_] = "#" + (h if len(h) == 8 else "FF" + h)
        return out
    want_keys = {k_: "#" + (v[1:] if len(v) == 9 else "FF" + v[1:]) for k_, v in form.KAKAO_KEYS.items()}
    s0 = form.state(d)
    check("new form compiles with no error and no warning (the yellow accent on white is Kakao's own)",
          s0["ok"] and not s0["errors"] and not s0["warnings"])
    check("new form: every colour key is KakaoTalk's exact value", resolved(theme()) == want_keys)
    check("new form: a drawn bubble, round, with a tail, border = fill", s0["form"]["bubble"]["style"] == "drawn"
          and s0["form"]["bubble"]["round"] == form.KAKAO_ROUND == 1.0 and s0["form"]["bubble"]["tail"] is True
          and s0["form"]["bubble"]["me_border"] == s0["form"]["bubble"]["me_fill"]
          and s0["form"]["bubble"]["you_border"] == s0["form"]["bubble"]["you_fill"])
    cli("set", d, "colors.accent", '"#112233"')
    got = resolved(theme())
    check("changing a role recolours all its keys and only those",
          all(got[k_] == "#FF112233" for k_, r_ in form.ROLE_OF.items() if r_ == "accent")
          and all(got[k_] == want_keys[k_] for k_, r_ in form.ROLE_OF.items() if r_ != "accent")
          and theme()["colors"]["theme_title_color"] == "text@title_color"
          and theme()["colors"]["theme_section_title_color"] == "accent")
    cli("set", d, "colors.accent", '"#FEE500"')
    check("setting the role back to Kakao's colour gives the exact keys again", resolved(theme()) == want_keys)
    kp = form.new(os.path.join(base, "themes"), "kprev", "Kprev")["dir"]
    try:
        zr = form.preview(kp)   # a new form's zones name the form's roles, never a palette entry such as accent@title_color
        roles = set()
        for v_ in preview.VIEWS:
            with open(os.path.join(apk.DATA, "preview", "kprev", v_ + ".zones.json"), encoding="utf-8") as fh:
                roles |= {z["role"] for z in json.load(fh)["zones"] if z["role"]}
        check("a new form's preview zones carry roles without @", zr["ok"] and roles and not any("@" in r_ for r_ in roles))
    finally:
        shutil.rmtree(os.path.join(apk.DATA, "preview", "kprev"), ignore_errors=True)
    cli("preset", d, "light")   # the checks below read the light preset's roles, not Kakao's exact keys
    t = theme()
    c = t["colors"]
    check("colours cover the contract", list(c) == list(contract.COLOR_KEYS))
    check("colour roles", c["theme_title_color"] == "text" and c["theme_passcode_pattern_line_color"] == "accent"
          and c["theme_chatroom_background_color"] == "chat_bg" and c["theme_body_cell_color"] == "bg"
          and c["theme_navigationbar_background_color"] == "bg")
    check("palette", t["palette"]["accent"] == "#3D7BF7" and t["palette"]["clear"] == "#00F7F8FA")
    check("theme loads", bool(load(d)))
    check("title falls back to en", t["title"] == {"": "Test"} and t["package"] == "talk.theme.t1")

    rc, st = cli("set", d, "colors.accent", '"#aabbcc"')
    check("set colour upper-case", rc == 0 and st["form"]["colors"]["accent"] == "#AABBCC" and theme()["palette"]["accent"] == "#AABBCC")
    rc, st = cli("set", d, "colors.text", '"#12"')
    check("bad colour reported", rc == 0 and not st["ok"] and [e["code"] for e in st["errors"]] == ["color_format"]
          and st["errors"][0]["key"] == "colors.text")
    check("bad colour still compiles", bool(load(d)))
    rc, st = cli("set", d, "colors.text", '"#F7F8FA"')
    w = [x for x in st["warnings"] if x["code"] == "low_contrast"]
    check("low contrast warns", rc == 0 and st["ok"] and w and w[0]["key"] == "colors.text" and w[0]["with"] == "colors.bg"
          and w[0]["ratio"] < 3)
    check("unknown key refused", cli("set", d, "nope", "1")[0] == 1 and cli("set", d, "id", '"x"')[0] == 1)
    check("picture needs put", cli("set", d, "home", '"src/x.png"')[0] == 1 and cli("set", d, "tabs.friends", '"src/x.png"')[0] == 1)
    check("ranges", cli("set", d, "anchor", "7")[1]["form"]["anchor"] == 1
          and cli("set", d, "bubble.size", "0.1")[1]["form"]["bubble"]["size"] == 0.6
          and cli("set", d, "bubble.x", "[0.9, 0.2]")[1]["form"]["bubble"]["x"] == [0.2, 0.9])
    cli("set", d, "anchor", "0.5")
    cli("set", d, "bubble.size", "1")
    rc, st = cli("set", d, "title.ko", '"테스트"')
    check("title ko", st["form"]["title"]["ko"] == "테스트" and theme()["title"] == {"": "Test", "ko": "테스트"})
    cli("set", d, "title.ko", '""')
    rc, st = cli("set", d, "title.en", '"  "')
    check("empty title is an error", [e["code"] for e in st["errors"]] == ["title_empty"])
    cli("set", d, "title.en", '"Test"')
    rc, st = cli("preset", d, "dark")
    check("preset dark", st["form"]["colors"]["bg"] == "#15171C" and st["form"]["bubble"]["me_fill"] == "#2F4A7A"
          and st["ok"] and not st["warnings"])
    rc, st = cli("preset", d, "from_home")
    check("from_home needs a home", rc == 0 and [e["code"] for e in st["errors"]] == ["no_home"]
          and st["form"]["colors"]["bg"] == "#15171C")
    rc, st = cli("put", d, "home", wide)
    check("put home", rc == 0 and st["form"]["home"] == "src/wide.png" and st["files"]["home"]["exists"] and not st["warnings"])
    t = theme()
    check("home: cells clear, ground shipped", t["colors"]["theme_body_cell_color"] == "clear"
          and t["palette"]["clear"] == "#0015171C" and t["grounds"] == {"theme_background_image": "src/wide.png", "anchor": 0.5})
    rc, st = cli("preset", d, "from_home")
    check("from_home reads", rc == 0 and st["ok"] and st["form"]["colors"]["bg"] != "#15171C"
          and not [x for x in st["warnings"] if x["code"] == "low_contrast"])
    cli("put", d, "chat", narrow)
    rc, st = cli("put", d, "keypad_back", tiny)
    check("narrow and small warned", {x["code"] for x in st["warnings"]} >= {"narrow_image", "small_image"})
    check("put same bytes reuses", cli("put", d, "home", wide)[1]["form"]["home"] == "src/wide.png")
    check("non-image refused", cli("put", d, "home", os.path.join(d, "form.json"))[0] == 1 and cli("put", d, "nope", wide)[0] == 1)
    os.remove(os.path.join(d, "src", "narrow.png"))
    rc, st = cli("state", d)
    check("gone picture", [e["code"] for e in st["errors"]] == ["file_missing"] and not st["files"]["chat"]["exists"])
    cli("set", d, "chat", "null")
    rc, st = cli("put", d, "bubble.file", bub)
    b = st["form"]["bubble"]
    check("put bubble sets image style and bands", rc == 0 and b["style"] == "image" and b["file"] == "src/bubble.png"
          and 0 <= b["x"][0] < b["x"][1] <= 1 and 0 <= b["y"][0] < b["y"][1] <= 1 and len(b["pad"]) == 4
          and b["x"] != [0.4, 0.6])

    out = os.path.join(base, "build", "t1")
    cut = os.path.join(out, "cut")
    cut_to(d, out)
    meta = json.load(open(os.path.join(cut, "cut.json")))
    check("fit bubble cut", nine_ok(cut) and list(meta) == list(contract.BUBBLE_FILES)
          and Image.open(os.path.join(cut, contract.BUBBLE_FILES[0] + ".png")).height == 112)
    cli("set", d, "bubble.size", "0.5")   # clamped to 0.6
    cut_to(d, out)
    check("bubble size scales", Image.open(os.path.join(cut, contract.BUBBLE_FILES[0] + ".png")).height == 67)
    cli("set", d, "bubble.style", '"drawn"')
    cli("preset", d, "dark")
    for rnd, tail in ((0.5, True), (0, False), (1, True)):
        cli("set", d, "bubble.round", str(rnd))
        cli("set", d, "bubble.tail", "true" if tail else "false")
        cut_to(d, out)
        meta = json.load(open(os.path.join(cut, "cut.json")))
        m1, m2 = meta[contract.BUBBLE_FILES[0]], meta[contract.BUBBLE_FILES[1]]
        y1 = meta[contract.BUBBLE_FILES[2]]
        check("drawn bubble cut round=%s tail=%s" % (rnd, tail), nine_ok(cut) and m1["pad"]["b"] == m2["pad"]["b"] == 21
              and m1["pad"]["r"] == m2["pad"]["r"] == y1["pad"]["l"] == (38 if tail else 30) and y1["pad"]["r"] == 30
              and m1["size"] == m2["size"] == y1["size"] == [128 if tail else 120, 100])
    cli("set", d, "bubble.tail", "true")
    cut_to(d, out)
    me, you = [np.array(Image.open(os.path.join(cut, contract.BUBBLE_FILES[i] + ".png"))) for i in (0, 2)]
    check("drawn bubble: fill, border, tail at the top outer corner", tuple(me[50, 60]) == (0x2F, 0x4A, 0x7A, 255)
          and abs(me[50, 2, :3].astype(int) - (0x4A, 0x6B, 0xA6)).max() < 8 and me[4, 125, 3] > 0 and me[4, 2, 3] == 0
          and me[-1, 125, 3] == 0 and you[4, 2, 3] > 0 and you[4, 125, 3] == 0 and you[-1, 2, 3] == 0)

    # two tab icons, no launcher, nothing else: only those are shipped and the launcher is drawn
    cli("put", d, "tabs.friends", emb)
    cli("put", d, "tabs.call", emb)
    t = theme()
    check("tab files", t["icons"]["tabs"]["files"] == ["src/emblem.png"] + [None] * 4 + ["src/emblem.png", None, None]
          and t["icons"]["launcher"] == {"drawn": {"plate": "accent", "ink": "on_accent"}} and "add_friend" not in t["icons"])
    icons_dir = os.path.join(out, "icons")
    with contextlib.redirect_stdout(io.StringIO()):
        icons.run(load(d), icons_dir)
    names = sorted(f[:-4] for f in os.listdir(icons_dir) if f.endswith(".png"))
    tabs = ["theme_maintab_ico_%s_%s" % (n, s) for n in ("friends", "call")
            for s in ("image", "image_tablet", "focused_image", "focused_image_tablet")]
    check("icons: two tabs, a launcher, the chevrons, the keypad key",
          names == sorted(tabs + ["icon", "thma11y_list_ico_arrowright", "thma11y_list_ico_arrowup",
                                  "thma11y_passlock_keypad_back_button_icon"]))
    check("launcher drawn", Image.open(os.path.join(icons_dir, "icon.png")).size == (144, 144))
    small = Image.new("RGBA", (144, 144), (0, 0, 0, 0))
    small.paste((10, 90, 250, 255), (40, 40, 104, 104))
    full = Image.new("RGBA", (144, 144), (10, 90, 250, 255))
    check("a launcher photo's clear margin is pinned", icons.pin_box(small).getchannel("A").getbbox() == (0, 0, 144, 144)
          and small.getpixel((72, 72)) == (10, 90, 250, 255) and small.getpixel((72, 2))[3] == 0
          and icons.pin_box(full.copy()).tobytes() == full.tobytes())
    cli("set", d, "keypad_back", "null")
    with contextlib.redirect_stdout(io.StringIO()):
        icons.run(load(d), icons_dir)
    check("a dropped icon is not left behind", not os.path.exists(os.path.join(icons_dir, "thma11y_passlock_keypad_back_button_icon.png")))
    stage = os.path.join(out, "stage")
    cli("set", d, "version", '"1 & \\"b\\" <2>"')
    resources.stage(load(d), out, stage)
    with open(os.path.join(stage, "AndroidManifest.xml"), encoding="utf-8") as f:
        check("a version is XML-safe in the manifest", 'versionName="1 &amp; &quot;b&quot; &lt;2&gt;"' in f.read())
    cli("set", d, "version", '"1.0"')
    resources.stage(load(d), out, stage)
    dr = os.listdir(os.path.join(stage, "res", "drawable"))
    tab_xml = {x[len("theme_tab_"):-len("_icon.xml")] for x in dr if x.startswith("theme_tab_")}
    check("only the shipped tabs have XML", tab_xml == {"friend", "call"})
    check("no add-friend selector, the chevron one stays", "theme_find_add_friend_button_image_selector.xml" not in dr
          and "thma11y_list_ico_arrowup_selector.xml" in dr)
    xx = os.listdir(os.path.join(stage, "res", "drawable-xxhdpi"))
    check("grounds and icons staged", "theme_background_image.png" in xx and "theme_chatroom_background_image.png" not in xx
          and "icon.png" in xx and len([x for x in xx if x.endswith(".9.png")]) == 4)
    lock = load(d)
    lock["grounds"][contract.PASSCODE_GROUND] = narrow
    resources.stage(lock, out, stage)
    with Image.open(os.path.join(stage, "res", "drawable-xxhdpi", contract.PASSCODE_GROUND + ".png")) as im:
        check("a lock ground is staged square", im.size == (1440, 1440))
    check("a title is XML-safe", resources.android_string("A&B's <x> @y") == "A&amp;B\\'s &lt;x&gt; @y")
    check("a narrow ground covers", ground(narrow, 1440, 2880, 0.5).size == (1440, 2880)
          and ground(narrow, 1440, 2880, 0).getpixel((5, 5)) == (30, 40, 90))

    # -- ids made from titles
    parent = os.path.join(base, "slugs")
    os.makedirs(os.path.join(parent, "a" * 30))
    day = datetime.date.today().strftime("%y%m%d")
    check("slug rules", [form.slug(t) for t in ("My Theme", "", "x", "내 테마", "9 lives", "class", "NUL", "A" * 40)] ==
          ["my_theme", "theme_" + day, "theme_" + day, "theme_" + day, "t_9_lives", "my_class", "my_nul", "a" * 30])
    check("slug avoids a taken id", form.slug("a" * 40, parent) == "a" * 28 + "_2")
    rc, st = cli("create", parent, "Hello World")
    rc2, st2 = cli("create", parent, "Hello World")
    check("form create", rc == 0 and os.path.basename(st["dir"]) == "hello_world" and st["form"]["id"] == "hello_world"
          and rc2 == 0 and os.path.basename(st2["dir"]) == "hello_world_2" and st2["ok"])

    # -- the package and signing overrides compile straight through
    od = form.new(os.path.join(base, "themes"), "ovr", "Over")["dir"]
    fo = form.read(od)
    fo["package"], fo["signing"] = "talk.theme.keep", {"keystore": "my.jks", "alias": "k"}
    st = form.save(od, fo)
    t = json.load(open(os.path.join(od, "theme.json"), encoding="utf-8"))
    check("package and signing overrides", st["ok"] and t["package"] == "talk.theme.keep" and t["signing"] == {"keystore": "my.jks", "alias": "k"})
    fo["package"], fo["signing"] = "nope", {"alias": "k"}
    st = form.save(od, fo)
    check("bad overrides are errors", sorted(e["key"] for e in st["errors"]) == ["package", "signing"])

    # -- a hand-made theme (theme.json and src/, no form.json) becomes a form
    cli("set", d, "bubble.style", '"image"')
    hand = os.path.join(base, "hand")
    shutil.copytree(d, hand)
    os.remove(os.path.join(hand, "form.json"))
    orig = form.read(d)
    work = os.path.join(base, "hm")
    warns = form.import_theme(hand, work)
    fi = form.read(work)
    st = form.state(work)
    check("import: colours round-trip, the home picture is kept", fi["colors"] == orig["colors"] and fi["home"] == "src/wide.png"
          and fi["anchor"] == orig["anchor"] and st["files"]["home"]["exists"])
    check("import: the tab pictures come back from the icons cut", [k for k, v in fi["tabs"].items() if v] == ["friends", "call"]
          and all(st["files"]["tabs." + k]["exists"] for k in ("friends", "call")) and fi["launcher"] is None
          and fi["keypad_back"] is None)
    b0, b1 = orig["bubble"], fi["bubble"]
    check("import: the bubble picture and its bands", b1["style"] == "image" and st["files"]["bubble.file"]["exists"]
          and abs(b1["size"] - 0.6) < 0.01 and all(abs(p - q) < 0.06 for p, q in zip(b1["x"] + b1["y"] + b1["pad"], b0["x"] + b0["y"] + b0["pad"])))
    check("import: package, version, title kept, same key alias", fi["package"] == "talk.theme.t1" and fi["version"] == "1.0"
          and fi["title"] == orig["title"] and fi["signing"] == {"keystore": "key.jks", "alias": "t1"} and st["ok"]
          and [w["code"] for w in warns] == ["no_keystore"])   # never built: no key.jks beside it, and the warning says so

    # -- install: the exit codes follow adb's own list; a build happens only when the APK is stale
    listing = lambda *rows: "List of devices attached\n" + "".join("%s\t%s\n" % r for r in rows) + "\n"
    check("adb devices is parsed", apk.parse_devices(listing(("R58M", "device"), ("X1", "unauthorized"))) ==
          [("R58M", "device"), ("X1", "unauthorized")] and apk.parse_devices(listing()) == [] and apk.parse_devices("") == []
          and apk.parse_devices("* daemon started successfully\n" + listing(("A", "device"))) == [("A", "device")])
    idir = form.new(os.path.join(base, "themes"), "instx")["dir"]
    iapk = os.path.join(apk.DATA, "build", "instx", "instx.apk")
    old = time.time() - 1000
    for n in ("form.json", "theme.json"):
        os.utime(os.path.join(idir, n), (old, old))
    ran, real = [], (apk.devices, apk.run, app.build)
    apk.run = lambda *c, **kw: ran.append(c[1:])
    app.build = lambda argv: ran.append(("build", argv[-1]))

    def inst(rows):
        ran.clear()
        apk.devices = lambda: rows
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                app.install(["x", "install", idir])
            return 0, list(ran)
        except SystemExit as e:
            return e.code, list(ran)
    try:
        os.makedirs(os.path.dirname(iapk), exist_ok=True)
        open(iapk, "wb").close()
        phone, locked = [("R58M", "device")], [("R58M", "unauthorized")]
        check("install: a fresh APK goes to the phone, no build", inst(phone) == (0, [("-s", "R58M", "install", "-r", iapk)]))
        check("install: no device exits 3", inst([]) == (3, []))
        check("install: only unauthorized exits 4", inst(locked) == (4, []))
        check("install: one authorized among others installs", inst(locked + phone)[0] == 0)
        os.remove(iapk)
        check("install: a missing APK is built first", inst(phone)[1][0] == ("build", "--no-install"))
        open(iapk, "wb").close()
        os.utime(iapk, (old - 500, old - 500))
        check("install: an APK older than form.json is built again", inst(phone)[1][0] == ("build", "--no-install"))
        os.utime(iapk, (old + 100, old + 100))
        check("install: and an APK newer than all is not", inst(phone)[1][0][0] != "build")
        os.makedirs(os.path.join(idir, "src"))
        open(os.path.join(idir, "src", "new.png"), "wb").close()
        check("install: a picture newer than the APK builds again", inst(phone)[1][0] == ("build", "--no-install"))
    finally:
        apk.devices, apk.run, app.build = real
        shutil.rmtree(os.path.join(apk.DATA, "build", "instx"), ignore_errors=True)

    # -- a working copy is built under its form's id: the unsaved theme lives in _new_1 but is the app new_1
    wdir = os.path.join(form.WORK, "_chkwk")
    try:
        os.makedirs(wdir, exist_ok=True)
        wst = form.save(wdir, form.new_form("chkwk", "Chk"))
        check("state: a working copy's APK is named by its id, not its folder",
              wst["apk"] == os.path.join(apk.DATA, "build", "chkwk", "chkwk.apk") and form.app_id(wdir) == "chkwk"
              and form.app_id(os.path.join(base, "themes", "instx")) == "instx")
        rdir = os.path.join(base, "themes", "Renamed copy")   # a saved folder too: its name is free
        os.makedirs(rdir, exist_ok=True)
        rst = form.save(rdir, form.new_form("chkwk", "Chk"))
        check("state: a renamed saved folder is still its form's app, with no id error",
              form.app_id(rdir) == "chkwk" and rst["ok"] and json.load(open(os.path.join(rdir, "theme.json"), encoding="utf-8"))["package"] == "talk.theme.chkwk")
        bad_id = form.save(rdir, dict(form.new_form("chkwk", "Chk"), id="../x"))
        check("state: an id that is not valid is an error and names nothing", not bad_id["ok"]
              and any(e["key"] == "id" for e in bad_id["errors"]) and form.app_id(rdir) == "Renamed copy")
        check("state: a trailing newline or a name Windows keeps is not an id",
              not form.valid_id("ab\n") and not form.valid_id("nul") and form.valid_id("my_nul")
              and any(e["key"] == "id" for e in form.save(rdir, dict(form.new_form("nul", "Chk")))["errors"]))
        form.save(rdir, form.new_form("chkwk", "Chk"))
        check("slug: an id another folder's form already has is taken too",
              form.slug("Chkwk", os.path.join(base, "themes")) == "chkwk_2")
    finally:
        shutil.rmtree(wdir, ignore_errors=True)

    # -- build --progress: one line before each of the six steps (the tools that make the APK are stubbed)
    pdir = form.new(os.path.join(base, "themes"), "progx", "Progx")["dir"]
    real = (apk.build, apk.dump_resources)
    apk.build = apk.dump_resources = lambda *a: None
    try:
        got = []
        for flags in (["--no-install", "--progress"], ["--no-install"]):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                app.build(["x", "build", pdir] + flags)
            got.append([l for l in buf.getvalue().splitlines() if l.startswith("@step")])
        check("build --progress", got[0] == ["@step 1/6 form", "@step 2/6 bubbles", "@step 3/6 icons", "@step 4/6 resources",
                                             "@step 5/6 package", "@step 6/6 done"] and got[1] == [])
    finally:
        apk.build, apk.dump_resources = real
        shutil.rmtree(os.path.join(apk.DATA, "build", "progx"), ignore_errors=True)
    return bad


def ref_erode(a, p):
    """The disc loop that ninepatch.erode replaced, kept to prove the fast one bit-identical."""
    import numpy as np
    pad = np.pad(a, p)
    out = a.copy()
    for dy in range(-p, p + 1):
        for dx in range(-p, p + 1):
            if dx * dx + dy * dy <= p * p:
                np.minimum(out, pad[p + dy:p + dy + a.shape[0], p + dx:p + dx + a.shape[1]], out=out)
    return out


def ref_draw_pane(fill, border, left, radius, tail, room=0):
    """ninepatch.draw_pane as it was (float blend, reference erode), for the same proof. Its shape follows
    draw_pane's (the tail and room); only the blend and the erode are the old ones."""
    import numpy as np
    from PIL import Image, ImageDraw
    from kakaotheme import ninepatch as n
    bw, h = n.BODY
    w, x0 = bw + room, (room if left else 0)
    m, k = n.MARGIN, n.SS
    mask = Image.new("L", ((w + 2 * m) * k, (h + 2 * m) * k), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([(m + x0) * k, m * k, (m + x0 + bw) * k - 1, (m + h) * k - 1], radius=radius * k, fill=255)
    if tail:
        d.polygon([((m + x0 + (x if left else bw - x)) * k, (m + y) * k) for x, y in n.TAIL], fill=255)
    outer = np.array(mask)
    inner = ref_erode(outer, n.BORDER * k)
    ai = (inner / 255.0)[..., None]
    rgb = np.array(border, float) * (1 - ai) + np.array(fill, float) * ai
    im = Image.fromarray(np.concatenate([rgb, outer[..., None]], -1).astype(np.uint8), "RGBA")
    return im.resize(((w + 2 * m), (h + 2 * m)), Image.LANCZOS).crop((m, m, m + w, m + h))


def step_preview():
    """The speed-ups give the same pixels as the code they replaced, and the preview's zones (the map of
    what a click or a drop does on the phone) are well formed and complete: for the sample theme and for a
    theme with pictures. Needs Pillow and numpy."""
    import json, shutil
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw
    from kakaotheme import apk, form, icons, ninepatch, preview
    from kakaotheme.ground import ground
    from kakaotheme.manifest import load
    base = os.path.join(ROOT, "data", "test", "preview")
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(os.path.join(base, "in"))
    bad = 0

    def check(what, cond):
        nonlocal bad
        if not cond:
            print("FAIL preview " + what)
            bad += 1

    # -- bit-identity of the fast erode and draw_pane against the reference copies above
    k = ninepatch.SS
    for rad in (0, 18, 36):
        m = Image.new("L", ((ninepatch.BODY[0] + 16) * k, (ninepatch.BODY[1] + 28) * k), 0)
        dr = ImageDraw.Draw(m)
        dr.rounded_rectangle([8 * k, 8 * k, 128 * k, 108 * k], radius=rad * k, fill=255)
        dr.polygon([(10 * k, 108 * k), (24 * k, 120 * k), (50 * k, 108 * k)], fill=255)
        a = np.array(m)
        for p in (1, 5, ninepatch.BORDER * k):
            check("erode r=%d p=%d is bit-identical" % (rad, p), np.array_equal(ninepatch.erode(a, p), ref_erode(a, p)))
        for left, tail in ((True, True), (False, True), (True, False)):
            for fill, border in (((47, 74, 122), (74, 107, 166)), ((255, 255, 255), (221, 225, 231))):
                check("draw_pane r=%d left=%s tail=%s is bit-identical" % (rad, left, tail),
                      np.array_equal(np.array(ninepatch.draw_pane(fill, border, left, rad, tail, 8)),
                                     np.array(ref_draw_pane(fill, border, left, rad, tail, 8))))

    # -- form.save compiles once
    d0 = form.new(os.path.join(base, "themes"), "pvsave", "Save")["dir"]
    calls, real = [], form.compile_form
    form.compile_form = lambda *a, **kw: calls.append(1) or real(*a, **kw)
    try:
        form.save(d0, form.read(d0))
    finally:
        form.compile_form = real
    check("form.save compiles once", len(calls) == 1)

    # -- the themes: the sample as it is, and one with a wide home picture and pictures in the other slots
    def png(name, w, h, draw):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw(ImageDraw.Draw(im))
        p = os.path.join(base, "in", name)
        im.save(p)
        return p

    home = os.path.join(base, "in", "home.png")   # wider than a phone: its anchor can be dragged
    Image.fromarray(np.tile(np.linspace(0, 255, 900).astype(np.uint8)[None, :, None], (800, 1, 3))).save(home)
    emb = png("emblem.png", 300, 300, lambda dr: dr.ellipse([40, 60, 260, 250], fill=(200, 80, 60, 255)))
    bub = png("bubble.png", 200, 140, lambda dr: dr.rounded_rectangle([10, 10, 189, 129], 30, fill=(120, 160, 250, 255),
                                                                      outline=(40, 60, 120, 255), width=4))
    dh = form.new(os.path.join(base, "themes"), "pvhome", "Home")["dir"]
    form.preset(dh, "light")   # the zone checks below read a role's colour off the pixels; Kakao's exact keys differ per key
    for key, f in (("home", home), ("tabs.friends", emb), ("passcode.0", emb), ("keypad_back", emb), ("add_friend", emb),
                   ("profile", emb), ("bubble.file", bub)):
        form.put_image(dh, key, f)
    out_sample = os.path.join(base, "sample")
    sample = load(os.path.join(ROOT, "themes", "sample"))
    with contextlib.redirect_stdout(io.StringIO()):
        ninepatch.run(sample, os.path.join(out_sample, "cut"))
        icons.run(sample, os.path.join(out_sample, "icons"))
    shown = {"sample": (sample, out_sample, preview.render(sample, out_sample, out_sample))}
    try:
        st = form.preview(dh)   # the real path: data/preview/<id>/
        out_home = os.path.join(apk.DATA, "preview", "pvhome")
        shown["pvhome"] = (load(dh), out_home, st["preview"])
        check("form.preview draws into data/preview/<id>", all(os.path.dirname(p) == out_home for k_, p in st["preview"].items() if k_ != "launcher"))

        fields = {"id", "kind", "role", "key", "shape", "r", "rect", "z", "slop", "group", "state", "pan", "side", "to", "solid"}
        kinds, shapes, states = {"ground", "picture", "color", "bubble", "nav"}, {"rect", "round", "circle"}, {"empty", "filled", "missing"}
        for name, (theme, out, paths) in shown.items():
            check("%s: the views and the launcher are reported" % name, set(paths) == set(preview.VIEWS) | {"launcher"})
            icon = Image.open(paths["launcher"]).size if os.path.isfile(paths.get("launcher", "")) else None
            check("%s: the launcher is the cut icon" % name, icon == (144, 144))
            zones = {}
            solid_n = 0
            for v in preview.VIEWS:
                img = Image.open(paths[v]).convert("RGB")
                with open(os.path.join(out, v + ".zones.json"), encoding="utf-8") as f:
                    meta = json.load(f)
                w, h = img.size
                check("%s/%s: size" % (name, v), w == 720 and h == (1180 if v == "bubbles" else 1440))
                check("%s/%s: header" % (name, v), set(meta) == {"view", "w", "h", "roles", "zones"} and meta["view"] == v
                      and (meta["w"], meta["h"]) == (w, h))
                ids = [z["id"] for z in meta["zones"]]
                check("%s/%s: ids are unique and carry the view" % (name, v), len(set(ids)) == len(ids) and all(i.startswith(v + ".") for i in ids))
                check("%s/%s: roles are the palette's" % (name, v), all(theme["palette"][r] == hx for r, hx in meta["roles"].items())
                      and {z["role"] for z in meta["zones"] if z["role"]} == set(meta["roles"]))
                for z in meta["zones"]:
                    x0, y0, x1, y1 = z["rect"]
                    ok = set(z) == fields and z["kind"] in kinds and z["shape"] in shapes and z["state"] in states | {None}
                    ok = ok and all(isinstance(q, int) for q in z["rect"]) and 0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h
                    ok = ok and isinstance(z["z"], int) and 0 <= z["z"] <= 4 and z["slop"] >= 0 and isinstance(z["solid"], bool)
                    ok = ok and (z["kind"] in ("color", "ground")) == bool(z["role"])
                    ok = ok and (z["kind"] in ("ground", "picture", "bubble")) == bool(z["key"])
                    ok = ok and (z["key"] in form.IMAGE_KEYS if z["key"] else True) and (z["kind"] == "nav") == bool(z["to"])
                    ok = ok and (z["to"] in preview.VIEWS and z["to"] != v if z["to"] else True)
                    ok = ok and (z["state"] is not None) == (z["kind"] in ("ground", "picture", "bubble"))
                    ok = ok and (z["pan"] is None or (z["kind"] == "ground" and set(z["pan"]) == {"w", "h", "anchor"}))
                    ok = ok and (z["kind"] == "bubble") == (z["side"] is not None) and (not z["solid"] or z["kind"] == "color")
                    check("%s: zone %s is well formed" % (name, z["id"]), ok)
                    if z["solid"] and x1 - x0 >= 8 and y1 - y0 >= 8:   # a flat fill: its centre is exactly its role's colour
                        solid_n += 1
                        hx = theme["palette"][z["role"]]
                        check("%s: centre of %s is %s" % (name, z["id"], hx), img.getpixel(((x0 + x1) // 2, (y0 + y1) // 2)) == form.to_rgb(hx))
                zones[v] = meta["zones"]
            allz = [z for zs in zones.values() for z in zs]
            check("%s: centre pixels were tested" % name, solid_n >= (12 if name == "sample" else 5))
            check("%s: every picture slot has a drop zone (the launcher on the apps view)" % name,
                  {z["key"] for z in allz if z["key"]} == set(form.IMAGE_KEYS))
            check("%s: the apps view has only the launcher's zone" % name,
                  [(z["kind"], z["key"]) for z in zones["apps"]] == [("picture", "launcher")])
            # accent2's keys show nowhere on these views: the tab badges it was once drawn on are KakaoTalk's own red
            check("%s: every colour role but accent2 has a zone" % name,
                  {z["role"] for z in allz} >= set(form.ROLES) - {"accent2"})
            check("%s: the back icons lead home <-> lock" % name,
                  [z["to"] for z in zones["home"] if z["kind"] == "nav"] == ["lock"]
                  and [z["to"] for z in zones["lock"] if z["kind"] == "nav"] == ["home"])
            check("%s: eight tab columns" % name, sorted(z["rect"][0] for z in zones["home"] if z["key"] and z["key"].startswith("tabs.")) ==
                  [90 * i for i in range(8)])
            check("%s: the bubbles sheet and no launcher view" % name, "launcher" not in preview.VIEWS and zones["bubbles"] == [])
            grounds = {z["key"]: z for z in allz if z["kind"] == "ground"}
            head = [z for z in zones["home"] if z["kind"] == "color" and z["role"] == "bg" and z["rect"][1] <= 80 < z["rect"][3]]
            if name == "sample":
                check("sample: no pictures, the header is the bg", head and grounds["home"]["state"] == "empty"
                      and grounds["home"]["pan"] is None and {z["state"] for z in allz if z["kind"] == "bubble"} == {"empty"})
            else:
                check("with a home picture no bg zone covers the header", not head and grounds["home"]["state"] == "filled")
                check("a wide picture reports its pan", grounds["home"]["pan"] == {"w": 900, "h": 800, "anchor": 0.5}
                      and grounds["chat"]["pan"] is None and grounds["chat"]["state"] == "empty")
                check("a bubble picture is filled", {z["state"] for z in allz if z["kind"] == "bubble"} == {"filled"})
                check("a shipped icon is filled, the rest empty", {z["state"] for z in zones["home"] if z["key"] == "tabs.friends"} == {"filled"}
                      and {z["state"] for z in zones["home"] if z["key"] == "tabs.chats"} == {"empty"})

        # -- the ground cache: the scaled picture is reused, the crop follows the anchor, the pixels are the build's
        g = theme["grounds"]["theme_background_image"]
        n = len(preview._COVER)
        a, b = preview.cached_ground(g, 1440, 2880, 0.1)[0], preview.cached_ground(g, 1440, 2880, 0.9)[0]
        check("ground cache keeps one scaled picture for any anchor", len(preview._COVER) == n and n >= 1)
        check("cached ground equals ground.ground", ImageChops.difference(a, ground(g, 1440, 2880, 0.1)).getbbox() is None
              and ImageChops.difference(b, ground(g, 1440, 2880, 0.9)).getbbox() is None and a.tobytes() != b.tobytes())
    finally:
        shutil.rmtree(os.path.join(apk.DATA, "preview", "pvhome"), ignore_errors=True)
    return bad


class Client:
    """The GUI's side of the worker: `serve` as a child process, one JSON line per request and reply."""

    def __init__(self, base):
        import queue, threading
        self.err = open(os.path.join(base, "stderr.txt"), "ab")
        self.p = subprocess.Popen([sys.executable, "-I", "-X", "utf8", "-u", os.path.join(ROOT, "kakaotheme", "__main__.py"), "serve"],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err)
        self.q, self.lines, self.n = queue.Queue(), [], 0

        def pump():
            for line in self.p.stdout:
                self.q.put(line)
            self.q.put(None)
        threading.Thread(target=pump, daemon=True).start()
        self.hello = self.read()

    def read(self):
        line = self.q.get(timeout=180)   # a worker that died shows as a failed check, not a hang
        if line is None:
            raise RuntimeError("the worker ended")
        self.lines.append(line)
        return json.loads(line)

    def send(self, text):
        self.p.stdin.write(text.encode("utf-8") + b"\n")
        self.p.stdin.flush()

    def call(self, op, **kw):
        self.n += 1
        self.send(json.dumps(dict(kw, id=self.n, op=op), ensure_ascii=False))
        r = self.read()
        assert r["id"] == self.n, r   # one request in flight: the reply is this one's
        return r

    def close(self):
        try:
            self.call("quit")
            self.p.wait(30)
        except Exception:
            pass
        finally:
            self.p.kill()
            self.err.close()


def step_serve():
    """The worker as the GUI uses it. Everything happens on copies under data/test/serve/; the working
    copies and previews it makes under data/work/ and data/preview/ are removed at the end."""
    import datetime, shutil
    import numpy as np
    from PIL import Image, ImageDraw
    from kakaotheme import apk, form
    base = os.path.join(ROOT, "data", "test", "serve")
    shutil.rmtree(base, ignore_errors=True)
    themes = os.path.join(base, "themes")
    os.makedirs(os.path.join(base, "in"))
    os.makedirs(themes)
    bad = 0
    ids, clients = ["_new_1", "new_1"], []   # new_1: the unsaved theme's preview is named by its id

    def check(what, cond):
        nonlocal bad
        if not cond:
            print("FAIL serve " + what)
            bad += 1

    def start():
        clients.append(Client(base))
        return clients[-1]

    def frame(r):
        with open(r["image"], "rb") as f:
            return f.read()

    home = os.path.join(base, "in", "home.png")   # wider than a phone
    Image.fromarray(np.tile(np.linspace(0, 255, 900).astype(np.uint8)[None, :, None], (800, 1, 3))).save(home)
    bub = os.path.join(base, "in", "bubble.png")
    im = Image.new("RGBA", (200, 140), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([10, 10, 189, 129], 30, fill=(120, 160, 250, 255), outline=(40, 60, 120, 255), width=4)
    im.save(bub)
    try:
        c = start()
        h = c.hello
        check("hello", h.get("op") == "hello" and h["v"] == 1 and ".png" in h["exts"] and h["image_keys"] == list(form.IMAGE_KEYS)
              and h["views"] == ["home", "chat", "lock", "apps", "bubbles"])
        r = c.call("view", view="home")
        check("nothing open: an error, the worker lives on", r["ok"] is False and "no theme" in r["error"])
        r = c.call("nope")
        check("unknown op", r["ok"] is False and "unknown op" in r["error"])
        c.send("this is not json")
        r = c.read()
        c.send("[1, 2]")
        r2 = c.read()
        check("a bad line gets an error reply with no id", r["ok"] is False and r["id"] is None and r2["ok"] is False and r2["id"] is None)

        # -- create and save: the id comes from the title
        day = datetime.date.today().strftime("%y%m%d")
        for title, want in (("내 테마", "theme_" + day), ("My Theme", "my_theme"), ("My Theme", "my_theme_2"),
                            ("default", "my_default"), ("3D Cats", "t_3d_cats")):
            r = c.call("create", parent=themes, title=title)
            st = r["state"]
            check("create %s: unsaved, clean" % title, r["ok"] and st["dir"] is None and st["dirty"] is False
                  and os.path.basename(st["work"]) == "_new_1" and st["form"]["title"]["ko" if form.HANGUL_RE.search(title) else "en"] == title)
            r = c.call("save")
            st = r["state"]
            ids.append(want)
            check("save of '%s' makes %s" % (title, want), r["ok"] and st["id"] == want and st["dir"] == os.path.join(themes, want)
                  and os.path.isfile(os.path.join(themes, want, "form.json")) and os.path.isfile(os.path.join(themes, want, "theme.json"))
                  and os.path.basename(st["work"]) == want and st["dirty"] is False)

        # -- edits on the last one
        rev = r["rev"]
        r = c.call("set", values={"colors.accent": "#112233", "title.en": "Cats"})
        st = r["state"]
        check("set: merged values, dirty, rev up", r["ok"] and r["rev"] > rev and st["dirty"] is True and st["form"]["colors"]["accent"] == "#112233"
              and st["form"]["title"]["en"] == "Cats" and st["dir"] == os.path.join(themes, "t_3d_cats"))
        r = c.call("set", values={"colors.text": "#445566", "nope": 1})
        r2 = c.call("set", values={"colors.line": "#778899"})
        check("a bad key refuses the whole set", r["ok"] is False and r2["state"]["form"]["colors"]["text"] != "#445566"
              and r2["state"]["form"]["colors"]["line"] == "#778899" and r["rev"] < r2["rev"])
        r = c.call("put", key="home", file=home)
        check("put", r["ok"] and r["state"]["form"]["home"] == "src/home.png" and r["state"]["files"]["home"]["exists"])
        r = c.call("put", key="home", file=os.path.join(base, "in", "missing.png"))
        check("put of a missing file is refused", r["ok"] is False)
        r = c.call("preset", name="dark")
        check("preset", r["ok"] and r["state"]["form"]["colors"]["bg"] == "#15171C")
        r = c.call("preset", name="from_home")
        check("preset from_home reads the picture", r["ok"] and r["state"]["form"]["colors"]["bg"] != "#15171C")
        r = c.call("put", key="bubble.file", file=bub)
        check("put bubble sets the style", r["ok"] and r["state"]["form"]["bubble"]["style"] == "image")

        # -- views, and the cutters' caches
        r = c.call("view", view="home")
        im = Image.open(r["image"])
        check("view home: a 720x1440 BMP", r["ok"] and im.format == "BMP" and im.size == (720, 1440) and (r["w"], r["h"]) == (720, 1440)
              and r["zones"] and r["roles"] and os.path.isfile(r["launcher"]) and r["rev"] == c.call("view", view="chat")["rev"])
        im.close()
        check("view: the first cut and icons are made", r["cache"] == {"cut": "miss", "icons": "miss"})
        r = c.call("view", view="chat")
        check("view: an unchanged theme is not cut again", r["cache"] == {"cut": "hit", "icons": "hit"} and r["image"].endswith("chat.bmp"))
        c.call("set", values={"colors.text": "#223344"})
        check("a colour no cutter reads costs no cut", c.call("view", view="chat")["cache"] == {"cut": "hit", "icons": "hit"})
        c.call("set", values={"bubble.size": 0.8})
        check("a bubble change cuts the bubble only", c.call("view", view="chat")["cache"] == {"cut": "miss", "icons": "hit"})
        c.call("set", values={"colors.accent": "#AA3322"})
        check("the launcher's colour cuts the icons", c.call("view", view="chat")["cache"]["icons"] == "miss")
        r = c.call("view", view="nope")
        check("an unknown view is an error", r["ok"] is False)
        r = c.call("view", view="lock")
        check("lock, apps and bubbles views", r["ok"] and Image.open(r["image"]).size == (720, 1440)
              and Image.open(c.call("view", view="apps")["image"]).size == (720, 1440)
              and Image.open(c.call("view", view="bubbles")["image"]).size == (720, 1180))

        # -- a warm worker's frames are a fresh one's
        c.call("create", parent=themes, title="Warm")
        c.call("save")
        ids.append("warm")
        c.call("put", key="home", file=home)
        c.call("put", key="bubble.file", file=bub)
        c.call("view", view="home")   # the caches hold the old colours
        c.call("view", view="chat")
        c.call("set", values={"colors.accent": "#C0392B"})
        c.call("set", values={"bubble.me_fill": "#334455", "bubble.size": 0.7})
        c.call("set", values={"anchor": 0.2})
        warm = {v: frame(c.call("view", view=v)) for v in ("home", "chat")}
        r = c.call("save")
        c.close()
        c = start()
        r = c.call("open", dir=os.path.join(themes, "warm"))
        check("open of a saved theme: clean, in a working copy", r["ok"] and r["state"]["dirty"] is False and r["state"]["handmade_source"] is None
              and r["state"]["dir"] == os.path.join(themes, "warm") and os.path.dirname(r["state"]["work"]) == form.WORK)
        fresh = {v: frame(c.call("view", view=v)) for v in ("home", "chat")}
        check("the warm frames equal a fresh process's", warm == fresh and warm["home"] != warm["chat"])

        # -- a theme folder of the form kind: edits stay in the copy until a save
        copy_sample(os.path.join(themes, "svsample"))
        ids.append("svsample")
        r = c.call("open", dir=os.path.join(themes, "svsample"))
        before = open(os.path.join(themes, "svsample", "form.json"), "rb").read()
        r2 = c.call("set", values={"title.en": "Sample two"})
        check("an edit leaves the saved folder alone", r["ok"] and r2["state"]["dirty"] is True
              and open(os.path.join(themes, "svsample", "form.json"), "rb").read() == before)
        r = c.call("save")
        check("save writes the folder", r["state"]["dirty"] is False and json.load(open(os.path.join(themes, "svsample", "form.json"),
              encoding="utf-8"))["title"]["en"] == "Sample two")

        # -- a renamed folder is still the same app: the form's id, the package and the key's alias stay
        moved = os.path.join(themes, "Sample renamed")
        shutil.copytree(os.path.join(themes, "svsample"), moved)
        for n in ("key.jks", "key.jks.pass"):
            open(os.path.join(moved, n), "w").write(n)
        r = c.call("open", dir=moved)
        st = r["state"]
        wt = json.load(open(os.path.join(st["work"], "theme.json"), encoding="utf-8"))
        check("open of a renamed folder keeps the form's id", r["ok"] and st["ok"] and st["id"] == "svsample" and st["dir"] == moved
              and os.path.basename(st["work"]) == "svsample" and wt["package"] == "talk.theme.svsample"
              and wt["signing"]["alias"] == "svsample" and open(os.path.join(st["work"], "key.jks")).read() == "key.jks"
              and st["apk"] == os.path.join(apk.DATA, "build", "svsample", "svsample.apk"))
        r = c.call("save")
        check("its save stays in the renamed folder with the same id", r["state"]["dir"] == moved
              and json.load(open(os.path.join(moved, "form.json"), encoding="utf-8"))["id"] == "svsample"
              and not os.path.exists(os.path.join(themes, "svsample_2")))

        # -- a hand-made theme: a clone of anomaly (theme.json, no src/)
        clone = os.path.join(themes, "svanomaly")
        os.makedirs(clone)
        shutil.copyfile(os.path.join(ROOT, "themes", "anomaly", "theme.json"), os.path.join(clone, "theme.json"))
        ids.append("svanomaly")
        r = c.call("open", dir=clone)
        st = r["state"]
        fm = st["form"]
        check("open of a hand-made theme: converted, dirty", r["ok"] and st["dirty"] is True and st["handmade_source"] == clone
              and st["dir"] == clone and os.path.basename(st["work"]) == "svanomaly")
        check("the conversion keeps package, signing, version and title", fm["package"] == "talk.theme.arcanegemcore"
              and fm["signing"] == {"keystore": "key.jks", "alias": "arcanegemcore"} and [fm["version_code"], fm["version"]] == json.load(open(os.path.join(clone, "theme.json"), encoding="utf-8"))["version"]
              and fm["title"] == {"ko": "아케인 젬 코어", "en": "Arcane Gem Core"})
        check("no src/: the pictures are null, with a warning each", fm["home"] is None and fm["bubble"]["style"] == "drawn"
              and all(v is None for v in fm["tabs"].values()) and "home" in {w["key"] for w in st["warnings"] if w["code"] == "src_missing"}
              and {"bubble.file", "profile", "launcher", "tabs.friends", "passcode.0"} <= {w["key"] for w in st["warnings"]})
        wt = json.load(open(os.path.join(st["work"], "theme.json"), encoding="utf-8"))
        check("the compiled copy is the same app", wt["package"] == "talk.theme.arcanegemcore" and wt["signing"] == {"keystore": "key.jks", "alias": "arcanegemcore"}
              and st["ok"])
        check("the saved folder is untouched until a save", sorted(os.listdir(clone)) == ["theme.json"])
        check("the converted theme draws", c.call("view", view="home")["ok"] and c.call("view", view="chat")["ok"])
        r = c.call("save")
        st = r["state"]
        check("save over a hand-made theme adds the form", st["dirty"] is False and st["handmade_source"] is None and st["dir"] == clone
              and sorted(os.listdir(clone)) == ["form.json", "theme.json"]
              and json.load(open(os.path.join(clone, "theme.json"), encoding="utf-8"))["package"] == "talk.theme.arcanegemcore")
        keep = {n: open(os.path.join(clone, n), "rb").read() for n in ("form.json", "theme.json")}
        colors = st["form"]["colors"]
        r = c.call("save_as", title="Second Take")
        st = r["state"]
        new = os.path.join(themes, "second_take")
        ids.append("second_take")
        nt = json.load(open(os.path.join(new, "theme.json"), encoding="utf-8"))
        check("save_as: a new folder and a new app", r["ok"] and st["dir"] == new and st["id"] == "second_take" and st["dirty"] is False
              and nt["package"] == "talk.theme.second_take" and nt["signing"]["alias"] == "second_take" and nt["title"] == {"": "Second Take"}
              and st["form"]["colors"] == colors and "package" not in st["form"])
        check("save_as leaves the original", all(open(os.path.join(clone, n), "rb").read() == b for n, b in keep.items()))
        r = c.call("save_as", title="Second Take")
        check("save_as again takes the next id", r["state"]["id"] == "second_take_2" and os.path.isdir(os.path.join(themes, "second_take_2")))
        ids.append("second_take_2")

        # -- a hand-made theme with its pictures (a form theme whose form.json is gone)
        hm = form.create(themes, "Hand Made")["dir"]
        ids.append("hand_made")
        form.put_image(hm, "home", home)
        form.put_image(hm, "bubble.file", bub)
        form.put_image(hm, "tabs.friends", bub)
        os.remove(os.path.join(hm, "form.json"))
        r = c.call("open", dir=hm)
        st = r["state"]
        fm = st["form"]
        check("a hand-made theme with its pictures keeps them", r["ok"] and st["dirty"] is True and fm["home"] and fm["tabs"]["friends"]
              and fm["bubble"]["style"] == "image" and st["files"]["home"]["exists"] and st["files"]["bubble.file"]["exists"]
              and st["files"]["tabs.friends"]["exists"] and st["ok"] and not [w for w in st["warnings"] if w["code"] == "src_missing"])
        check("and draws them", c.call("view", view="chat")["ok"])
        check("a theme whose keystore is missing says so", "no_keystore" in {w["code"] for w in st["warnings"]})

        # -- a failed open keeps the open theme, with its unsaved edit
        r = c.call("set", values={"title.en": "Unsaved edit"})
        rev = r["rev"]
        broken = form.create(themes, "Svbad")["dir"]
        ids.append("svbad")
        form.put_image(broken, "bubble.file", bub)
        for n in os.listdir(os.path.join(broken, "src")):
            open(os.path.join(broken, "src", n), "wb").write(b"garbage")
        os.remove(os.path.join(broken, "form.json"))
        r = c.call("open", dir=broken)
        r2 = c.call("set", values={"title.en": "Still open"})
        check("a failed open keeps the open theme and its edit", r["ok"] is False and r2["ok"] and r2["rev"] == rev + 1
              and r2["state"]["dirty"] is True and r2["state"]["dir"] == hm and os.path.isdir(r2["state"]["work"]))
        r = c.call("open", dir=hm)   # the same theme again: its copy is moved aside, then dropped
        check("reopening the open theme starts from the saved folder", r["ok"] and r["state"]["form"]["title"]["en"] != "Still open"
              and not os.path.exists(r["state"]["work"] + ".old"))

        # -- a restarted worker (the GUI's watchdog) takes the working copy on disk as the document again
        st = c.call("set", values={"title.en": "Resumed edit"})["state"]
        c2 = start()
        r = c2.call("resume", work=st["work"], saved=st["dir"], dirty=st["dirty"], handmade=st["handmade_source"])
        check("resume: the copy, with its edit, saved folder and dirty flag", r["ok"] and r["state"]["form"]["title"]["en"] == "Resumed edit"
              and r["state"]["dirty"] is True and r["state"]["dir"] == st["dir"] and r["state"]["handmade_source"] == st["handmade_source"]
              and c2.call("view", view="home")["ok"])
        check("resume refuses a folder that is not a working copy", c2.call("resume", work=hm)["ok"] is False)
        c2.close()
        c.close()
        raw = [line for k in clients for line in k.lines]
        try:
            ok = all(isinstance(json.loads(line), dict) for line in raw)
        except ValueError:
            ok = False
        check("every stdout line is a JSON object", ok and len(raw) > 60)
    except Exception as e:   # a dead worker, an assertion: report with the worker's own stderr
        import traceback
        traceback.print_exc()
        with open(os.path.join(base, "stderr.txt"), encoding="utf-8", errors="replace") as f:
            print("".join(f.readlines()[-20:]))
        check("ran to the end (%s)" % e, False)
    finally:
        for k in clients:
            k.close()
        for i in ids:
            for p in (os.path.join(form.WORK, i), os.path.join(apk.DATA, "preview", i)):
                shutil.rmtree(p, ignore_errors=True)
    return bad


def loc_audit():
    """Every string key the window's code names is in Loc.cs, and every key in Loc.cs is named somewhere.
    A key is named as a quoted word in a .cs or .xaml file other than Loc.cs (a call, a property, a table row) or as
    {l:T key}; the families the code builds by name (colour and picture names, issue texts) are expanded from the
    Python side's own lists, so a new role or picture key with no words fails here."""
    import re
    from kakaotheme import form
    gui = os.path.join(ROOT, "gui", "ThemeBuilder")
    with open(os.path.join(gui, "Loc.cs"), encoding="utf-8") as f:
        table = re.findall(r'^\s*\["([a-z0-9_]+)"\]\s*=', f.read(), re.M)
    src = ""
    for dp, dn, fn in os.walk(gui):
        dn[:] = [d for d in dn if d not in ("obj", "bin")]
        for n in fn:
            if n.endswith((".cs", ".xaml")) and n != "Loc.cs":
                with open(os.path.join(dp, n), encoding="utf-8") as f:
                    src += f.read() + "\n"
    named = set(re.findall(r'"([a-z][a-z0-9]*(?:_[a-z0-9]+)+)"', src)) | set(re.findall(r"\{l:T ([a-z0-9_]+)\}", src))
    codes = set()   # the issue codes form.py can raise; Wiz.Describe reads "err_" or "warn_" + code
    with open(os.path.join(ROOT, "kakaotheme", "form.py"), encoding="utf-8") as f:
        text = f.read()
    codes.update(re.findall(r'\berr\([^,]+,\s*"(\w+)"', text))
    codes.update(re.findall(r'"code":\s*"(\w+)"', text))
    # Code builds these names (ColorRow, Wiz.KeyName, Wiz.Describe, the requirements list); the family is the
    # rule, each member is checked against the table.
    family = set()
    for r in form.ROLES:
        family |= {"col_" + r, "colw_" + r}
    for b in form.BUBBLE_COLORS:
        family |= {"bub_" + b, "bubw_" + b}
    for k in form.IMAGE_KEYS:
        family.add("img_" + k.replace(".", "_"))
    family |= {k + "_size" for k in ("req_python", "req_java", "req_android")}
    # A code with no words falls back to the Python text (Wiz.Describe), so the codes are only checked for unused rows.
    issue_words = {p + c for c in codes for p in ("err_", "warn_")}
    table_set = set(table)
    bad = 0
    for k in sorted(family - table_set):
        print("FAIL loc: no words for '%s' (built by name in the code)" % k)
        bad += 1
    # Quoted snake_case words that are not Loc keys: the form's own names (roles, bubble colours, picture keys),
    # the Palette preset id, the Python verbs, an issue code the window reads, and the selftest's data. Any other unknown name is reported whatever
    # its prefix, so a typo in a key's first word shows too.
    not_keys = set(form.ROLES) | set(form.BUBBLE_COLORS) | {k for k in form.IMAGE_KEYS if "_" in k}
    not_keys |= {"from_home", "save_as", "new_1", "image_keys", "version_code", "apk_exists", "handmade_source",
                 "title_empty", "chkdoc_one", "chkdoc_two"}
    for k in sorted(named - table_set - family - not_keys):
        print("FAIL loc: the code names '%s', Loc.cs has no such key" % k)
        bad += 1
    used = (named - not_keys) | family | issue_words   # a name that is not a key never keeps a row alive
    for k in table:
        if k not in used:
            print("FAIL loc: '%s' is in Loc.cs and named nowhere" % k)
            bad += 1
    if len(table) != len(table_set):
        print("FAIL loc: a key appears twice in Loc.cs")
        bad += 1
    if not bad:
        print("ok   loc: %d keys, all named, none missing" % len(table))
    return bad


def step_gui():
    bad = loc_audit()
    if bad:
        return bad
    proj = os.path.join(ROOT, "gui", "ThemeBuilder", "ThemeBuilder.csproj")
    r = subprocess.run(["dotnet", "build", proj, "-c", "Release", "-nologo", "-v", "q"])
    if r.returncode:
        print("FAIL gui (exit %d)" % r.returncode)
        return 1
    # The window's logic without a window:  talks to the real worker and edits the copy.
    # It touches no mouse, keyboard or focus; its log is selftest.log beside the copy (a windowed exe has no console).
    import shutil
    from kakaotheme import apk, form
    base = os.path.join(ROOT, "data", "test", "gui")
    copy = os.path.join(base, "guisample")
    shutil.rmtree(base, ignore_errors=True)
    copy_sample(copy)
    exe = os.path.join(ROOT, "data", "gui", "bin", "Release", "net10.0-windows", "ThemeBuilder.exe")
    try:
        code = subprocess.run([exe, "--selftest", copy], timeout=300).returncode
    except subprocess.TimeoutExpired:
        code = 1
        print("FAIL gui selftest: no answer in 300 s")
    finally:
        # the copy, and the themes the document checks made: their working copies, previews and builds
        for name in ("guisample", "_new_1", "new_1", "chkdoc_one", "chkdoc_two", "chkhand"):
            for p in (os.path.join(form.WORK, name), os.path.join(apk.DATA, "preview", name), os.path.join(apk.DATA, "build", name)):
                shutil.rmtree(p, ignore_errors=True)
    log = os.path.join(base, "selftest.log")
    if os.path.isfile(log):
        with open(log, encoding="utf-8") as f:
            print(f.read().rstrip())
    else:
        print("FAIL gui selftest: no selftest.log")
        code = code or 1
    return code


STEPS = {"compile": [step_compile], "themes": [step_themes], "slots": [step_slots], "form": [step_form],
         "preview": [step_preview], "serve": [step_serve], "gui": [step_gui],
         "quick": [step_compile, step_themes, step_slots, step_form, step_preview, step_serve, step_gui], "build": [step_build], "bundle": [step_bundle]}


def main(argv):
    names = argv[1:] or ["quick"]
    for n in names:
        if n not in STEPS:
            sys.exit("unknown step '%s'; steps: %s" % (n, ", ".join(STEPS)))
    for n in names:
        for fn in STEPS[n]:
            bad = fn()
            print("--- %s: %s" % (fn.__name__[5:], "pass" if not bad else "%d failed" % bad))
            if bad:
                return bad
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
