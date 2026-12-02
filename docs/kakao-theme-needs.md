# KakaoTalk theme: what is needed

Everything the theme APK must contain, with the values taken from the
phone page ([docs/reply.html](../../Chat-Session-Agent-Mk5/docs/reply.html), dark look) and the
overlay's bubble ([card::msg_bubble](../../Chat-Session-Agent-Mk5/native/overlay/src/card.rs)),
which already follow the game's phone. Sizes are xxhdpi px (3x the CSS px
in reply.html). Supersedes the colours and bubble shape in
[kakao-theme.md](kakao-theme.md); its image briefs for the rest still hold.

Resource names and sizes come from KakaoTalk 26.10.1's own Simple theme
module and the 2018 CQ Sera APK. Personal use; no game art.

## 1. Package

| Item | Value |
|---|---|
| Manifest permission | `com.kakao.talk.v2.theme` |
| Launcher activity | Kakao's sample `MainActivity` opening `kakaotalk://settings/theme/` |
| Strings | `app_name`, `theme_title`, `apply`, `install_kakaotalk` (en, ko) |
| Build | `res/values/colors.xml`, `res/drawable-xxhdpi/`, `res/drawable-sw600dp-xxxhdpi/` (tablet tab icons), aapt2 or a Gradle project |

## 2. Colours (61 keys, all opaque)

Source variables are reply.html's dark `:root` and `.chat` values.

| key | ARGB | reply.html source |
|---|---|---|
| **Ground** | | |
| theme_background_color | #FF0A0C10 | `--bg` |
| theme_body_cell_color | #FF0A0C10 | `--bg` |
| theme_body_secondary_cell_color | #FF0B1A1C | `--row` |
| theme_body_cell_pressed_color | #FF12262A | `--soft` |
| theme_body_cell_border_color | #FF2E4A4A | `--line` |
| theme_navigationbar_background_color | #FF0A0C10 | `--bg` |
| theme_navigationrail_background_color | #FF0A0C10 | `--bg` |
| **Text** | | |
| theme_title_color | #FFC4E6E2 | `--fg` |
| theme_title_pressed_color | #FFC4E6E2 | `--fg` |
| theme_title_color_selector | selector: title / title_pressed | |
| theme_paragraph_color | #FF8FB0AC | `--muted` |
| theme_paragraph_pressed_color | #FFC4E6E2 | `--fg` |
| theme_paragraph_color_selector | selector | |
| theme_description_color | #FF8FB0AC | `--muted` |
| theme_description_pressed_color | #FFC4E6E2 | `--fg` |
| theme_description_color_selector | selector | |
| theme_section_title_color | #FFFFF850 | `--q-proj` (`.shead` yellow) |
| **Header** | | |
| theme_header_cell_color | #FF0A0C10 | `--bg` |
| theme_header_color | #FF5EF6FF | `--hud-cyan` (`MESSAGES ›`) |
| thma11y_action_bar_title_font_color | #FFFFF850 | `--q-proj` |
| thma11y_title_color_selector | selector: #FFC4E6E2 / #FFFFF850 | |
| **Tabs** | | |
| theme_maintab_cell_color | #FF0A0C10 | `--bg` |
| thma11y_main_tab_bar_line_color | #FF2E4A4A | `--line` |
| theme_feature_browse_tab_color | #FF8FB0AC | `--muted` |
| theme_feature_browse_tab_focused_color | #FF5EF6FF | `--hud-cyan` |
| theme_feature_primary_color | #FF5EF6FF | `--hud-cyan` |
| theme_feature_primary_pressed_color | #FFFFF850 | `--accent` |
| theme_feature_primary_color_selector | selector | |
| theme_feature_gift_color_selector | selector, same two | |
| theme_feature_music_color_selector | selector, same two | |
| theme_tab_bannerbadge_background_color | #FFFF5D54 | `--bad` |
| theme_tab_lightbannerbadge_background_color | #FFFFF850 | `--accent` |
| **Chat room** | | |
| theme_chatroom_background_color | #FF0A0C10 | `--bg` |
| theme_chatroom_bubble_you_color | #FFC4E6E2 | `--m-ink` (text in received bubble) |
| theme_chatroom_bubble_me_color | #FF7DF2BE | `--s-ink` (text in sent bubble) |
| theme_chatroom_unread_count_color | #FFFFF850 | `--accent` |
| **Input bar** | | |
| theme_chatroom_input_bar_background_color | #FF0B0B0D | `.chat textarea` bg |
| theme_chatroom_input_bar_color | #FFC4E6E2 | `--fg` |
| theme_chatroom_input_bar_menu_button_color | #FF0B0B0D | same as bar |
| theme_chatroom_input_bar_menu_icon_color | #FF5EF6FF | `--hud-cyan` |
| theme_chatroom_input_bar_send_button_color | #FF5EF6FF | `.chat .primary::before` disc |
| theme_chatroom_input_bar_send_icon_color | #FF0A0C10 | its ink |
| thma11y_chat_tool_icon_bg | selector: #FF0C1618 / #FF12262A | `--card` / `--soft` |
| thma11y_chat_tool_text_color | selector: #FF5EF6FF / #FFFFF850 | |
| **Notification bar** | | |
| theme_notification_background_color | #FFFFF850 | `--accent` |
| theme_notification_background_pressed_color | #FFF0B537 | `--amber` |
| theme_notification_color | #FF0A0C10 | `--accent-fg` |
| **Share sheet** | | |
| theme_direct_share_background_color | #FF0C1618 | `--card` |
| theme_direct_share_button_color | #FF12262A | `--soft` |
| theme_direct_share_color | #FFC4E6E2 | `--fg` |
| **Buttons** | | |
| theme_button_background_color | #FF0C1618 | `--card` |
| theme_button_pressed_background_color | #FF12262A | `--soft` |
| theme_button_selected_background_color | #FFFFF850 | `--accent` |
| **Lock screen** | | |
| theme_passcode_background_color | #FF0A0C10 | `--bg` |
| theme_passcode_color | #FF5EF6FF | `--hud-cyan` |
| theme_passcode_keypad_background_color | #FF0A0C10 | `--bg` |
| theme_passcode_keypad_color | #FFC4E6E2 | `--fg` |
| theme_passcode_keypad_color_selector | selector | |
| theme_passcode_keypad_pressed_background_color | #FFFFF850 | `--accent` |
| theme_passcode_keypad_pressed_color | #FF0A0C10 | `--accent-fg` |
| theme_passcode_pattern_line_color | #FFFF5D54 | `--bad` |

Lowest text contrast: `--muted` on `--bg`, 7.3:1. All pass 4.5:1.

## 3. Message bubbles (9-patch, 122×112)

The shape is `msg_bubble` in card.rs, ×3:

| part | CSS px | xxhdpi px |
|---|---|---|
| nick at each top corner | 2 | 6 |
| bevel at the foot corner on the far side | 6 | 18 |
| tail: side runs on below the foot | 4 | 12 |
| tail: then slants back in to the foot | 5 | 15 |
| edge stroke | 1 | 3 |
| text padding x / y | 10 / 7 | 30 / 21 |

Received (`you`): tail at the bottom-left, bevel bottom-right.
Sent (`me`): mirrored, tail bottom-right, bevel bottom-left.
`_02` (continuation) files: same box, no tail, flat foot with the bevel kept.

| file | fill | edge |
|---|---|---|
| theme_chatroom_bubble_you_01/02_image | #FF0A1618 (`--m-fill`) | #FF6E9C98 (`--m-edge`) |
| theme_chatroom_bubble_me_01/02_image | #FF143129 (`--s-fill`) | #FF3FD99A (`--s-edge`) |

9-patch marks: stretch x 24..98, y 12..76 (clear of nicks, bevel and tail);
padding L30 R30 T21 B33 (`_01`, tail height added) or B21 (`_02`).
No glow, no halo: reply.html draws none.

### How the 9-patch handles bubble size

Android scales the bubble by stretching only the marked bands; everything
else is copied as drawn. That sets where shape detail may live:

| region | x band | y band | what Android does | allowed detail |
|---|---|---|---|---|
| four corners | fixed | fixed | copied pixel for pixel | anything: nick, bevel, tail |
| top and bottom edge, between corners | stretch | fixed | stretched sideways | must be uniform along x: a straight 3 px edge |
| left and right edge, between corners | fixed | stretch | stretched down | must be uniform along y: a straight 3 px edge |
| middle | stretch | stretch | stretched both ways | flat fill only |

So a slant, a notch or a tail is only safe where both axes are fixed. In
this spec that is the corners, and the corners are where `msg_bubble` puts
all its detail. The edge stays 3 px at any size because it is never
scaled, only repeated.

A fixed detail in the middle of an edge is possible: split that axis's
stretch mark into two bands around it. Each band then takes half of the
extra size, so the detail stays near the centre. Not used here.

Minimum bubble is the fixed parts alone, 48×36 px (24+24 by 12+24). Text
padding already exceeds that, so the limit is never hit. The tail is a
fixed 12 px tall at any bubble size.

## 4. Other images

| resource | size | what |
|---|---|---|
| theme_splash_image | 1440×2560 + 2560×1440 | `--bg` ground, `MESSAGES ›` header in `--hud-cyan` caps with a 6 px cyan underline, as `.chat .talk::before` |
| theme_passcode_background_image | 1440×1440 | flat `--bg` |
| theme_maintab_cell_image | 1080×144 9-patch | `--bg` with a 3 px `--line` rule on top (optional; the colours do the same) |
| theme_tab_{friend,chats,now,shopping,local,call,more,piccoma}_icon | XML in `res/drawable` | selector: `state_selected` → the `_focused_image` below, else the `_image`. KakaoTalk 26.10 reads these, not the PNGs directly (verified on the phone: without them the tab bar keeps Kakao's icons) |
| theme_maintab_ico_{friends,chats,now,shopping,local,call,more,piccoma}_image | 84×84 | 3 px outline glyph in `--muted` |
| …_focused_image | 84×84 | solid `--hud-cyan`; call tab solid `--bad` |
| same 16, tablet | 152×152 | in `drawable-sw600dp-xxxhdpi` |
| theme_passcode_01..04_image | 132×132 | 56 px square, 3 px `--q-dim` #6E9C98 outline, bottom-left corner cut 21 px (the `.qb` badge shape) |
| theme_passcode_01..04_checked_image | 132×132 | same, filled `--accent` #FFF850 |
| theme_profile_01_image | 240×240 | `--card` square, head silhouette in `--q-dim` |
| theme_find_add_friend_button_image | 126×102 | `--card` plate, top-right and bottom-left cut 21 px (`.row` shape), `+` in `--hud-cyan` |
| …_pressed_image | 126×102 | plate `--accent`, `+` in `--accent-fg` |
| thma11y_list_ico_arrowright | 18×36 | `›` chevron, `--muted`, as `MESSAGES ›` |
| thma11y_list_ico_arrowup | 36×18 | same, up |
| thma11y_passlock_keypad_back_button_icon | 108×108 | `⌫` outline in `--bad` |
| icon (launcher) | 144×144 | `--bg`, `--accent` border, `.primary` cut (top-right, bottom-left 30 px), envelope in `--hud-cyan` |
| theme_background_image, theme_chatroom_background_image | 1440×2880 | skip: flat colour, as reply.html |
| theme_body_cell_color_selector, theme_find_add_friend_button_image_selector, theme_notification_background, theme_passcode_keypad_background_color_land, theme_passcode_keypad_pressed_background_color_selector, thma11y_list_ico_arrowup_selector | XML in `res/drawable` | state selectors over the colours and images above, as the Simple module and CQ Sera ship them; `kakaotheme/contract.py` `drawables()` has the shapes |

A ground image only shows through the lists if `theme_body_cell_color`
is transparent (CQ Sera: alpha 0); an opaque cell colour hides it
everywhere but the header.

## 5. Not reachable by a theme

- Row shapes (`.row` cuts), section-head diamond and fading rule, the
  condensed `--hud` face, caps and tracking: KakaoTalk owns those. Only
  the drawn images carry the shape language.
- The system status bar.
- Text colour on badges and on the selected button.

## 6. The preview's views and zones

The preview (`kakaotheme/preview.py`) draws four phone views of a built
theme: home, chat, lock (the passcode screen) and bubbles. They are the
editor's surface: each comes with a `<view>.zones.json`, the boxes of
everything on the phone, written in the same draw pass as the pixels so a
box cannot drift from what it covers. A zone says which colour role it
shows, or which picture key a dropped file sets, and what a click does
(colour it, edit the bubble, go to another view). The full field list is in
the module docstring of `kakaotheme/preview.py`; it is the one place the
schema is written down. Not every part of KakaoTalk is on the phone (see
section 5): only what a theme can change has a zone. Rects are in the
720x1440 render; `bubbles` is 720x1180.

### Views

| view | what it shows | way in |
|---|---|---|
| home | the friends list over the home picture, the tab bar | the Home pill |
| chat | a chat room: bubbles of both sides, the date pill, the notification bar, the input bar | the Chat pill |
| lock | the passcode screen: four circles, the keypad, key 5 pressed | the Lock screen pill, or the `<` at the top left of home; its own `<` at the top left leads home |
| apps | the phone's own app screen: the theme's launcher icon and name (the title in the phone's language); the other apps, the search bar and the dock are blank grey tiles | the Apps pill |
| bubbles | the bubble sheet with a line at each stretch band and the padding box | Fine-tune only (no zones) |

The apps view shows the app icon where the user meets it, among other
apps, which are blank grey tiles with no letter or name so that only the
theme's icon draws the eye. Nothing else on it is the theme's (the wallpaper, the other apps and
the bars are the phone's), so its one zone is the launcher picture. The
toolbar's app icon is a second drop zone for the same picture. The titles,
the version and the id are not edited on the phone: the toolbar's name box
and Info hold them, and the id is made from the title at the first save.
The id is the app: it is kept in `form.json` and names the package
(`talk.theme.<id>`), the key's alias and the build folder, so a renamed or
copied theme folder is still the same app and its `key.jks` still signs
it. Only Save As makes a new id, a new package and a new key.

### Where a dropped picture goes

| form key | element | zones |
|---|---|---|
| `home` | the base of home (the header, rows and nav go clear over it) | 1 |
| `chat` | the base of chat | 1 |
| `anchor` | not a place: a drag on a ground picture wider than 1:2 moves its crop | 0 |
| `bubble.file` | every bubble, both sides (one picture; the tail is in it) | all bubbles |
| `tabs.<name>` | the whole 90x96 column of that tab on home, not just the icon | 1 each |
| `passcode.0` to `3` | the four circles of lock (one picture sets the empty and the checked look) | 1 each |
| `keypad_back` | the delete key of lock | 1 |
| `profile` | every avatar: 9 on home, 3 on chat (outlined together) | 12 |
| `add_friend` | the button at the top right of home | 1 |
| `launcher` | the toolbar's app icon | not on the phone |

A colour zone is not a drop target: a file dropped on it falls through to
the zone below. An empty tab icon, profile photo, passcode slot,
add-friend button or keypad back key is drawn the way KakaoTalk's own
looks (`Preview.own`), since KakaoTalk keeps its own picture there; any
other empty slot draws a grey placeholder. A click on one opens the file
picker.

A new form is KakaoTalk 26.10's default light theme (`form.PRESETS`
`kakao`, `form.KAKAO_KEYS`, read from the app's own resource table): a
colour key whose role is still at its KakaoTalk value keeps KakaoTalk's
exact value for that key, so the untouched theme matches the app key for
key. Three keys are not their resource value but what the stock app
draws, measured on the phone: the section titles #191919, the More
tab's ground #F5F5F5 and the unselected pills #F2F2F2. The drawn bubbles are #FEE500 and #FFFFFF at roundness 1, with the
tail at the top outer corner of the first bubble, as in KakaoTalk's
`chatroom_message_bubble_me_bg_n`.

### Which element carries which colour

- **bg**: with no home picture, the whole of home (status strip, header,
  rows, the gap and the nav bar). With one, only the tab bar and the nav
  bar. Also the lock screen and its keypad.
- **chat_bg**: the base of chat, seen between the bubbles when there is no
  chat picture.
- **card**: the birthday card on home, the date pill on chat.
- **pressed**: the pressed row on home, the text field's fill on chat.
- **line**: the muted-chat bell, shown beside one favourite on home.
  KakaoTalk 26 draws no row dividers and no line over the tab bar, so
  neither does the preview; in the app the bell is in the chats list.
- **text**: the clock and battery, the titles, the row names, the icons of
  the bars, the lock prompt and its digits, the nav pill.
- **subtext**: the status lines, the date, the sender names, the times.
- **accent**: the section titles, the unread counts, the notification
  bar, the send button, the pressed key 5.
- **accent2**: shows nowhere on these views. Its keys are the pressed
  feature colour, the pressed notification and the light banner badge,
  which a probe theme (one colour per key, on the phone) found on no
  screen.
- **on_accent**: the text and chevron on the notification bar, the send
  arrow, the digit on key 5.
- **me_text**, **you_text**: the text inside the bubbles of that side.
- **input_bar**: the bar, and the plus button's circle (the same colour,
  so the circle cannot be seen).
- **bubble.me_fill**, **me_border**, **you_fill**, **you_border**: the
  drawn bubbles of that side. They are not roles. A click on a bubble opens
  the bubble popover, not a colour.

The tabs' "3" and "N" badges are KakaoTalk's own: red (#FF462B, the badge
colour of its settings) with white text under any theme, since no theme
key reaches them; `theme_tab_bannerbadge_background_color` paints the
tooltip that sometimes points at the tab bar. A muted tab icon is the
picture tinted with `subtext`. None of these has a colour of its own to
click. Colours
that no element on the phone shows (`feature_primary`, the share sheet's
and the buttons' colours, the lock screen's pattern line) are set from
their role's row in the colour list only.

### Stacking and clicks

A point goes to the zone with the highest `z`, then the smaller one: 0 the
ground, 1 cell fills and cards, 2 text and icons, 3 bars, 4 what sits on a
bar. A drop goes to the highest zone that takes a picture. Zones that show
one picture (the avatars, the bubbles of one side) share a `group` and are
outlined together. A colour whose palette name is `clear` (a cell over a
home picture) records no zone, so a click falls through to the ground.
