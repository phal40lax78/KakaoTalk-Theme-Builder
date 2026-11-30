"""The repo's checks, headless: python -I tests/check.py [step ...] (TESTING.md "Running the checks").
Runs the steps named, in order, from the repo root whatever the current folder, and stops at the
first that fails; the exit code is that step's count of failures, 0 when all pass. No step named
is `quick`.
  compile  every .py in kakaotheme/, tools/ and tests/ compiles (Tier 0)
  themes   every themes/<name>/theme.json loads and checks against the contract (Tier 0)
  quick    compile, themes: what CI runs (Tier 0)
  build    builds every theme's APK into data/build/<name>/, installing nothing (Tier 1: the
           Android SDK and the JDK in data/tools/, ask first)"""
import glob, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)   # -I drops the cwd and the script's folder; the package lives at the root


def themes():
    return sorted(d for d in glob.glob(os.path.join(ROOT, "themes", "*")) if os.path.isfile(os.path.join(d, "theme.json")))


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
        art = os.path.isdir(os.path.join(d, "src"))   # private art: absent from a public checkout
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


STEPS = {"compile": [step_compile], "themes": [step_themes], "quick": [step_compile, step_themes], "build": [step_build]}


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
