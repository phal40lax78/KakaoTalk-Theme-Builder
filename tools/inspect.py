import struct, sys, subprocess, pathlib

root = pathlib.Path(sys.argv[1])
apk = sys.argv[2]
aapt = sys.argv[3]

def png_info(p):
    b = p.read_bytes()
    w, h = struct.unpack(">II", b[16:24])
    depth, ctype = b[24], b[25]
    i, np = 8, None
    while i < len(b):
        ln = struct.unpack(">I", b[i:i+4])[0]
        typ = b[i+4:i+8]
        data = b[i+8:i+8+ln]
        if typ == b"npTc":
            nx, ny = data[1], data[2]
            xs = struct.unpack(">%dI" % nx, data[32:32+4*nx])
            ys = struct.unpack(">%dI" % ny, data[32+4*nx:32+4*nx+4*ny])
            pad = struct.unpack(">4i", data[12:28])
            np = dict(stretchX=xs, stretchY=ys, pad_lrtb=pad)
        i += 12 + ln
    return w, h, depth, ctype, np

for p in sorted(root.rglob("*.png")):
    w, h, d, c, np = png_info(p)
    rel = p.relative_to(root).as_posix()
    print(f"{rel}\t{w}x{h}\tct={c}\t{np or ''}")

print("\n==== XML ====")
for p in sorted(root.rglob("*.xml")):
    rel = p.relative_to(root).as_posix()
    if rel == "AndroidManifest.xml":
        continue
    out = subprocess.run([aapt, "dump", "xmltree", apk, rel], capture_output=True, text=True, encoding="utf-8").stdout
    print(f"--- {rel}\n{out}")
