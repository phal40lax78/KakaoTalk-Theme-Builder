# Future work

Open problems: what is still to find out or to do. Each says why it waits
and what closing it would take. Deliberate deferrals - what was knowingly
left as it is - are in [DEFERRED.md](DEFERRED.md).

## CI held on billing

The account's GitHub Actions jobs fail at once on billing ("recent
account payments have failed or your spending limit needs to be
increased"), as in Chat-Session-Agent-Mk5 since 2026-10-28. So
`test.yml` fails on every push until that is fixed; `tests/check.py
quick` run by hand is the only check. Closing it: fix the payment or
raise the spending limit, then re-run the latest `test` run.

## Empty picture slots are drawn by eye

The preview draws an empty tab icon, profile photo, passcode slot,
add-friend button and keypad back key to look like KakaoTalk's own
(`Preview.own`). The colours and sizes were measured on the phone, but
the shapes of the tab icons, the call tab and the keypad back key are
approximations. Closing it: trace each from KakaoTalk's vector drawables
in `data/ref/kakao_default/` into paths, as the profile glyph is.

## A reinstalled theme may keep its old colours

On the phone (KakaoTalk 26.10.2), a theme installed over itself with a
changed colour kept showing the old one: a test theme rebuilt with the
line role set to bright red, installed with `adb install -r` (also with a
higher version code), force-stopped and re-applied, still drew the muted
bell in its first build's grey. A brand-new package showed its colours
exactly. So KakaoTalk seems to cache a theme's colours per package. If so,
Build then Phone does not show an edit to a theme already on the phone.
Closing it: confirm with an uninstall before the install, and if that
works, have the install step uninstall first (the phone then asks Play
Protect again, which blocks a targetSdk 33 package until "Install anyway").

## The editor window: what is still open

The one-window editor is whole: the phone, the toolbar (app icon, name,
menu, Save, the getting-ready chip, Build, Phone), the palette, Fine-tune
and the documents. What is left:

- There is no undo or redo. A wrong colour is put back by hand, or by
  closing the theme with Don't save. Undo would take a history of
  `set` batches in `Wiz`, replayed through the worker (a drop's `put` has
  to be undone too, and so does the picture it copied into `src/`).
- The colour popover has swatches and a hex box, no HSV picker. A picker
  would be a WPF control of its own (a square and a hue bar), or the
  system colour dialog, which brings the old Win32 look.
- Editing waits for Python on a first launch: about 50 MB, 30 to 90 s
  with nothing on the phone to draw, and none at all when a suitable Python
  is on the PATH. Java and the Android tools download behind the editor.
  Editing from the first second would need Python shipped inside the app
  folder, which is a packaging change in `tools/publish.py`.
- Nothing tests the window itself (the menu, the name box's focus rules,
  the Save / Don't save / Cancel bar, the chip's popover, a close with a
  question): no test drives a real window, mouse or keyboard, so
  [TESTING.md](TESTING.md) lists them as Tier 1 by hand. What they call is
  tested without a window.
- Closing the window while a build or an install runs leaves its Python
  process to finish by itself; nothing stops it or waits for it.
- A run of `tests/check.py gui` discards the unsaved new theme (the copy
  `data/work/_new_1`) the window may have: the worker has one place for
  it, and the check uses it. A data folder given by an environment
  variable would let the checks keep their own.
- The editor has no slot for the lock-screen ground
  (`theme_passcode_background_image`). A hand-made theme that names it
  builds, but the form import drops it. A slot would be a `slots.py` entry
  and a drop zone on the lock view.
- The Android licence banner opens Google's terms in the browser; the
  agreement is recorded only in `data/settings.json`. The packages come
  straight from Google's list, not through `sdkmanager`, so no
  `android-sdk/licenses/` files are written; an `sdkmanager` run on that
  folder later would ask again.

## Words not checked on the phone

The editor names KakaoTalk's bottom-bar tabs 친구, 채팅, 지금, 쇼핑,
동네, 통화, 더보기, 픽코마 (Friends, Chats, Now, Shopping, Local, Call,
More, Piccoma) in the pointer's tooltip and the picture popover of each
tab column (the `img_tabs_*` strings). After an install it also says
where the theme is: 카카오톡 > 더보기 > 설정 > 테마 (`nt_installed`). Both
come from the contract's resource names, not from the phone; `now`,
`local` and `call` are guesses. The same goes for the lock screen: the
preview draws it from the contract's keys (circle size, the keypad's
grid, key 5 pressed), not from a screenshot of KakaoTalk's. Closing it:
the Tier 2 "Words on the phone" and "Lock screen and app icon" checks,
then fix the `Loc` strings in `gui/ThemeBuilder/Loc.cs` and the lock
layout in `kakaotheme/preview.py` to match.

## No test past the contract check

Tier 0 checks that a theme's `theme.json` matches the contract, not that
the cuts are right: nothing holds [ninepatch](kakaotheme/ninepatch.py),
[icons](kakaotheme/icons.py) or [ground](kakaotheme/ground.py) to a known
output. A golden per step (a small theme in `tests/`, its cut PNGs
compared pixel for pixel) would make them Tier 0; until then a build and
a look at the preview (Tier 1) is the check.

## `save` leaves unused pictures in `src/`

A picture replaced or cleared in the working copy is not deleted from the
saved theme's `src/` by `save` (the old image is never deleted, as with
`slot`). So Replace, which copies the new file into `src/` (a clashing
name gets `_2`, `_3`), leaves the old one behind, and Remove leaves its file. A
theme that is replaced often collects them. A tidy-up pass for files no
`form.json` key points to is not written; it would have to keep what the
undo history (see above) may still need.
