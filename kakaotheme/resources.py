"""Stages the APK's res/ folder and AndroidManifest.xml.
Reads the theme (manifest.load), the cut 9-patches in the build's cut/ and the icons in its icons/,
the grounds from the theme's sources; the XML text comes from contract.py.
Writes <build>/stage/: AndroidManifest.xml, res/values/colors.xml, res/values*/strings.xml,
res/color/ (the selectors), res/drawable/ (the XML drawables), res/drawable-xxhdpi/ (9-patches,
icons, grounds), res/drawable-sw600dp-xxxhdpi/ (the tablet tab icons)."""
import glob, os, shutil
from . import contract
from .ground import ground


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def stage(theme, build, stage_dir):
    if os.path.isdir(stage_dir):
        shutil.rmtree(stage_dir)
    res = os.path.join(stage_dir, "res")
    v = theme["version"]
    write(os.path.join(stage_dir, "AndroidManifest.xml"), contract.MANIFEST % (theme["package"], v[0], v[1]))
    for loc, name in theme["title"].items():
        write(os.path.join(res, "values" + ("-" + loc if loc else ""), "strings.xml"),
              '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="app_name">%s</string>\n'
              '    <string name="theme_title">%s</string>\n</resources>\n' % (name, name))   # theme_title: what Kakao's theme list shows
    lines = ["<?xml version=\"1.0\" encoding=\"utf-8\"?>", "<resources>"]
    for k in contract.COLOR_KEYS:
        c = theme["palette"][theme["colors"][k]][1:]
        lines.append('    <color name="%s">#%s</color>' % (k, c if len(c) == 8 else "FF" + c))
    lines.append("</resources>\n")
    write(os.path.join(res, "values", "colors.xml"), "\n".join(lines))
    for k, (normal, pressed, state) in contract.SELECTORS.items():
        write(os.path.join(res, "color", k + ".xml"),
              '<?xml version="1.0" encoding="utf-8"?>\n<selector xmlns:android="http://schemas.android.com/apk/res/android">\n'
              '    <item android:%s="true" android:color="@color/%s"/>\n'
              '    <item android:color="@color/%s"/>\n</selector>\n' % (state, pressed, normal))
    for k, xml in contract.drawables().items():
        write(os.path.join(res, "drawable", k + ".xml"), contract.XML_HEAD + xml)
    xx = os.path.join(res, "drawable-xxhdpi")
    sw = os.path.join(res, "drawable-sw600dp-xxxhdpi")
    os.makedirs(xx), os.makedirs(sw)
    for f in glob.glob(os.path.join(build, "cut", "*.9.png")):
        shutil.copy(f, xx)
    for f in glob.glob(os.path.join(build, "icons", "*.png")):
        n = os.path.basename(f)
        if n.endswith("_tablet.png"):
            shutil.copy(f, os.path.join(sw, n.replace("_tablet.png", ".png")))
        else:
            shutil.copy(f, xx)
    g = theme["grounds"]
    for n in contract.GROUND_NAMES:
        ground(g[n], *contract.GROUND_SIZE, g["anchor"]).save(os.path.join(xx, n + ".png"))

