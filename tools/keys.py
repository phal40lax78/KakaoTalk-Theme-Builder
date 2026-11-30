import re, sys, json, pathlib

# usage: keys.py <aapt-dump.txt> <suffix-to-strip>  -> JSON {colors:{name:#AARRGGBB}, drawables:[...], others:[type/name]}
txt = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
suffix = sys.argv[2] if len(sys.argv) > 2 else ""
colors, drawables, others = {}, set(), set()
pat = re.compile(r"^\s+resource 0x[0-9a-f]+ [\w.]+:(\w+)/(\w+): t=0x(\w\w) d=0x([0-9a-f]{8})", re.M)
for typ, name, t, d in pat.findall(txt):
    if suffix and name.endswith(suffix):
        name = name[: -len(suffix)]
    if typ == "color":
        if t in ("1c", "1d", "1e", "1f"):
            colors[name] = "#" + d.upper()
        else:
            colors.setdefault(name, "(selector xml)")
    elif typ == "drawable":
        drawables.add(name)
    else:
        others.add(f"{typ}/{name}")
print(json.dumps({"colors": colors, "drawables": sorted(drawables), "others": sorted(others)}, indent=1))
