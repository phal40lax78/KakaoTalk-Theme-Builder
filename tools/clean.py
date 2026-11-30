"""Removes build leftovers: data/build/ (every theme's cut/, icons/, stage/ and APK) and every
__pycache__/ in the repo. Keeps data/tools/ (JDK, keystore), data/ref/, data/history/ and
data/preview/. The next build starts from scratch. Run: python -I tools/clean.py"""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

gone = [os.path.join(ROOT, "data", "build")]
for d, subs, _ in os.walk(ROOT):
    if ".git" in subs:
        subs.remove(".git")
    if "data" in subs and d == ROOT:
        subs.remove("data")
    if "__pycache__" in subs:
        subs.remove("__pycache__")
        gone.append(os.path.join(d, "__pycache__"))
for p in gone:
    if os.path.isdir(p):
        shutil.rmtree(p)
        print("removed", os.path.relpath(p, ROOT))
