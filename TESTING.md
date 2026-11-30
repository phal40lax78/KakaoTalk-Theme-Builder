# Testing KakaoTalk theme

Every check here is in one of three tiers, by what it needs:

- **[Tier 0](#tier-0-anywhere-any-time)** runs anywhere, any time: every
  script compiles and every theme's `theme.json` checks against the
  contract. No SDK, no JDK, no phone, no network.
- **[Tier 1](#tier-1-this-pc-for-real)** runs on this PC for real: the
  Android SDK and the portable JDK in `data/tools/` build and sign the
  APK. Ask first.
- **[Tier 2](#tier-2-the-phone)** needs the phone: the APK installed over
  adb and looked at in KakaoTalk. Ask first.

## Tier 0: anywhere, any time

### Running the checks

The checks run from a console, headless: nothing to click, the exit code
the verdict. [tests/check.py](tests/check.py) runs the steps named in
order, from the repo root whatever the current folder, and stops at the
first that fails, its exit code that step's count of failures:

```
python -I tests/check.py quick     # before a commit
python -I tests/check.py build     # Tier 1: ask first
```

| Step | Runs | Time |
|---|---|---|
| `compile` | every `.py` directly in `kakaotheme/`, `tools/`, `tests/` compiles, no `.pyc` left | seconds |
| `themes` | every `themes/<name>/theme.json` loads through [manifest.load](kakaotheme/manifest.py): colour keys, palette names, icon cells, grounds, signing fields, source files | seconds |
| `quick` | the two above, as CI runs them | seconds |
| `build` | Tier 1: every theme built and signed into `data/build/<name>/`, installed nowhere | a minute per theme |

No step named is `quick`. `themes` does not check the keystore or its
`.pass` exist: they live in `data/tools/` and only `build` needs them. A
theme with no `src/` - every theme in a clone or on CI, since the art is not in the
repo - is checked without its source files, and says so.

### CI

[.github/workflows/test.yml](.github/workflows/test.yml) runs `quick` on
every push to `main`, every pull request and by hand, on
`windows-latest` with Python 3.12. See FUTURE_WORK.md "CI held on
billing".

## Tier 1: this PC for real

Needs the Android SDK in `%LOCALAPPDATA%/Android/Sdk` (build-tools
33.0.2, platform-tools, android-33-ext4) and the JDK unzipped into
`data/tools/jdk-*/` ([apk](kakaotheme/apk.py)), plus Pillow and numpy.

- **Build.** `python -I tests/check.py build`, or the **Build** task. Each
  theme's `data/build/<name>/` holds `cut/`, `icons/`, `stage/`,
  `<name>.apk` and `resources.txt`. Pass: exit 0, the APK there and
  signed.
- **Preview.** `python -I tools/anomaly_preview.py`, or the **Preview**
  task, renders `chat`, `friends`, `ground`, `bubbles`, `icons` and
  `sheet.png` into `data/preview/anomaly/`. Needs a build first, for its
  `cut/` and `icons/`, and the local reference frame
  `data/ref/arcane/Anomaly.png` for the sheet. Pass: the sheets look as
  the design doc says.

## Tier 2: the phone

- **Install.** With the phone attached over adb,
  `python -I kakaotheme/__main__.py build themes/<name>`, or the **Build
  and install** task for `themes/anomaly`. It installs on every attached
  device, and with none it says `no device attached; skipped install` and
  still exits 0, so read its output. Pass: KakaoTalk's Settings > Theme
  lists the theme.
- **Look.** Apply the theme and walk the friends, chats, open chat, more
  and passcode screens against the design doc: colours, bubbles both
  sides, tab icons in both states, grounds. A finding goes in the design
  doc or FUTURE_WORK.md.
