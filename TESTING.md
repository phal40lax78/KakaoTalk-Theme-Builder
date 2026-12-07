# Testing KakaoTalk theme

Every check here is in one of three tiers, by what it needs:

- **[Tier 0](#tier-0-anywhere-any-time)** runs anywhere, any time: every
  script compiles, every theme's `theme.json` checks against the
  contract, the slot and form commands work and the GUI compiles. No
  Android SDK, no JDK, no phone, no network; Python with Pillow and
  numpy, and the .NET 10 SDK for the GUI.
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
| `slots` | the `info` and `slot` commands on a throwaway copy of the anomaly theme in `data/test/slots/` with stand-in source files: slot order, a ground swap touching one line of `theme.json`, a photo swap dropping `crop`, the `_2` name on a clash, a bad slot and a non-image refused with `theme.json` unchanged, a broken theme still fixable, a wrong-shape `theme.json` reported, not crashed | seconds |
| `form` | the `form` commands on throwaway themes in `data/test/form/`: new and its id rules (Java keywords refused), `set` and its errors and warnings (colour format, low contrast, ranges, empty title), the presets, a new form being KakaoTalk's default (every colour key at its value, the bubbles, no warnings; an accent change moves only the accent keys and setting it back restores them), `put` and its image warnings, the compiled `theme.json` (all 61 colour keys, roles, titles), the fit and drawn bubble cuts (the drawn tail at the top outer corner, the room beside it in all four files), the optional icons and tabs, the generated launcher, XML-safe title and version, cover-scaled grounds, a lock ground staged as a 1440x1440 square; `form create` and `slug`, the `package` and `signing` overrides, `import_theme` on a hand-made copy, the `install` exit codes (3 no device, 4 unauthorized) and staleness on canned `adb devices` output, the `build --progress` lines, and the id a form is built under (`app_id`: its form's id, not its folder's name, so `_new_1` builds as `new_1` and a renamed saved folder compiles with no id error; an id that is not valid, a trailing newline or a name Windows keeps such as `nul` among them, is an error and names no folder; `slug` skips an id a sibling folder's form already has) | seconds |
| `preview` | on throwaway themes in `data/test/preview/`: the fast `erode` and `draw_pane` are bit-identical to reference copies kept in the test, the ground cache gives the build's pixels at any anchor, `form.save` compiles once; every view's `zones.json` is well formed (unique ids, rects inside the view, field rules), every picture slot but the launcher has a drop zone, every colour role but accent2 has a zone (its keys show on no screen; the tab badges are KakaoTalk's own red), the centre pixel of every flat zone is its role's hex, the back icons lead home and lock, a home picture leaves no bg zone over the header and reports its pan; `form preview` writes `data/preview/<id>/` and reports the launcher PNG | seconds |
| `serve` | the `serve` worker as a child process on copies in `data/test/serve/` (its working copies and previews under `data/work/` and `data/preview/` are removed after): hello; a bad line or unknown op answers with an error and the worker lives; `create` and `save` make the ids from titles (Korean, taken, Java word, leading digit); `set` merges and a bad key refuses the whole batch; `put`, `preset`; `view` writes a 720x1440 BMP and the cut and icon caches miss, hit, and miss only for what a change touches; a warm worker's frames equal a fresh process's; an edit leaves the saved folder alone until `save`; a renamed copy of a saved theme opens as the same app (its form's id, package, key alias and carried `key.jks`) and saves back into the renamed folder; a copy of `themes/anomaly/theme.json` (no `src/`) opens converted and dirty with its package and signing kept and a `src_missing` warning per picture, `save` adds `form.json`, `save_as` makes a new folder and app and leaves the original; a hand-made theme with its pictures keeps them; every stdout line is JSON | tens of seconds |
| `gui` | the Loc audit of [Loc.cs](gui/ThemeBuilder/Loc.cs) (every key the code names, in a call, a property or `{l:T key}`, is in the table; every key in the table is named; the names code builds, such as a colour's, a picture's and an issue's, are checked against `form.ROLES`, `BUBBLE_COLORS`, `IMAGE_KEYS` and the issue codes in `form.py`, so a new role or picture key with no words fails), then `dotnet build` of [gui/ThemeBuilder](gui/ThemeBuilder/ThemeBuilder.csproj) into `data/gui/`, then `ThemeBuilder.exe --selftest` on a copy of `themes/sample` in `data/test/gui/` (no window, no mouse or keyboard; the log is `selftest.log`, its working copy under `data/work/` is removed after): hit testing (z order, slop, round and circle shapes, drop filter, groups), the worker's hello, a frame with zones for home, chat and lock and the nav zones between them, the other views drawn in the background, a colour edit changing the picture, 30 quick edits merging into at most 2 `set`s, a killed worker restarting on the same working copy with its edits, `put` of a good picture and a refused file, removing a picture; which zones show a colour (a role, and a bubble colour for its side) from a fixture and from the real frames; the colour in focus raising its event once; a bubble colour set through Wiz changing the chat frame; two edits made together leaving as one `set`; the Fine-tune guide maths (a band's ends 0.02 apart and never crossing, a box edge 0 to 0.45, which guide a pointer grabs when a box edge and a band line coincide); a text-on-background warning and a bad-colour error on their chips and views, and Build's jump to the first error; a bubble picture put, trimmed to its pixels, its guides inside the limits, the bubbles sheet drawn (720x1180) while Fine-tune is open and changing as a guide moves, and a removed bubble picture returning the style to drawn in one `set`; the getting-ready bar's weights (a fetch in order only moves it forward); Build and Phone's look from plain maths (idle, waiting, errors, running, locked, done, no phone, not allowed, failed, and how long each stays) and, on a fake builder with canned lines and exit codes, the `@step` lines moving the bar, exit 3 and 4, a failed build opening the log, one job at a time and a waiting click taken back; `data/settings.json` (the defaults, a round trip, a broken file, a wrong value, the licence never agreed by accident), redirected to the test folder; and the documents: a new theme, rename, save (folder and id from the title), save as, reopen, Cancel / Don't save / Save at the question, the theme menu's list, a hand-made copy opening already changed and saved as a form (their working copies `_new_1`, `chkdoc_one`, `chkdoc_two`, `chkhand` are removed after, so a run of this step discards an unsaved new theme the window has in `data/work/_new_1`); needs the .NET 10 SDK | tens of seconds |
| `quick` | all of the above except `build` and `bundle`, as CI runs them | seconds |
| `build` | Tier 1: every theme built and signed into `data/build/<name>/`, installed nowhere | a minute per theme |
| `bundle` | Tier 1: the Play bundle of a copy of `themes/sample` in `data/test/bundle/` (its `data/build/` folder removed after), read back with `bundletool` (fetched into `data/tools/` on first use) and `aapt`: the manifest targets 36 and names the package, `validate`, a universal APK from `build-apks` signed with the copy's key has the plain APK's resource names (bundletool adds only `xml/splits0`), a plain `build` still targets 33 and `--target-sdk 34` says 34, `--target-sdk 35` and a missing number are refused | a minute |

No step named is `quick`. `themes` does not check the keystore or its
`.pass` exist: they live in `data/tools/` and only `build` needs them. A
theme with no `src/` - every theme in a clone or on CI, since the art is not in the
repo - is checked without its source files, and says so.

### CI

[.github/workflows/test.yml](.github/workflows/test.yml) runs `quick` on
every push to `main`, every pull request and by hand, on
`windows-latest` with Python 3.12, Pillow, numpy and .NET 10. See
FUTURE_WORK.md "CI held on billing".

## Tier 1: this PC for real

Needs the Android SDK (build-tools 33.0.2, platform-tools,
android-33-ext4) in `data/tools/android-sdk/`, else in
`%LOCALAPPDATA%/Android/Sdk`, and a JDK in `data/tools/`
([apk](kakaotheme/apk.py)).

- **Build.** `python -I tests/check.py build`, or the **Build** task. Each
  theme's `data/build/<name>/` holds `cut/`, `icons/`, `stage/`,
  `<name>.apk` and `resources.txt`. Pass: exit 0, the APK there and
  signed.
- **Bundle.** `python -I tests/check.py bundle`. Pass: every line `ok`, the
  bundle signed and valid. Upload `data/build/<name>/<name>.aab` to Play
  by hand; that is not checked here.
- **Form preview.** `python -I -X utf8 kakaotheme/__main__.py form
  preview themes/sample` draws `home`, `chat`, `lock` and `bubbles`
  (with their `zones.json`) into `data/preview/sample/`. Pass: they look
  like KakaoTalk in the sample's colours, each picture left out shows as
  a grey box with a dot, the `bubbles` sheet has a line at each stretch
  band, and `home` and `lock` each have a small `<` at the top left.
- **Requirements.** Start the window on a PC (or a copy of the folder)
  without `data/tools/` and `data/settings.json`. Pass: the chip says
  "Getting ready N%" and the bar moves in the order Python (the phone
  opens as soon as it is there), Java, Android; a banner asks for the
  Android licence and nothing downloads for it until Agree is pressed;
  Read it opens Google's terms; unplugging the network makes the chip red
  with Retry, which resumes; at the end the chip is gone, everything made
  is under `data/tools/`, and nothing new is in `%TEMP%`, `%APPDATA%` or
  `%LOCALAPPDATA%`. With an Android SDK already installed no licence banner
  shows. Needs the network.
- **Theme menu and documents (editor window).** Same task. Pass: typing in
  the name box shows a star and keeps a trailing space while typing;
  switching the language shows the other title (grey when this one is
  empty); Ctrl+S saves (star gone, "Saved."), Ctrl+Shift+S turns the name
  box into the new-title question (Enter makes another theme and leaves
  the first as it was, Esc gives up); New, Open folder, a saved theme in the
  menu and the window's close button each ask Save / Don't save / Cancel
  while the star shows and ask nothing when it does not; closing and
  starting again reopens the last saved theme; a dropped picture on the
  app icon changes the icon. No test drives the window.
- **Build and Phone buttons (editor window).** Same task, with the tools
  ready. Pass: Build fills as the steps go and ends "Build" with a check
  and "Show file" in the notice line; with errors both buttons show the
  count and lead to the first one; clicked while the chip is still
  getting ready, a button reads "Build when ready N%" and fires when the
  tools are there, a second click takes it back; with no phone attached
  Phone says so (the tip says how to turn on USB debugging), with an
  unauthorized one it says to tap Allow; a broken build shows the red
  notice and the log opens.
- **Editor window.** The **GUI** task, or
  `dotnet run --project gui/ThemeBuilder -c Release`, then open
  `themes/sample` from the menu (a first start opens a new, empty
  theme). Pass: the phone shows the sample's look within a second or two; the pointer outlines
  the element under it (all the avatars together) and shows its name
  (an icon or avatar also its best size, "Best at 256 px");
  dragging a picture file over the phone makes the places that take it
  glow (a file type that is not a picture outlines red and is refused),
  and a drop shows the picture at once; a click on a filled
  picture offers Replace and Remove, a right-click does nothing, and a
  press that is released more than 6 px away is no click; an edit still
  unanswered shows a 3 px bar, then dims the phone with "Drawing..."; a drag on a wide background moves
  its crop, and so does the Picture position slider in its popover (shown
  only for a picture wider than the screen); any edit shows an amber-rimmed
  Save beside the name, which saves and goes away; the Apps, Home, Chat and Lock screen pills switch the view (Apps: the
  app icon and the theme's name, Korean when the font has Hangul like the
  other views' sample text, among blank grey tiles; a click on the icon opens the file
  dialog, or Replace and Remove once it has a picture), and the
  `<` of Home leads to the lock screen and the `<` of the lock screen back
  (the pill follows); an issue only on the lock screen dots the Lock
  screen pill and Home's `<`, not the Home pill; killing
  `python.exe` (Task Manager) restarts it and the edits stay. Drops are
  checked by hand: no test drives a real drag.
- **Colours, bubbles, Fine-tune (editor window).** Same task. Pass:
  the colour list sits at the top beside the phone and does not move when
  the bubbles switch between Drawn and My picture; each row shows its name
  in the window's language; pointing at a row outlines every element of that colour (and
  pulses them once) and puts a grey dot on the other pill when the colour
  shows there; a click on a row or an element opens the colour's
  popover beside it (left of a row, right of the pointer on the phone,
  also with Windows' right-handed setting, registry `MenuDropAlignment`
  = 1, which mirrors WPF's own popup placements), Escape closes it, and
  a swatch or a hex edit redraws the phone; the two
  background rows also offer Replace and Remove; a click on a bubble
  opens the Drawn / My picture popover (the toggle swaps its rows; My
  picture has Fine-tune beside Replace and Remove, greyed with "Add a
  bubble picture first" until there is one); From my background with no
  home picture opens the file dialog, then sets the home background and
  its colours (Cancel changes nothing); a bad colour (`#GGG`, written into
  `form.json` by hand: the hex box takes only six hex digits) puts a red ring on its row's swatch, a red
  outline and dot on the phone, and Build then shows the count and leads
  to it; text equal to its background is amber. **Fine-tune** (My picture,
  with a picture put): the panel shows the picture cut to its pixels; the
  pointer turns to a left-right or up-down arrow on a line; dragging a
  line moves it, never nearer its twin than 0.02 and a box edge never
  past 0.45; where a box edge and a line lie on one spot, the box edge's
  middle handle takes the grab and the rest of the line the line; the chat
  on the phone and the bubbles sheet follow the drag, and Close or
  removing the picture closes it. No test drives a real mouse.
- **A drop on each kind of zone (editor window).** Same task. Drop a
  picture on: each ground (home, chat); a tab column; a passcode circle; the
  keypad's delete key; an avatar (all twelve change together); the add-friend
  button; a bubble (the bubbles go to My picture); the toolbar's app icon;
  and a colour zone, such as a row's text (it falls through to the ground).
  Pass: each shows the picture at once and the real frame follows; a file
  that is not a picture is refused with a notice; with a ground picture
  wider than the phone a drag pans it and the crop stays after Save. Drops
  are checked by hand: no test drives a real drag.
- **First launch on a clean `data/` (editor window).** Same task, in a copy
  of the folder with no `data/`. Pass: the window opens on an empty new
  theme; before Python is there the phone says it is getting the tools
  ready (no editing yet); then it draws; nothing is written outside the
  folder's own `data/`. Closing and starting again opens the same theme.
- **A hand-made theme (editor window).** Open a copy of `themes/anomaly`
  (its `theme.json` and `src/`, by the Open folder item or by dropping the
  folder). Pass: the phone shows its colours and bubbles, the star shows,
  the pictures that are not in `src/` come in empty with a warning, closing
  asks to save, and Save adds `form.json` to the folder. A Build of it
  signs with the same keystore (no `no_keystore` warning when
  `data/tools/arcanegemcore.jks` is there).
- **Publish.** `python -I tools/publish.py`, or the **Publish** task.
  Pass: `data/dist/KakaoThemeBuilder/` holds `ThemeBuilder.exe`,
  `kakaotheme/` and the read-me. Copy it to a folder outside the repo
  and run the exe: it finds the folder's own `data/`.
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
- **A paired phone that adb does not list.** Wireless debugging takes a
  new port each time it is switched on, and adb learns it over mDNS,
  which this PC does not always receive (`adb mdns services` comes back
  empty while the phone still answers a ping). Read the port from the
  phone's Wireless debugging screen, or scan the phone's ports
  30000..49999 for the open ones, then `adb connect <ip>:<port>`.
- **Look.** Apply the theme and walk the friends, chats, open chat, more
  and passcode screens against the design doc: colours, bubbles both
  sides, tab icons in both states, grounds. A finding goes in the design
  doc or FUTURE_WORK.md.
- **Lock screen and app icon.** Build `themes/sample` with a picture on
  each passcode circle and the keypad's delete key, and a picture on the
  app icon (the toolbar's drop zone), and install it. Pass: the phone's
  passcode screen shows the circles and the key as the lock view of the
  preview draws them, the layout (circle size, the keypad's grid, key 5
  pressed) is close enough that a drop on the phone's element is a drop on
  the one KakaoTalk shows, and the launcher shows the app icon. The lock
  view is drawn from the contract's keys, not traced from KakaoTalk, so a
  difference goes in the design doc or FUTURE_WORK.md.
- **Lock screen ground and gem slots.** Build and install
  `themes/anomaly`, apply it and open the passcode screen. Pass: the hazy
  sphere shows behind the prompt and slots; empty slots read as grey
  stones; a typed digit turns its slot blue with lit cracks; the keypad is the haze
  colour, not black; the prompt and digits read clearly; a
  pressed key shows no plate or colour change, during or after the touch; the
  back key is a triangular gem pointing left in the digit colour,
  and reads as "back". Note how KakaoTalk fits the 1440 square (whole screen, top only,
  stretched or cropped) in [docs/kakao-anomaly.md](docs/kakao-anomaly.md)
  section 2.
- **Bubble text margins.** Build and install `themes/anomaly`, force-stop
  KakaoTalk, open the self-chat (My profile > My Chatroom) and send a
  short word, one line and a message of three lines. Pass: in the
  one-line bubble the glyphs sit about as far from the membrane on the
  left as on the right, and the top and bottom about alike; the figures
  to compare against are in [docs/kakao-anomaly.md](docs/kakao-anomaly.md)
  section 3, "Text over the pane" (on the SM-F741N, L32 T25 R27 B24 px).
- **The app icon keeps its clear margin.** Build and install
  `themes/anomaly` with a higher version code and look at the phone's
  home screen. Pass: the blue ball is about half as wide as the other
  apps' icons, nothing is drawn behind it, and no dots show at the
  icon's corners (`icons.pin_box`). Seen on One UI, Android 17; the
  `form` step of `tests/check.py` covers only that the marks are made.
- **An unauthorised, then an authorised, install.** With a phone that
  has not allowed this PC (the debugging prompt not yet answered), press
  Phone in the window, or run `install themes/sample`. Pass: exit 4 and
  the notice "Tap Allow on the phone's screen". Tap Allow, press Phone
  again: the theme is installed and the notice says where to find it
  (More > Settings > Theme). With no cable: exit 3 and the "No phone"
  notice.
- **Words on the phone.** Build `themes/sample`, install it (the `build`
  verb above, or the window's Phone button), and check the editor's words
  against the phone: the bottom-bar tab names (the pointer's tooltips and
  the picture popovers) and the Settings > Theme path in the notice
  (FUTURE_WORK.md "Words not checked on the phone").
