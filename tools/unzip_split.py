import sys, zipfile, pathlib

src = pathlib.Path(sys.argv[1])
dst = pathlib.Path(sys.argv[2])
with zipfile.ZipFile(src) as z:
    for i in z.infolist():
        print(f"{i.file_size:>9}  {i.filename}")
    z.extractall(dst)
