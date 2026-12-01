"""Packs the theme builder as a folder anyone can unzip and run: data/dist/KakaoThemeBuilder/ and
data/dist/KakaoThemeBuilder.zip. The folder holds ThemeBuilder.exe (the WPF editor window, self-contained: no
.NET to install; WPF's few native DLLs beside it), kakaotheme/ (the Python builder it calls: the .py files and MainActivity.java) and a
short bilingual read-me. Python, the JDK and the Android tools are not in it: the app's setup
downloads them into the folder's own data/ on first use, so the zip stays small and nothing leaves the folder.
Run: python -I tools/publish.py   (needs the .NET SDK; the old dist folder is replaced)"""
import glob, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "data", "dist")
OUT = os.path.join(DIST, "KakaoThemeBuilder")

README = """읽어주세요 / READ ME

[한국어]
1. 이 폴더를 원하는 곳에 풀어 두세요 (바탕화면, 문서 등 어디든 됩니다).
2. ThemeBuilder.exe 를 실행하세요.
3. 첫 화면 ‘준비물’에서 [모두 설치]를 누르세요. 필요한 프로그램이 이 폴더 안의 data 폴더로만 내려받아집니다 (컴퓨터의 다른 곳은 건드리지 않음).
4. 화면 안내대로 이름, 색, 그림을 채우고 [APK 만들기]를 누르면 카카오톡 테마 앱 파일(APK)이 만들어집니다.
5. 만든 파일과 작업 내용은 모두 data 폴더에 있습니다. 폴더째 옮기거나 지우면 깔끔하게 정리됩니다.
* 인터넷이 필요한 것은 3번 단계뿐입니다. kakaotheme 폴더는 지우지 마세요.

[English]
1. Unzip this folder anywhere you like (Desktop, Documents, a USB stick).
2. Run ThemeBuilder.exe.
3. On the first screen, Requirements, press [Install everything]. What is needed is downloaded into the data folder inside this folder only; nothing else on your PC is touched.
4. Follow the screens: fill in the name, colours and pictures, then press [Build APK] to get your KakaoTalk theme app file (APK).
5. The APK and all your work live in the data folder. Move or delete the whole folder and everything goes with it.
* The internet is needed for step 3 only. Do not delete the kakaotheme folder.
"""


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    # No IncludeNativeLibrariesForSelfExtract: with it the exe unpacks WPF's native DLLs into
    # %TEMP%\.net on first start; without it they sit beside the exe and nothing leaves the folder.
    subprocess.run(["dotnet", "publish", os.path.join(ROOT, "gui", "ThemeBuilder"), "-c", "Release", "-r", "win-x64",
                    "--self-contained", "true", "-p:PublishSingleFile=true", "-o", OUT], check=True)
    for pdb in glob.glob(os.path.join(OUT, "*.pdb")):
        os.remove(pdb)
    code = os.path.join(OUT, "kakaotheme")
    os.makedirs(code)
    src = os.path.join(ROOT, "kakaotheme")
    for f in glob.glob(os.path.join(src, "*.py")) + [os.path.join(src, "MainActivity.java")]:
        shutil.copy2(f, code)
    with open(os.path.join(OUT, "읽어주세요 README.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:   # a BOM so Notepad reads the Korean
        f.write(README)
    zipped = shutil.make_archive(OUT, "zip", root_dir=DIST, base_dir="KakaoThemeBuilder")
    print("folder", os.path.relpath(OUT, ROOT))
    print("zip   ", os.path.relpath(zipped, ROOT), "%.1f MB" % (os.path.getsize(zipped) / 1048576))


if __name__ == "__main__":
    sys.exit(main())
