"""Finds the Android tools and turns a staged theme into a signed APK.
Tools: the Android SDK (build-tools 33.0.2, platform-tools, android-33-ext4) in data/tools/android-sdk/
  when it has build-tools 33.0.2 (the builder's step 0 puts it there), else the one in
  %LOCALAPPDATA%/Android/Sdk (the dev machine); the portable JDK in data/tools/jdk-*/ (unzipped from the Microsoft OpenJDK 21 zip).
Steps: aapt2 compile + link against the SDK's android.jar, javac + d8 for MainActivity.java,
  zipalign, apksigner with a keystore made on first run (the manifest's `signing`; its password
  in <keystore>.pass, see password_file),
  aapt dump resources into <build>/resources.txt, adb install -r when a device is attached.
bundle() makes the Google Play upload file instead: aapt2 link --proto-format, the same dex, a base module
  zipped by hand, bundletool build-bundle (the jar fetched into data/tools/ on first use, SHA-256 checked),
  jarsigner with the same keystore.
Reads <build>/stage/ (resources.py); writes <build>/stage/build/ and <build>/<theme name>.apk or .aab."""
import glob, os, subprocess, sys
from . import contract

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the project root
DATA = os.path.join(ROOT, "data")
_OWN_SDK = os.path.join(DATA, "tools", "android-sdk")
SDK = _OWN_SDK if os.path.isfile(os.path.join(_OWN_SDK, "build-tools", "33.0.2", "aapt2.exe")) else (
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"))
BT = os.path.join(SDK, "build-tools", "33.0.2")
ANDROID_JAR = os.path.join(SDK, "platforms", "android-33-ext4", "android.jar")
ADB = os.path.join(SDK, "platform-tools", "adb.exe")


def jdk():
    found = glob.glob(os.path.join(DATA, "tools", "jdk-*"))
    if not found:
        sys.exit("no JDK in data/tools/; unzip the Microsoft OpenJDK zip there")
    return found[0]


def run(*cmd, **kw):
    print(" ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd))[:200])
    subprocess.run(cmd, check=True, **kw)


def password_file(keystore):
    """The keystore's password lives beside it in <keystore>.pass, local like the keystore, never
    in theme.json; both tools read it by file, so it is never on a command line or in the log.
    With neither file there, a random one is made for the keystore made next. A keystore without
    its .pass cannot be opened: stop rather than make a new key, which would refuse updates."""
    pw = keystore + ".pass"
    if not os.path.isfile(pw):
        if os.path.isfile(keystore):
            sys.exit("%s has no password file %s; put its password there, one line" % (keystore, pw))
        import secrets
        os.makedirs(os.path.dirname(keystore), exist_ok=True)
        with open(pw, "w", encoding="ascii", newline="") as f:
            f.write(secrets.token_urlsafe(24))
    return pw


def _compile_link(stage_dir, out, linked, *flags):
    """aapt2 compile of the staged res/ and link into `linked`, the R.java beside it in `out`; `flags` are
    link's own (--proto-format for a bundle)."""
    compiled = os.path.join(out, "res.zip")
    run(os.path.join(BT, "aapt2.exe"), "compile", "--dir", os.path.join(stage_dir, "res"), "-o", compiled)
    run(os.path.join(BT, "aapt2.exe"), "link", "-o", linked, "-I", ANDROID_JAR,
        "--manifest", os.path.join(stage_dir, "AndroidManifest.xml"), "--java", out, *flags, compiled)


def _dex(pkg, out, java, env):
    """MainActivity.java and R.java compiled to <out>/classes.dex."""
    src = os.path.join(out, "MainActivity.java")
    with open(src, "w", encoding="utf-8", newline="") as f:
        f.write(contract.activity_source(pkg))
    classes = os.path.join(out, "classes")
    os.makedirs(classes)
    run(os.path.join(java, "javac.exe"), "--release", "8", "-Xlint:-options", "-cp", ANDROID_JAR, "-d", classes,
        src, os.path.join(out, *pkg.split("."), "R.java"), env=env)
    # d8.bat passes -Djava.ext.dirs, which JDK 9+ refuses; call its jar directly
    run(os.path.join(java, "java.exe"), "-cp", os.path.join(BT, "lib", "d8.jar"), "com.android.tools.r8.D8",
        "--release", "--min-api", "21", "--lib", ANDROID_JAR, "--output", out,
        *glob.glob(os.path.join(classes, *pkg.split("."), "*.class")), env=env)


def _keystore(theme, java, env):
    """The keystore's password file, the keystore made first when it is missing."""
    sign = theme["signing"]
    pw = password_file(sign["keystore"])
    if not os.path.isfile(sign["keystore"]):
        run(os.path.join(java, "keytool.exe"), "-genkeypair", "-keystore", sign["keystore"],
            "-storepass:file", pw, "-alias", sign["alias"], "-keyalg", "RSA", "-keysize", "2048",
            "-validity", "10000", "-dname", "CN=%s theme" % theme["name"], env=env)
    return pw


def build(theme, stage_dir, apk):
    pkg = theme["package"]
    sign = theme["signing"]
    java = os.path.join(jdk(), "bin")
    out = os.path.join(stage_dir, "build")
    os.makedirs(out)
    env = dict(os.environ, JAVA_HOME=jdk(), PATH=java + os.pathsep + os.environ["PATH"])
    unsigned = os.path.join(out, "unsigned.apk")
    _compile_link(stage_dir, out, unsigned)
    _dex(pkg, out, java, env)
    run(os.path.join(java, "jar.exe"), "--update", "--file", unsigned, "-C", out, "classes.dex", env=env)
    aligned = os.path.join(out, "aligned.apk")
    run(os.path.join(BT, "zipalign.exe"), "-f", "-p", "4", unsigned, aligned)
    pw = _keystore(theme, java, env)
    run(os.path.join(BT, "apksigner.bat"), "sign", "--ks", sign["keystore"], "--ks-pass", "file:" + pw,
        "--ks-key-alias", sign["alias"], "--out", apk, aligned, env=env)
    run(os.path.join(BT, "apksigner.bat"), "verify", "--print-certs", apk, env=env)
    print(apk, os.path.getsize(apk) // 1024, "KB")


BUNDLETOOL = "bundletool-all-1.18.3.jar"
BUNDLETOOL_SHA256 = "a099cfa1543f55593bc2ed16a70a7c67fe54b1747bb7301f37fdfd6d91028e29"


def bundletool():
    """Path of the bundletool jar in data/tools/, fetched on first use from its GitHub release and
    refused when its SHA-256 is not the pinned one."""
    path = os.path.join(DATA, "tools", BUNDLETOOL)
    if not os.path.isfile(path):
        import hashlib, urllib.request
        url = "https://github.com/google/bundletool/releases/download/1.18.3/" + BUNDLETOOL
        print("fetching", url)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "kakaotheme-builder"})) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != BUNDLETOOL_SHA256:
            sys.exit("%s does not match its SHA-256; not saved" % BUNDLETOOL)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".part", "wb") as f:   # renamed only when whole: a cut-off write is never taken as the jar
            f.write(data)
        os.replace(path + ".part", path)
    return path


def bundle(theme, stage_dir, aab):
    """The Play upload file: the theme as an Android App Bundle, signed with the theme's own key (which
    becomes the Play upload key; Play App Signing re-signs what users get). aapt2 links to proto format,
    which bundletool wants as the base module: the manifest under manifest/, the dex under dex/, what
    aapt2 wrote besides res/ and resources.pb under root/."""
    import zipfile
    pkg = theme["package"]
    sign = theme["signing"]
    java = os.path.join(jdk(), "bin")
    out = os.path.join(stage_dir, "build")
    os.makedirs(out)
    env = dict(os.environ, JAVA_HOME=jdk(), PATH=java + os.pathsep + os.environ["PATH"])
    proto = os.path.join(out, "proto.apk")
    _compile_link(stage_dir, out, proto, "--proto-format")
    _dex(pkg, out, java, env)
    base = os.path.join(out, "base.zip")
    with zipfile.ZipFile(proto) as src, zipfile.ZipFile(base, "w", zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            if name.endswith("/"):
                continue
            where = ("manifest/AndroidManifest.xml" if name == "AndroidManifest.xml" else
                     name if name == "resources.pb" or name.startswith("res/") else "root/" + name)
            dst.writestr(where, src.read(name))
        dst.write(os.path.join(out, "classes.dex"), "dex/classes.dex")
    if os.path.isfile(aab):
        os.remove(aab)
    run(os.path.join(java, "java.exe"), "-jar", bundletool(), "build-bundle", "--modules=" + base,
        "--output=" + aab, env=env)
    pw = _keystore(theme, java, env)
    run(os.path.join(java, "jarsigner.exe"), "-keystore", sign["keystore"], "-storepass:file", pw,
        "-sigalg", "SHA256withRSA", "-digestalg", "SHA-256", aab, sign["alias"], env=env)
    # jarsigner -verify exits 0 on an unsigned jar too; only its "jar verified." line says it is signed
    v = subprocess.run([os.path.join(java, "jarsigner.exe"), "-verify", aab], capture_output=True, text=True, env=env)
    if v.returncode or "jar verified." not in v.stdout:
        sys.exit("jarsigner did not verify %s:\n%s%s" % (aab, v.stdout, v.stderr))
    print(aab, os.path.getsize(aab) // 1024, "KB")


def dump_resources(apk, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        run(os.path.join(BT, "aapt.exe"), "dump", "resources", apk, stdout=f)


def parse_devices(text):
    """[(serial, state)] of `adb devices` output: the lines after its header (a daemon start-up message
    can come before it). The state is device, unauthorized, offline..."""
    lines = text.splitlines()
    start = next((i + 1 for i, l in enumerate(lines) if l.startswith("List of devices")), len(lines))
    return [tuple(l.split()[:2]) for l in lines[start:] if len(l.split()) >= 2]


def devices():
    return parse_devices(subprocess.run([ADB, "devices"], capture_output=True, text=True).stdout)


def install(apk):
    """adb install -r on every attached device (the phone and the tablet); returns the device list, so a
    caller can tell no device from a phone that has not allowed this PC (state unauthorized)."""
    found = devices()
    serials = [s for s, state in found if state == "device"]
    if not serials:
        # the old wizard looks for this text; a listed but unusable device (unauthorized) is added after it
        print("no device attached; skipped install" + "".join(" (%s %s)" % d for d in found))
    for s in serials:
        run(ADB, "-s", s, "install", "-r", apk)
    return found
