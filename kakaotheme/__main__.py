"""Command line of the builder:
  build <theme dir> [--no-install] [--progress] [--target-sdk N]   loads the theme, cuts the bubbles and the icons,
      stages res/, builds and signs the APK and dumps its resources; outputs go to
      data/build/<name>/ (cut/, icons/, stage/, <name>.apk, resources.txt), the name being the form's
      id, or for a hand-made theme the folder's name. Installs over adb
      when a device is attached, unless --no-install. --progress prints "@step n/6 <name>" before
      each of form, bubbles, icons, resources, package and (after any install) done. The manifest's
      targetSdkVersion is N, default contract.TARGET_SDK (33, what the phone has run).
  bundle <theme dir> [--target-sdk N] [--progress]   the same steps, but the package is the Google
      Play upload file data/build/<name>/<name>.aab (apk.bundle), signed with the theme's key; N defaults
      to contract.PLAY_TARGET_SDK and a lower one is refused (Play would reject it). Installs nothing.
  install <theme dir>                installs the theme's APK on every attached phone, building it first
      when it is missing or older than form.json, theme.json or anything in src/. Exit 3: no device
      attached; 4: only devices that have not allowed this PC (unauthorized).
  serve                              the preview worker of the GUI (serve.py): JSON lines on stdin and
      stdout until stdin closes
  info <theme dir>                   one line of JSON: the theme's load result, APK path and its four
      picture slots (home, chat, profile, launcher); exit 0 even for an invalid theme
  slot <theme dir> <slot> <image>    puts an image into a slot (copied to src/, theme.json edited
      in place) and prints the same JSON; fails with the old theme.json kept when the edit breaks
      a valid theme
  form <verb> ...                    the novice form (form.py): new, state, set, put, preset, preview;
      each prints the form's state as one line of JSON. A folder with a form.json is built from it:
      build compiles it to theme.json first and stops on the form's errors
Run: python -I kakaotheme/__main__.py build themes/anomaly --no-install
(the path insert below stands in for the cwd that -I drops, so this works from any directory)
info and slot need no Pillow/numpy: those are imported by build only."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kakaotheme import contract, slots

USAGE = ("usage: python -I kakaotheme/__main__.py build <theme dir> [--no-install] [--progress] [--target-sdk N]\n"
         "       python -I kakaotheme/__main__.py bundle <theme dir> [--target-sdk N] [--progress]\n"
         "       python -I kakaotheme/__main__.py install <theme dir>\n"
         "       python -I kakaotheme/__main__.py serve\n"
         "       python -I kakaotheme/__main__.py info <theme dir>\n"
         "       python -I kakaotheme/__main__.py slot <theme dir> <home|chat|profile|launcher> <image file>\n"
         "       python -I kakaotheme/__main__.py form <new|state|set|put|preset|preview> ...  (see form.py)")


def report(d):
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(d, ensure_ascii=False))


def target_sdk(argv, default):
    """The value after --target-sdk, `default` without the flag; anything but an integer stops with the usage."""
    if "--target-sdk" not in argv:
        return default
    i = argv.index("--target-sdk") + 1
    if i >= len(argv) or not (argv[i].isascii() and argv[i].isdigit()) or int(argv[i]) < 21:   # 21: the manifest's minSdk
        sys.exit(USAGE)
    return int(argv[i])


def stage_theme(argv, sdk):
    """The steps build and bundle share, up to the staged resources: (theme, build folder, stage folder)."""
    from kakaotheme import apk, icons, ninepatch, resources
    from kakaotheme.manifest import load

    def step(n, name):   # the GUI's progress bar reads these lines
        if "--progress" in argv:
            print("@step %d/6 %s" % (n, name), flush=True)

    step(1, "form")
    if os.path.isfile(os.path.join(argv[2], "form.json")):
        from kakaotheme import form
        form.build_ready(argv[2])   # theme.json is generated from the form, never edited
    theme = load(argv[2])
    if os.path.isfile(os.path.join(argv[2], "form.json")):
        theme["name"] = form.app_id(argv[2])   # the form's id, whatever the folder is called (install looks there)
    build = os.path.join(apk.DATA, "build", theme["name"])
    stage = os.path.join(build, "stage")
    step(2, "bubbles")
    ninepatch.run(theme, os.path.join(build, "cut"))
    step(3, "icons")
    icons.run(theme, os.path.join(build, "icons"))
    step(4, "resources")
    resources.stage(theme, build, stage, sdk)
    step(5, "package")
    return theme, build, stage


def build(argv):
    from kakaotheme import apk
    theme, build, stage = stage_theme(argv, target_sdk(argv, contract.TARGET_SDK))
    out = os.path.join(build, theme["name"] + ".apk")
    apk.build(theme, stage, out)
    apk.dump_resources(out, os.path.join(build, "resources.txt"))
    if "--no-install" not in argv:
        apk.install(out)
    if "--progress" in argv:
        print("@step 6/6 done", flush=True)


def bundle(argv):
    from kakaotheme import apk
    sdk = target_sdk(argv, contract.PLAY_TARGET_SDK)
    if sdk < contract.PLAY_TARGET_SDK:
        sys.exit("--target-sdk %d is below %d, which Google Play requires; it would reject the bundle"
                 % (sdk, contract.PLAY_TARGET_SDK))
    theme, build, stage = stage_theme(argv, sdk)
    apk.bundle(theme, stage, os.path.join(build, theme["name"] + ".aab"))
    if "--progress" in argv:
        print("@step 6/6 done", flush=True)


def stale(d, out):
    """Whether the APK `out` has to be built again: it is missing, or older than the theme's form.json,
    theme.json or any file in src/."""
    if not os.path.isfile(out):
        return True
    made = os.path.getmtime(out)
    srcs = [os.path.join(d, "form.json"), os.path.join(d, "theme.json")]
    for root, _, names in os.walk(os.path.join(d, "src")):
        srcs += [os.path.join(root, n) for n in names]
    return any(os.path.isfile(p) and os.path.getmtime(p) > made for p in srcs)


def install(argv):
    """Builds the theme if its APK is stale, installs it, exits 3 with no device and 4 with only
    unauthorized ones (the phone has to tap Allow on its screen)."""
    from kakaotheme import apk, form
    name = form.app_id(argv[2])   # a form is built under its id, which its folder's name may not be
    out = os.path.join(apk.DATA, "build", name, name + ".apk")
    if stale(argv[2], out):
        build([argv[0], "build", argv[2], "--no-install"] + (["--progress"] if "--progress" in argv else []))
    found = apk.install(out)
    if not any(state == "device" for _, state in found):
        sys.exit(4 if any(state == "unauthorized" for _, state in found) else 3)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd in ("build", "bundle", "info", "install") and len(argv) >= 3:
        if cmd == "build":
            build(argv)
        elif cmd == "bundle":
            bundle(argv)
        elif cmd == "install":
            install(argv)
        else:
            report(slots.info(argv[2]))
    elif cmd == "serve":
        from kakaotheme import serve
        serve.run()
    elif cmd == "form":
        from kakaotheme import form
        report(form.run(argv[2:]))
    elif cmd == "slot" and len(argv) == 5:
        report(slots.put(argv[2], argv[3], argv[4]))
    else:
        sys.exit(USAGE)


if __name__ == "__main__":
    main(sys.argv)
