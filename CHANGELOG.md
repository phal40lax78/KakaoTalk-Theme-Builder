# Changelog

## 0.2.4 — Bubble margins

- **Arcane Gem Core's bubble text is centred in the glass (1.2.1).** The text
  sat 10 px nearer the right edge of a bubble than the left, and a little
  low. It now keeps about the margins Kakao's own theme guide gives
  (about 27 px at the sides and 24 px above and below on a 420 dpi
  phone). A bubble theme's `bubble.inset` may now be one number or four,
  left, top, right, bottom.

## 0.2.3 — Arcane Gem Core

- **The anomaly theme is "Arcane Gem Core" (1.2).** Its package is
  now `talk.theme.arcanegemcore`, so the phone sees a new app: remove
  the old "Anomaly" theme and pick the new one. The passcode slots show
  a cracked blue crystal ball with lit cracks, the keypad's back key
  is a triangular gem pointing left, the launcher a blue glass ball
  with nothing behind it, the tabs eight opal stones each broken differently instead of the cogs,
  and the default profile the launcher's ball on a clear ground, all
  the theme's own art.
- **An app icon with a clear margin keeps its size.** A launcher
  picture drawn small on a transparent ground used to come out blown
  up to fill its cell on Samsung phones, which fit an icon to its
  visible pixels. The builder now marks the picture's clear corners
  with a dot too faint to see, so the icon is shown as drawn.

## 0.2.2 — A bundle for Google Play

- **A bundle for Google Play.** `bundle <theme dir>` makes
  `data/build/<name>/<name>.aab`, the upload file Play takes, targeting
  Android 36 (Play's floor since 2026-08-31). It is signed with the
  theme's own key, which becomes the Play upload key; with Play App
  Signing on, Play re-signs what users download. The first run fetches
  `bundletool` into `data/tools/`.
- **`--target-sdk N` for `build` and `bundle`.** `build` still targets 33
  by default; `bundle` refuses anything below 36.

## 0.2.1 — A new theme looks like KakaoTalk's own

- **A new theme starts as KakaoTalk's own.** Before anything is changed,
  a new theme is KakaoTalk 26.10's default light theme: every one of the
  61 colour keys at what the stock app shows (checked on the phone), the
  yellow and white bubbles at its roundness, and no warnings. A key keeps
  its exact value until its role is changed; then it follows the role
  like the rest.
- **The preview draws what KakaoTalk draws.** No row dividers and no
  line over the tab bar, as KakaoTalk 26 draws neither. The line role,
  now "Muted mark", colours the muted-chat bell (#949494 by default),
  shown beside one favourite on home. The tabs' count and `N` badges are
  KakaoTalk's own red, which no theme colour changes. An empty tab icon,
  profile photo, passcode slot, add-friend button or keypad back key is
  drawn the way KakaoTalk's own looks, so an empty slot shows what the
  phone will show.
- **The bubble tail at the top.** The drawn tail curls up and out of the
  first bubble's top outer corner, as KakaoTalk's does.
- A theme saved before 0.2.1 keeps its line colour (#E0E0E0), so its
  muted bell is lighter than stock until the colour is picked again.

## 0.2.0 — The phone-preview editor

- **A README to start from.** It opens with the sample theme's phone
  screens, then the features, a quick start for the editor and the
  command line. The repo map, every command and the `data/` folders
  moved to `docs/layout.md`.
- **MIT licence.** The code and docs are MIT. The anomaly theme's art
  and the reference APKs stay out of the repo, so the licence does not
  cover them.
- **The anomaly theme's lock screen.** It gets its own ground, the
  sphere seen through haze, vague on purpose so the digits stay the
  subject, and its four passcode slots become
  the Hexcore in the accent violet. The keypad's back key is the
  Hexcore with a back arrow cut out of it. The prompt and digits are near-black on haze, and a pressed
  key shows nothing, so the last digit typed is not left on screen. The builder learns the optional
  `theme_passcode_background_image` ground (1440×1440, centre crop).
- **One window; the phone is the editor.** `gui/ThemeBuilder/` is one
  window for someone who has never built an app. Korean by default, with an
  English toggle. Apps, Home, Chat and Lock screen pills switch between
  four phone screens that show what the theme looks like. Apps is the
  phone's own app screen, with the theme's icon and name in full colour and the other apps
  blank grey tiles;
  a drop or a click on the icon sets it. Drop a picture on any element of the
  phone to set it (it shows at once, the real drawing follows). Click a
  filled picture to replace or remove it (right-click does nothing: a
  habitual right-click must not lose a picture). Pointing at an icon or
  an avatar also says its best size, before the file dialog. Drag a
  wide background to move its crop, or use Picture position in its
  popover. The `<` on Home also leads to the lock
  screen, and the `<` on that screen back. A pill's dot counts only its
  own screen's elements; Home's `<` carries the lock screen's dot. Pointing outlines the element
  and every element that shows the same picture. A dot on a pill or an
  element marks an error (red) or a warning (amber); a dashed red outline
  marks a picture whose file is gone. A theme folder dropped on the window
  opens it.
- **Click to colour.** A list beside the phone, pinned to the top, has
  the named Light, Dark and From-my-background start sets, then one row
  per colour (its swatch and name): 13 roles under three headers,
  Backgrounds, Text and Accent. A row's tooltip says what the colour
  paints. The bubbles' fill and border are in the bubble popover only.
  From my background with no home picture asks for one, makes it the
  home background, then takes its colours.
  Pointing at a row outlines every element of that
  colour on the phone, and a dot on the other view's pill says it shows
  there too. Clicking a row, or an element, opens that colour's popover
  (swatches, a hex box). The two backgrounds also hold their picture
  (Replace, Remove). A click on a bubble opens the bubble popover: Drawn
  (fill, border and text colour, roundness, tail) or My picture (the
  picture, size, both text colours). Removing the bubble picture also
  returns the bubbles to Drawn. Escape closes a popover. A popover opens
  right of the pointer on the phone and left of a row, also on a PC set
  to right-handed (Windows' tablet setting, which mirrors menus). A file
  that is not a picture, let go over the phone, says so in the notice
  line. The window fits the screen's work area and opens centred.
- **Fine-tune.** In My picture, Fine-tune (beside the picture's Replace
  and Remove; greyed, it says to add a picture first) opens a panel beside the phone
  with the bubble picture cut to its pixels. Drag the two vertical and two
  horizontal lines for the part that stretches, and the four edges of the
  dashed box for where the text goes. They keep the form's limits (a
  band's ends at least 0.02 apart; a box edge 0 to 0.45 in). The chat on
  the phone follows each move, and the bubbles sheet under the picture is
  the worker's own drawing of the result.
- **The toolbar.** Left to right: the app icon (drop a picture on it, or
  click it; it shows the icon the worker cut, which is the drawn one while
  there is no picture), the theme's name, a Save button, rimmed in
  amber, while the theme has changes that are not saved, and a menu.
  The window is flat: off-white bars and popovers with thin borders,
  4 px corners, no shadows, and the start sets are plain text buttons. The name box edits the title of
  the language the window is in; when it is empty it shows the other
  language's title in grey. The menu lists the saved themes (those under
  `data/themes/`), then New, Open folder, Save, Save As and Info (both
  names, the version and its number). `Ctrl+S` saves; `Ctrl+Shift+S`
  asks a new title in the name box itself (Enter saves, Esc gives up).
  New, Open, a switch to a saved theme and closing the window ask "Save
  the changes?" with Save, Don't save and Cancel when the theme has unsaved
  changes. A new theme is named after its title on its first save.
- **Edits happen in a working copy.** Opening a theme copies it into
  `data/work/<id>/`; nothing in the theme folder changes until Save. Save
  As makes a new theme (new id, package and keystore) from a new title.
  The id lives in `form.json`, not in the folder's name: a theme folder
  renamed or copied by hand is still the same app, signed by its own
  `key.jks`, so a build updates the installed theme.
- **A hand-made theme opens in the editor.** A folder with only
  `theme.json` is converted into the working copy: colour roles, bubble
  and icons from its cut pictures. The package, version, title and keystore
  are kept, so the APK is still an update of the same app. Pictures that
  are not in `src/` come in empty, with a warning. It opens already
  changed, and the first save adds `form.json` next to `theme.json`. When
  the keystore is not there the state warns `no_keystore`: the first build
  signs with a new key and cannot update the installed app.
- **The tools get ready on their own.** The window looks for Python (with
  Pillow and numpy), a JDK and the Android build tools, and fetches what is
  missing, in that order, into `data/tools/`, with one chip in the
  toolbar: "Getting ready N%", weighted by what each download weighs (50,
  200 and 130 MB), red with Retry when an attempt failed, and a list with
  the log when it is clicked. The Android tools are the three packages the
  build uses (build-tools 33.0.2, android-33-ext4, platform-tools), taken
  straight from Google's package list and checked against its SHA-1, not
  through `sdkmanager`, whose newest version fails to unpack on Windows. The editor starts the moment Python is there;
  the rest goes on behind it. The Android SDK licence is never agreed to
  for the user: a banner asks (Read it opens Google's terms, Agree
  continues), and an SDK that is already installed counts as agreed.
- **Build and Phone buttons.** Build makes the APK of the theme on the
  phone screen into `data/build/<id>/`, and steps move a fill in the
  button. Phone builds if needed and installs on the attached phones.
  Clicked before the tools are ready, a button waits ("Build when ready
  N%") and fires by itself; a second click takes it back. While the form
  has errors both show the count and lead to the first error. While one
  runs the other is locked and the phone is read-only. The notice line says
  how it ended: "Show file" after a build, how to turn on USB debugging
  when no phone is connected, "tap Allow on the phone" when it has not
  allowed this PC, and on a failure a red notice with Details, and the log
  opens.
- **`data/settings.json`** keeps the language, the folder of the theme that
  was open last, and whether the Android SDK licence was agreed to. The
  window starts on that theme, else on a new unsaved one. A missing or
  broken file is the defaults.
- **A resident worker behind it.** The window keeps one `serve` process
  (`kakaotheme/serve.py`, `Worker.cs`) that answers JSON lines: `hello`,
  `create`, `open`, `set`, `put`, `preset`, `view`, `save`, `save_as`,
  `resume`, `quit`. Edits made while it is busy leave as one `set`; the
  view on screen is drawn first and the others when the user pauses, so a
  switch is instant. The bubble and icon cutters are cached by what they
  read, so a colour no cutter uses costs no cut. A worker that stops or
  hangs (20 s) is restarted on the same working copy with the edits kept;
  three stops in 30 s show a red pill with Retry and Details.
- **The preview knows what is where.** Each view the preview draws comes
  with a `zones.json`: the boxes of everything on the phone, which colour
  or picture each one is, and where a dropped picture goes
  (docs/kakao-theme-needs.md section 6). The views are home, chat, lock
  (the passcode screen), apps (the phone's app screen, whose one zone is
  the launcher icon) and bubbles (with a line at each stretch band). Home shows a `<` that
  leads to the lock screen, and an `N` badge on the "now" tab shows the
  second accent. Previews are written to `data/preview/<theme>/`, apart
  from `data/build/`, and `clean.py` clears them.
- **Faster drawing.** A view takes about 60 ms less, the bubble cut about a
  third of its time, and a ground picture is scaled once however far its
  anchor moves. The pixels are the same as before to within 1/255.
- **Narrow ground pictures, also in the APK.** A background picture
  narrower than the screen is now scaled to cover it and cropped top and
  bottom, where before it was scaled to the height only. The preview and
  the built APK both use this, so the APK ground of such a picture changes.
- **Every picture optional.** Leave a picture empty and KakaoTalk keeps
  its own. Without a background picture, the background is the plain
  colour. Without a launcher icon, one is drawn from the colours.
- **Colours from a few roles.** Pick 13 colours (background, text,
  accent...) or a preset (light, dark, from the home picture), and the
  builder fills in all 61 colour keys. A pair that is hard to read gets a
  warning.
- **Bubbles drawn or from a picture.** The bubbles are drawn from two
  colours and a roundness, or cut from one picture of your own, with its
  stretch guides and text box set by Fine-tune.
- **`form.json`.** The editor saves what you fill in as `form.json` and
  compiles it to `theme.json` on each build (`kakaotheme/form.py`). It may
  also set `package` and `signing`, which compile straight through.
  `themes/sample/` is a sample.
- **A folder to hand out.** `tools/publish.py` (the **Publish** task)
  packs the editor as `data/dist/KakaoThemeBuilder/` and a zip: one
  self-contained exe (no .NET to install), the builder scripts, and a
  bilingual read-me. Everything it makes stays in that folder's `data/`.
- **The window's words, pruned.** `Loc.cs` holds only what the window
  says (172 entries; the removed wizard's words are gone). `tests/check.py gui`
  audits it: every key the code names exists, and every key is named.
- **Slots, from the command line too.** `kakaotheme/__main__.py` gains
  `info` and `slot`. A slot change copies the image into the theme's `src/`.
  A clashing name gets `_2`, `_3`. The command edits only that value in
  `theme.json`, so the file keeps its layout. A new profile or launcher
  photo drops the old `crop` box, which was tuned to the old photo, and
  is centre-cropped instead. An edit that would break a valid theme is
  undone. An already broken theme (a fresh clone has no `src/`) can be
  fixed one slot at a time. The old image is never deleted.
- **The form verbs and the worker, from the command line.**
  `form <verb> <theme dir>` (`new`, `create`, `state`, `set`, `put`,
  `preset`, `preview`) edits a `form.json`; `form create` makes the id from
  the title. `serve` runs the worker by hand. `install <theme dir>`
  installs the built APK (building first when it is missing or older than
  the theme, and naming the build after the form's id): exit 3 means no
  device, 4 a phone that has not allowed this PC. `build --progress`
  prints `@step n/6 <name>` lines for a progress bar.
- **Bubble and icon sheets stay in `theme.json`.** Their cut coordinates
  belong to each image, so they have no slot.
- A write of identical content leaves a file's modification time alone, so
  the APK staleness check and the caches stay right.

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
