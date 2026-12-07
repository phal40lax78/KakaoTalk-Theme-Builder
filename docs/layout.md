# Project layout

Where everything is: the repo map, every command, the `data/` folders.
The [README](../README.md) is the front door; this file is the reference.

## Documents

- [kakao-theme-needs.md](kakao-theme-needs.md) lists what the APK must
  contain: the 61 colours, the bubble shape and every image. It is the
  current spec.
- [kakao-theme.md](kakao-theme.md) is the first concept, PHONE CANON. Its
  colours and bubble shape are superseded by the needs file.
- [kakao-anomaly.md](kakao-anomaly.md) is a second, light theme after the
  Anomaly sphere in Arcane season 2. Ground, bubbles, icons and colours
  designed and built into an APK.
- [../CHANGELOG.md](../CHANGELOG.md) what changed,
  [../TESTING.md](../TESTING.md) how a change is checked
  (`python -I tests/check.py quick`),
  [../FUTURE_WORK.md](../FUTURE_WORK.md) open problems,
  [../DEFERRED.md](../DEFERRED.md) what was knowingly left.

## Repo map

### kakaotheme/

`kakaotheme/` is the theme builder: the KakaoTalk 26.10 contract
(`contract.py`: colour keys, selectors, XML drawables, image names and
sizes, manifest, `MainActivity.java` as the launcher entry) and the generic
steps:

- `manifest.py` loads and checks a theme.
- `ninepatch.py` cuts the bubbles.
- `icons.py` cuts the icons.
- `ground.py` makes the grounds.
- `resources.py` stages `res/`.
- `apk.py` builds, signs and installs, and makes the Play bundle.
- `slots.py` is the picture slots (`info`, `slot`).
- `form.py` is the form engine (`form.json` to `theme.json`).
- `preview.py` draws the phone views.
- `serve.py` is the editor's worker.

It holds no theme values. It needs the Android SDK and the portable JDK in
`data/tools/`. Run it from anywhere; the commands are below.

### gui/ThemeBuilder/

`gui/ThemeBuilder/` is the theme editor (WPF, .NET 10 SDK), Korean with an
English toggle. Drop pictures on the phone, click to colour: one window
whose phone preview is the editor. Pointing outlines what an element sets,
and everything that shares it. It keeps one `serve` worker and holds no
theme rules.

- A palette strip and popovers set the colours and the bubbles, and
  Fine-tune drags a bubble picture's stretch band and text box.
- Apps (the phone's app screen, with the theme's icon), Home, Chat and Lock
  screen pills switch the phone's screen; the `<` of Home also leads to the
  lock screen and back.
- Edits go to a working copy in `data/work/`; Save writes the theme folder,
  Save As makes a new theme. A folder with only a hand-made `theme.json`
  opens converted and saves as a form theme.
- The toolbar has the app icon (a drop zone), the theme's name and menu
  (saved themes, New, Open, Save, Save As, Info), a chip that fetches
  Python, Java and the Android tools into `data/tools/` on its own (the
  Android licence is asked, never assumed), and the Build and Phone
  buttons.
- `data/settings.json` keeps the language, the theme to reopen and the
  licence answer.
- `ThemeBuilder.exe --selftest <copy of a theme>` runs its checks without a
  window.
- Run it with the **GUI** task or
  `dotnet run --project gui/ThemeBuilder -c Release`; it builds into
  `data/gui/`.
- Its words are in `Loc.cs`, which `tests/check.py gui` audits.

### themes/

`themes/<name>/` is one theme: `theme.json` (palette, colour map, bubble and
icon cut recipes, grounds, signing) and `src/`, the generated source PNGs.

- `themes/anomaly/` is the anomaly theme. Its `src/` is kept local and not
  in the repo: the anomaly art is generated from Arcane frames, so it stays
  personal. A clone has the recipe, not the art, and cannot build the
  anomaly theme without its own `src/`.
- `themes/sample/` is a form theme (`form.json`, dark preset, no pictures),
  so a clone has one theme it can build.

### tools/

- `publish.py` packs the editor for handing out into
  `data/dist/KakaoThemeBuilder/` and its zip.
- `preview.py` renders the mockups into `data/preview/`.
- `anomaly_point.py` draws the generated bubble pane's points out longer and
  grows a thorn mid-side (`you6_pale_b` to `you8_a`) in
  `themes/anomaly/src/`.
- `anomaly_bubble.py` lays the ground's cell membrane on that pane's rim
  (`you8_a` to `you8_b`, the one the theme cuts).
- `anomaly_ground.py` composites the anomaly grounds (`bg11_c`, `bg11_d`)
  from the generated `bg12_a` and `bg3_a` into `themes/anomaly/src/`.
- `anomaly_lock.py` makes the lock screen's ground (`lock2_a.png`) from
  the top square of `bg1_c`.
- `anomaly_preview.py` renders the anomaly theme into
  `data/preview/anomaly/` on the generated ground image from
  `themes/anomaly/src/` (needs the build's `cut/` and `icons/` first).
- `inspect.py` prints PNG and 9-patch info and the decoded XML of an
  unpacked APK.
- `unzip_split.py` extracts a split APK.
- `keys.py` turns an `aapt dump resources` file into colours and drawable
  names.
- `clean.py` removes `data/build/`, `data/preview/`, the checks' own
  folders `data/test/slots`, `form`, `preview`, `serve` and `gui`, and every
  `__pycache__/`.
- `backup.py` pushes what this repo leaves out (every theme's `src/`,
  `data/history/`, the keystores and their `.pass`) to a private repo,
  through its own git folder `data/private.git`. It never records a
  deletion and restore never overwrites.
  - First time: `python -I tools/backup.py --remote <private repo URL>`.
  - After new art or a new theme's first build: `python -I tools/backup.py`.
  - On a fresh clone: `python -I tools/backup.py restore`.

### tests/ and .vscode/

- `tests/check.py` runs the checks headless
  ([TESTING.md](../TESTING.md)).
- `.github/workflows/test.yml` runs `quick` on windows-latest with Python
  3.12, Pillow, numpy and the .NET 10 SDK.
- `.vscode/tasks.json` holds the Check, Build, Build and install, GUI,
  Publish, Preview and Clean tasks.

## Commands

Run from anywhere with `python -I kakaotheme/__main__.py <verb> ...`.

### build

`build <theme dir> [--no-install] [--progress] [--target-sdk N]` needs the Android SDK and
the portable JDK in `data/tools/`. It cuts, stages and builds into
`data/build/<theme>/` (`cut/`, `icons/`, `stage/`, `<theme>.apk`,
`resources.txt`) and installs over adb when a device is attached, unless
`--no-install`. `--progress` prints `@step n/6 <name>` before each step.
A folder with a `form.json` is compiled to `theme.json` first, and the
build stops on the form's errors. `--target-sdk N` sets the manifest's
`targetSdkVersion` (default 33, what the phone has run).

### bundle

`bundle <theme dir> [--target-sdk N] [--progress]` makes the Google Play
upload file, `data/build/<theme>/<theme>.aab`, by the same steps as `build`
and installs nothing. The target defaults to 36, Google Play's floor since
2026-08-31 (`contract.PLAY_TARGET_SDK`; Play raises it each August), and a
lower `N` is refused. The bundle is signed with the theme's own keystore,
which becomes the Play upload key (Play App Signing keeps the key users'
phones see). It needs `bundletool`, fetched into `data/tools/` on first use.

### info and slot

`info <theme dir>` prints a theme's check result and its four picture slots
(home and chat ground, profile photo, launcher icon) as one line of JSON.
`slot <theme dir> <slot> <image>` copies an image into the theme's `src/`
and points that slot at it, editing `theme.json` in place (`slots.py`).

### form

`form <verb> <theme dir> ...` (`new`, `create`, `state`, `set`, `put`,
`preset`, `preview`) edits a form theme's `form.json` and prints its state
(`form.py`).

- `form.json` holds what the editor asks for (titles, 13 colour roles,
  bubble style, optional pictures), and `build` compiles it to `theme.json`
  first.
- `form create <parent> [title]` makes a theme whose id comes from the
  title.
- `form preview` draws the phone's views (`preview.py`: home, chat, lock,
  apps, bubbles) into `data/preview/<theme>/`, each a PNG and a
  `<view>.zones.json` (what a click or a drop on each element of the phone
  does), with the cut launcher icon beside them.

### install

`install <theme dir>` installs the built APK (building first when it is
missing or older than the theme). Exit 3 means no device, 4 a phone that
has not allowed this PC.

### serve

`serve` (`serve.py`) is the editor's worker: one JSON line in, one out (ops
`hello`, `create`, `open`, `set`, `put`, `preset`, `view`, `save`,
`save_as`, `resume`, `quit`), the process kept warm so a view costs a few
tens of ms.

- It edits a working copy in `data/work/<id>/`; the theme folder is written
  only by `save` and `save_as`.
- A hand-made `theme.json` folder is converted into the copy
  (`form.import_theme`: roles, bubble, icons from its cut pictures; the
  package, version and keystore kept), and stays unchanged until a save.

## data/ folders

Everything the tools write lives under `data/`, which is git-ignored.

- `data/themes/` holds the themes made in the editor.
- `data/dist/` holds the published folder and zip.
- `data/build/<id>/` holds a build: `cut/`, `icons/`, `stage/`, the APK and
  `resources.txt`.
- `data/work/<id>/` is the working copy the editor edits; the theme folder
  changes only on Save.
- `data/preview/<id>/` holds the views and their `zones.json` the preview
  draws. `clean.py` clears the previews and leaves the working copies,
  which may hold edits that were not saved.
- `data/settings.json` holds the editor's own settings.
- `data/gui/` is where the editor's `dotnet run` builds into.
- `data/test/` holds the checks' own throwaway folders.
- `data/tools/` holds the portable JDK and what the editor's getting-ready
  chip downloads (`python/`, `android-sdk/`; the builder uses that SDK
  first and `%LOCALAPPDATA%/Android/Sdk` only when it is missing), and
  `bundletool-all-1.18.3.jar`, which `bundle` fetches on first use and
  checks against a pinned SHA-256.
  - A form theme keeps its keystore in its own folder (`key.jks`,
    git-ignored).
  - `data/tools/` also holds the signing keystore the anomaly theme.json
    names (`arcanegemcore.jks`) and its password beside it (`arcanegemcore.jks.pass`),
    both made on the first build. Without them an update cannot install
    over the theme; `tools/backup.py` keeps them.
- `data/history/` holds the superseded generated files (`src/`) and their
  compare sheets (`preview/`).
- `data/ref/` holds references:
  - `cq_sera/` holds the 2018 CQ Sera theme APK, unpacked, with its
    resource dump.
  - `kakao_simple/` holds KakaoTalk 26.10.1's Simple theme split, pulled
    from the phone, unpacked, with its resource dump.
  - `kakao_default/` holds KakaoTalk 26.10.2's own APK and its xxhdpi
    split, pulled from the phone, their resource dumps, the default
    drawables, and phone screenshots: the source of the new form's
    KakaoTalk defaults. `dex/` holds the APK's `classes*.dex`, read with
    the SDK's `build-tools/<ver>/dexdump -d` to see how the app uses a
    theme key (the main tabs' header, [kakao-anomaly.md](kakao-anomaly.md)
    section 6).
  - `ios_guide/` holds Kakao's iOS theme guide
    (`iOS_theme_guide_KR_180103.pdf`, from t1.kakaocdn.net), its pages as
    PNGs and text (`pages/`), and the chat mock-up of page 12 at 400 dpi
    (`p12_mock.png`): the source of the bubble margins in
    [kakao-anomaly.md](kakao-anomaly.md) section 3. The pages were made
    with PyMuPDF, installed into `data/tools/pylib/`.
  - `arcane/` holds the Anomaly reference frame and crops and the cog
    necklace reference for the anomaly theme, plus `ekko_s2e7/`, the Steam
    Workshop "EKKO - Arcane S2E7" wallpaper preview used as the
    cavity-wall reference for the ground.

## README images

`docs/img/home.png`, `chat.png`, `lock.png`, `apps.png` and `bubbles.png`
are copies of `data/preview/sample/`, made by
`python -I kakaotheme/__main__.py form preview themes/sample`. Refresh them
when the preview's drawing changes. They show the sample theme only, never
the anomaly art.
