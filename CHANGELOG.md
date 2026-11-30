# Changelog

## 0.1.0 — First commit: the builder and the anomaly theme

- **The theme builder.** `kakaotheme/` builds a KakaoTalk 26.10 theme APK
  from one `themes/<name>/theme.json`: cuts the bubbles and icons, stages
  `res/`, builds, signs, and installs over adb when a phone is attached.
- **The anomaly theme.** `themes/anomaly/theme.json`, a light theme after
  the Anomaly sphere in Arcane season 2 (docs/kakao-anomaly.md). Its art,
  `src/`, is generated from Arcane frames and stays local, out of the
  repo.
- **Project layout.** Design docs in `docs/`; CHANGELOG, DEFERRED,
  FUTURE_WORK and TESTING beside the README; `tests/check.py` runs the
  checks headless, CI runs its `quick` step; VS Code tasks build,
  install, preview and clean.
