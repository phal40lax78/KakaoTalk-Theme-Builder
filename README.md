# KakaoTalk theme

A personal KakaoTalk theme in the phone page's dark look.

- [docs/kakao-theme-needs.md](docs/kakao-theme-needs.md) lists what the APK must
  contain: the 61 colours, the bubble shape and every image. It is the
  current spec.
- [docs/kakao-theme.md](docs/kakao-theme.md) is the first concept, PHONE CANON. Its
  colours and bubble shape are superseded by the needs file.
- [docs/kakao-anomaly.md](docs/kakao-anomaly.md) is a second, light theme after the
  Anomaly sphere in Arcane season 2. Ground, bubbles, icons and colours
  designed and built into an APK.
- [CHANGELOG.md](CHANGELOG.md) what changed, [TESTING.md](TESTING.md) how
  a change is checked (`python -I tests/check.py quick`),
  [FUTURE_WORK.md](FUTURE_WORK.md) open problems,
  [DEFERRED.md](DEFERRED.md) what was knowingly left.
- `kakaotheme/` is the theme builder: the KakaoTalk 26.10 contract
  (`contract.py`: colour keys, selectors, XML drawables, image names and
  sizes, manifest, `MainActivity.java` as the launcher entry) and the
  generic steps (`manifest.py` loads and checks a theme, `ninepatch.py` cuts
  the bubbles, `icons.py` cuts the icons, `ground.py`, `resources.py` stages
  `res/`, `apk.py` builds, signs and installs). It holds no theme values.
  Needs the Android SDK and the portable JDK in `data/tools/`. Run (from
  anywhere):
  `python -I kakaotheme/__main__.py build themes/anomaly [--no-install]`
  It cuts, stages and builds into `data/build/<theme>/` (`cut/`, `icons/`,
  `stage/`, `<theme>.apk`, `resources.txt`) and installs over adb when a
  device is attached.
- `themes/<name>/` is one theme: `theme.json` (palette, colour map, bubble
  and icon cut recipes, grounds, signing) and `src/`, the generated source
  PNGs. `themes/anomaly/` is the anomaly theme. `src/` is kept local and
  not in the repo: the anomaly art is generated from Arcane frames, so it
  stays personal. A clone has the recipe, not the art, and cannot build
  the anomaly theme without its own `src/`.
- `tools/`
  - `preview.py` renders the mockups into `data/preview/`.
  - `anomaly_point.py` draws the generated bubble pane's points out longer and
    grows a thorn mid-side (`you6_pale_b` to `you8_a`) in `themes/anomaly/src/`.
  - `anomaly_bubble.py` lays the ground's cell membrane on that pane's rim
    (`you8_a` to `you8_b`, the one the theme cuts).
  - `anomaly_ground.py` composites the anomaly grounds (`bg11_c`, `bg11_d`)
    from the generated `bg12_a` and `bg3_a` into `themes/anomaly/src/`.
  - `anomaly_preview.py` renders the anomaly theme into `data/preview/anomaly/`
    on the generated ground image from `themes/anomaly/src/` (needs the
    build's `cut/` and `icons/` first).
  - `inspect.py` prints PNG and 9-patch info and the decoded XML of an
    unpacked APK.
  - `unzip_split.py` extracts a split APK.
  - `keys.py` turns an `aapt dump resources` file into colours and drawable
    names.
  - `clean.py` removes `data/build/` and every `__pycache__/`.
- `tests/check.py` runs the checks headless (TESTING.md).
- `.vscode/tasks.json` holds the Check, Build, Build and install, Preview
  and Clean tasks.
- `data/tools/` holds the portable JDK, the signing keystore theme.json
  names (`anomaly.jks`) and its password beside it (`anomaly.jks.pass`),
  both made on the first build. Back both up: without them an update
  cannot install over the theme.
- `data/history/` holds the superseded generated files (`src/`) and their
  compare sheets (`preview/`).
- `data/ref/`
  - `cq_sera/` holds the 2018 CQ Sera theme APK, unpacked, with its resource
    dump.
  - `kakao_simple/` holds KakaoTalk 26.10.1's Simple theme split, pulled
    from the phone, unpacked, with its resource dump.
  - `arcane/` holds the Anomaly reference frame and crops and the cog
    necklace reference for the anomaly theme, plus `ekko_s2e7/`, the Steam
    Workshop "EKKO - Arcane S2E7" wallpaper preview used as the cavity-wall
    reference for the ground.
