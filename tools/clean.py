"""Removes build leftovers: data/build/ (every theme's cut/, icons/, stage/ and APK), data/preview/
(the phone views the preview draws, and the anomaly preview sheets), the checks' own throwaway
folders data/test/slots, form, preview, serve and gui, and every __pycache__/ in the repo. Keeps data/tools/ (JDK,
keystore), data/ref/, data/history/ and the rest of data/test/ (the design docs live in
data/test/design/). The next build starts from scratch. Run: python -I tools/clean.py"""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Never all of data/test/: its design/ folder holds the design docs, which are not rebuilt.
gone = [os.path.join(ROOT, "data", n) for n in ("build", "preview")]
gone += [os.path.join(ROOT, "data", "test", n) for n in ("slots", "form", "preview", "serve", "gui")]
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
