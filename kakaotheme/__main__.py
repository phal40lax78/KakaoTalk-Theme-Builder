"""Command line of the builder: `build <theme dir> [--no-install]`.
Loads the theme, cuts the bubbles and the icons, stages res/, builds and signs the APK and dumps
its resources; outputs go to data/build/<theme name>/ (cut/, icons/, stage/,
<name>.apk, resources.txt). Installs over adb when a device is attached, unless --no-install.
Run: python -I kakaotheme/__main__.py build themes/anomaly --no-install
(the path insert below stands in for the cwd that -I drops, so this works from any directory)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kakaotheme import apk, icons, ninepatch, resources
from kakaotheme.manifest import load


def main(argv):
    if len(argv) < 3 or argv[1] != "build":
        sys.exit("usage: python -I kakaotheme/__main__.py build <theme dir> [--no-install]")
    theme = load(argv[2])
    build = os.path.join(apk.DATA, "build", theme["name"])
    stage = os.path.join(build, "stage")
    out = os.path.join(build, theme["name"] + ".apk")
    ninepatch.run(theme, os.path.join(build, "cut"))
    icons.run(theme, os.path.join(build, "icons"))
    resources.stage(theme, build, stage)
    apk.build(theme, stage, out)
    apk.dump_resources(out, os.path.join(build, "resources.txt"))
    if "--no-install" not in argv:
        apk.install(out)


if __name__ == "__main__":
    main(sys.argv)
