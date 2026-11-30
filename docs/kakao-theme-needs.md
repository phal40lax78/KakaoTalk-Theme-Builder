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
