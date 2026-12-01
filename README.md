<h1 align="center">KakaoTalk Theme Builder</h1>
<p align="center">Build KakaoTalk themes for Android on Windows: drop pictures on a phone preview, click to colour, install the APK.</p>
<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#command-line">Command line</a> ·
  <a href="docs/layout.md">Project layout</a> ·
  <a href="docs/kakao-theme-needs.md">Theme spec</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>
<p align="center">
  <img src="docs/img/home.png" alt="Sample theme: friends list" width="240">
  <img src="docs/img/chat.png" alt="Sample theme: a chat with drawn bubbles" width="240">
  <img src="docs/img/lock.png" alt="Sample theme: passcode screen" width="240">
</p>
<p align="center"><i>The sample theme (themes/sample) as the builder's preview draws it.</i></p>

KakaoTalk Theme Builder turns a few colours and pictures into a KakaoTalk 26.10 theme: an Android APK, signed and installed over adb. It has two halves: a Windows editor (`gui/ThemeBuilder/`, WPF, Korean with an English toggle) whose phone preview is the editor, and the Python builder behind it (`kakaotheme/`), usable on its own from the command line.

## Features

- **The phone is the editor**: Apps, Home, Chat and Lock screen pills switch the preview; drop a picture on any element, click one to colour it.
- **13 colours, 61 keys**: pick the roles or a Light, Dark or From-my-background start set; the builder fills every colour key and warns on hard-to-read pairs.
- **Bubbles drawn or from your picture**: fill, border, roundness and tail, or a picture of your own with Fine-tune for the stretch band and text box.
- **Every picture optional**: an empty slot keeps KakaoTalk's own; without a launcher icon one is drawn from the colours.
- **Tools fetched on first start**: Python with Pillow and numpy, a JDK and the Android build tools go into `data/tools/`; the Android SDK licence is asked, never assumed.
- **Build and Phone**: the APK lands in `data/build/<id>/`, signed with the theme's own key, so a rebuild updates the installed theme.
- **One portable folder**: everything the app writes stays in `data/`; `tools/publish.py` packs a self-contained folder and zip to hand out.

<details>
<summary>More of the sample theme: the app screen and the bubble sheet</summary>
<p align="center">
  <img src="docs/img/apps.png" alt="Sample theme: launcher icon on the phone's app screen" width="240">
  <img src="docs/img/bubbles.png" alt="Sample theme: bubble sheet with stretch bands" width="360">
</p>
</details>

## Quick start

Needs Windows and the .NET 10 SDK; to install on a phone, an Android phone with USB debugging on.

```shell
git clone https://github.com/phal40lax78/KakaoTalk-Theme-Builder
cd KakaoTalk-Theme-Builder
dotnet run --project gui/ThemeBuilder -c Release
```

1. The window opens on a new theme. The "Getting ready" chip fetches the tools; accept the Android licence banner when asked.
2. Colour and drop pictures on the phone.
3. Press Build, or Phone to build and install on the attached phone. The first time it says "tap Allow on the phone".
4. On the phone, open More > Settings > Theme.

In VS Code, the GUI task does the same.

## Command line

Needs Python 3 with Pillow and numpy, the Android SDK (build-tools 33.0.2, platform-tools, android-33-ext4) and a JDK in `data/tools/`. The editor's first start puts them there.

```shell
python -I kakaotheme/__main__.py build themes/sample --no-install
python -I kakaotheme/__main__.py install themes/sample
python -I kakaotheme/__main__.py form preview themes/sample
```

`build` writes `data/build/sample/` (cut pictures, staged `res/`, `sample.apk`). `install` exits 3 with no phone and 4 when the phone has not allowed this PC. `form preview` draws the five views into `data/preview/sample/`. Every verb (`info`, `slot`, `form`, `serve`) and its output folders: [docs/layout.md](docs/layout.md#commands).

## Themes in this repo

- `themes/sample/`: a form theme (`form.json`, dark preset, no pictures). The one theme a clone can build; the images above are it.
- `themes/anomaly/`: a light theme after the Anomaly sphere in Arcane season 2, with its own lock screen. Design: [docs/kakao-anomaly.md](docs/kakao-anomaly.md).

> [!NOTE]
> The anomaly theme's art (`themes/anomaly/src/`) is generated from Arcane frames and stays out of the repo. A clone has its recipe, `theme.json`, but cannot build it without its own `src/`.

## How it works

```text
form.json -> theme.json -> cut bubbles (9-patch), icons, grounds -> stage res/ -> build, sign -> adb install
```

`form.json` holds what the editor asks (titles, 13 colour roles, bubble style, pictures) and compiles to `theme.json` (the 61 keys and cut recipes) on each build. `kakaotheme/contract.py` holds KakaoTalk 26.10's contract and no theme values. The editor keeps one resident `serve` worker and holds no theme rules; edits go to a working copy in `data/work/` until Save.

## Documentation

- [docs/layout.md](docs/layout.md): the repo map, every command, the `data/` folders, `tools/`
- [docs/kakao-theme-needs.md](docs/kakao-theme-needs.md): what the APK must contain (the 61 colours, the bubble shape, every image, the preview's views and zones); the current spec
- [docs/kakao-anomaly.md](docs/kakao-anomaly.md): the anomaly theme's design
- [docs/kakao-theme.md](docs/kakao-theme.md): the first concept, PHONE CANON; superseded by the needs file
- [TESTING.md](TESTING.md): how a change is checked, by tier
- [CHANGELOG.md](CHANGELOG.md), [FUTURE_WORK.md](FUTURE_WORK.md) (open problems), [DEFERRED.md](DEFERRED.md) (what was knowingly left)

## Development

```shell
python -I tests/check.py quick
```

This compiles every script, checks every `theme.json` against the contract, and runs the form, preview, serve and GUI self-tests. It needs no Android SDK or phone. CI runs the same on windows-latest; see [TESTING.md](TESTING.md) for Tier 1 and Tier 2. `.vscode/tasks.json` has Check, Build, Build and install, GUI, Publish, Preview and Clean.

## Licence and credits

- Licence: [MIT](LICENSE), for the code and the docs in this repo.
- KakaoTalk is a trademark of Kakao Corp. This project is not affiliated with Kakao.
- The anomaly theme is fan work after Arcane (Riot Games / Fortiche); its art is not distributed.
- Reference APKs (`data/ref/`) are kept local and never published.
