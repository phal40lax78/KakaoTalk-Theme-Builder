# KakaoTalk Theme: PHONE CANON (Cyberpunk 2077 phone UI)

Winner: **PHONE CANON**, scored 22.5 against 16 and 14.5. No disqualifier. It is the only concept built from the phone screens, it has a complete image set, and it failed no checks.
Its problems can all be fixed: too much bloom, loud dividers, a thin margin on sent text, hooks that depend on layout, and corner marks the avatar mask cuts off. All are fixed below.

**Grafted in:**
- From RELIC: a yellow unread count, the clearest unread signal of the three (it replaces green, which blended with the sent bubble).
- From NETRUNNER: frame chrome from load_all, meaning a thin rule with an end tick and a micro caps label, placed only in corners.
- From NETRUNNER: a second inner rim on the received bubble, placed inside the stretch zone.
- From RELIC: the flat tab-bar colour has to look right with no image.

## Look

- **Friends list.** Near-black ground with a maroon cast. Names in bright cyan, status lines in dim cyan. Section heads in small coral-red caps.
- **Rows.** Thin muted-red rules between rows. A pressed row turns dark amber with yellow text, like the selected contact in the phone's Contacts list.
- **Bottom tabs.** Outlined dim-cyan glyphs on a darker strip under a red top rule. The active tab is solid cyan with a cyan underline bar. The Call tab is coral red.
- **Chat room.** Their messages: near-black plates with a teal-grey edge and pale mint text. Yours: deep green plates with a bright green edge and near-white text. Both are cut top-left and bottom-right.
- **Glow.** Only the first bubble of your own run glows.
- **Input bar.** A dark speech plate with cyan typed text. The send key is a green chip.
- **New-message bar.** A solid yellow plate with dark text. It is the one hot element in the chat room.
- **Lock screen.** Maroon-black ground with a cyan "LOCKED" toast header and corner chrome. Four empty chamfered cyan sockets fill solid cyan as you type. The pattern line is red. Pressed keys flash yellow.
- **Phone notification bar.** The system status bar is out of the theme's reach. Inside the app, the action bar is maroon-black with a cyan caps title.

## Rules

- **Shape:** corners are cut 45 degrees at top-left and bottom-right on every plate, bubble, slot, button and icon body. Never a radius. The other two corners stay square.
- **Tails:** flat right-angle steps, never curves.
- **Line:** 1-3 px at xxhdpi.
  - Received edges: teal-grey `#70BDC8`.
  - Dividers: muted red `#A63E4A`.
  - Tab-bar top rule and pattern line: red `#E8003A`.
- **Tab state:** shown by an underline bar (60x4 at y=78).
  - Cyan `#7CFDFB` under the active tab.
  - Red `#F45A63` under the Call tab.
- **Selected:** amber fill `#3E2B14` with yellow text `#FADD64`.
  - The solid yellow plate `#FCE454` is only for the new-message bar, pressed keys, selected buttons and the light badge.
- **Verbs and section heads:** coral red `#FF5A50` (Call tab, backspace, FAVORITES), like CALL/CLOSE in the thread.
- **Type:** caps with about 8-10% tracking for headers, tabs, section titles and micro tags. Message text stays sentence case. Micro tags are at least 28 px, or leave them out.
- **Glow:** one pass of the element's own colour at 35%, 2 px wide. It goes only on the primary element of each screen:
  - me_01 (not me_02)
  - the yellow bar
  - filled passcode slots
  - the launcher envelope
- **Halo:** a 2-3 px `#08080D` halo under every glyph and edge, so marks hold on any ground.
- **Chrome:** thin rule, 12 px 45-degree end tick, micro caps label in `#6A2F3C`. Corners only. Never put a mark at a fixed y position that has to line up with the app's header or input bar.

## Colours

All 61 values are opaque, so no alpha compositing is needed. Contrast is WCAG 2, recomputed from these exact values. Text must reach 4.5:1 and lines 3:1.

Keys named `_selector` are XML state lists, not colours. The value shown is their default state. Write each one like this:

```xml
<selector xmlns:android="http://schemas.android.com/apk/res/android">
  <item android:state_pressed="true" android:color="@color/theme_title_pressed_color"/>
  <item android:color="@color/theme_title_color"/>
</selector>
```

| key | #AARRGGBB | what it paints | source |
|---|---|---|---|
| **Ground** | | | |
| theme_background_color | #FF16040A | friends/chats list ground | msg_ground #190105, a little darker |
| theme_navigationbar_background_color | #FF0E0206 | system nav bar | matches tab bar |
| theme_navigationrail_background_color | #FF0E0206 | tablet nav rail | matches tab bar |
| **Lists** | | | |
| theme_body_cell_color | #FF16040A | list row ground | same as ground |
| theme_body_secondary_cell_color | #FF1E0A10 | More tab, settings groups | maroon step toward pause_panel |
| theme_body_cell_pressed_color | #FF3E2B14 | pressed row | contacts_selected_row fill |
| theme_body_cell_border_color | #FFA63E4A | row divider (3.2:1 on ground) | **fixed**: quieter than #B4424C (3.6:1), still passes 3:1 |
| theme_title_color | #FF6EE6E8 | friend and room names (13.4:1) | contacts cyan, brightened |
| theme_title_color_selector | #FF6EE6E8 | XML: default title_color, pressed title_pressed_color | selector |
| theme_title_pressed_color | #FFFADD64 | name on pressed row (10.0:1) | contacts_selected text |
| theme_paragraph_color | #FF79D8D8 | last-message preview, body text (12.0:1) | contacts_list_text bright |
| theme_paragraph_color_selector | #FF79D8D8 | XML: default paragraph_color, pressed paragraph_pressed_color | selector |
| theme_paragraph_pressed_color | #FFFADD64 | preview on pressed row (10.0:1) | contacts_selected text |
| theme_description_color | #FF4CB4BD | status messages, timestamps (8.1:1) | hudTextDim |
| theme_description_color_selector | #FF4CB4BD | XML: default description_color, pressed description_pressed_color | selector |
| theme_description_pressed_color | #FFFADD64 | description on pressed row (10.0:1) | contacts_selected text |
| theme_section_title_color | #FFFF5A50 | FAVORITES / FRIENDS heads (6.5:1, 6.2:1 on secondary) | hudChrome |
| **Header** | | | |
| theme_header_cell_color | #FF190105 | action bar ground | msg_ground |
| theme_header_color | #FF6EC6C9 | action bar title and icons (10.1:1) | msg_header_MESSAGES ink |
| **Tabs** | | | |
| theme_maintab_cell_color | #FF0E0206 | tab bar ground, must look right alone | one step below ground; graft (RELIC fallback habit) |
| theme_feature_browse_tab_color | #FF4CB4BD | browse tab label, idle (8.1:1) | hudTextDim |
| theme_feature_browse_tab_focused_color | #FF7CFDFB | browse tab label, focused (16.4:1) | contacts_tab_cyan_line |
| theme_feature_primary_color | #FF5EF6FF | feature icon accent (15.3:1) | hudText |
| theme_feature_primary_pressed_color | #FFFCE454 | pressed feature icon (15.5:1) | hudPrimary |
| theme_feature_primary_color_selector | #FF5EF6FF | XML: default feature_primary_color, pressed feature_primary_pressed_color | selector |
| theme_feature_gift_color_selector | #FF5EF6FF | XML: same two states as feature_primary | selector |
| theme_feature_music_color_selector | #FF5EF6FF | XML: same two states as feature_primary | selector |
| **Chat room** | | | |
| theme_chatroom_background_color | #FF190105 | chat room ground | msg_ground |
| theme_chatroom_bubble_me_color | #FFF0FFF8 | text in sent bubble (7.6:1 on #255C44) | msg_sent bright, lifted; **fixed**: fill moved to #255C44 (was 5.35:1 on #317555) |
| theme_chatroom_bubble_you_color | #FFA0F6C9 | text in received bubble (13.6:1 on #1B1B1B) | msg_recv text bright |
| theme_chatroom_unread_count_color | #FFFCE454 | unread "1" beside bubbles (15.6:1) | **graft** (RELIC): was green #21FE64, which blended with the sent bubble |
| **Input bar** | | | |
| theme_chatroom_input_bar_background_color | #FF0B1218 | input bar ground | hudPlate, made opaque |
| theme_chatroom_input_bar_color | #FF5EF6FF | typed text (14.5:1) | hudText |
| theme_chatroom_input_bar_menu_button_color | #FF0B1218 | "+" button plate | same as bar |
| theme_chatroom_input_bar_menu_icon_color | #FF5EF6FF | "+" glyph (14.5:1) | hudText |
| theme_chatroom_input_bar_send_button_color | #FF52D09E | send chip (9.8:1 against bar) | msg_sent vivid |
| theme_chatroom_input_bar_send_icon_color | #FF12060A | send glyph (10.3:1 on green) | hudOnPlate |
| **Notification** | | | |
| theme_notification_background_color | #FFFCE454 | new-message bar | hudPrimary |
| theme_notification_background_pressed_color | #FFE7FA77 | pressed bar | pause_selected_text |
| theme_notification_color | #FF12060A | text on bar (15.5:1, pressed 17.4:1) | hudOnPlate |
| **Share** | | | |
| theme_direct_share_background_color | #FF1B1B1B | direct-share sheet ground | msg_recv fill |
| theme_direct_share_button_color | #FF0B1218 | direct-share button plate | hudPlate, opaque |
| theme_direct_share_color | #FF5EF6FF | direct-share text (13.2:1 on sheet, 14.5:1 on button) | hudText |
| **Lock screen** | | | |
| theme_passcode_background_color | #FF190105 | lock ground | msg_ground |
| theme_passcode_color | #FF5EF6FF | lock prompt (15.4:1) | hudText |
| theme_passcode_keypad_background_color | #FF0E0206 | keypad ground | tab-bar black |
| theme_passcode_keypad_color | #FF6EC6C9 | digits (10.3:1) | msg header ink |
| theme_passcode_keypad_color_selector | #FF6EC6C9 | XML: default keypad_color, pressed keypad_pressed_color | selector |
| theme_passcode_keypad_pressed_background_color | #FFFCE454 | pressed key | hudPrimary |
| theme_passcode_keypad_pressed_color | #FF12060A | digit on pressed key (15.5:1) | hudOnPlate |
| theme_passcode_pattern_line_color | #FFE8003A | pattern line (4.3:1) | hudLine |
| **Buttons** | | | |
| theme_button_background_color | #FF1E1216 | button plate | hudTagFill, opaque |
| theme_button_pressed_background_color | #FF3E2B14 | pressed button | contacts_selected_row fill |
| theme_button_selected_background_color | #FFFCE454 | toggle-on button (KakaoTalk sets the label colour) | hudPrimary |
| **Badges** | | | |
| theme_tab_bannerbadge_background_color | #FFC41230 | tab count badge (white digits 6.0:1) | CALL red deepened |
| theme_tab_lightbannerbadge_background_color | #FFFCE454 | light badge / new dot (dark digits 15.5:1) | contacts_A_badge tone |
| **a11y** | | | |
| thma11y_action_bar_title_font_color | #FFFCE454 | a11y action-bar title (15.6:1) | hudPrimary |
| thma11y_chat_tool_icon_bg | #FF1E1216 | XML: default #FF1E1216, pressed #FF3E2B14 | selector |
| thma11y_chat_tool_text_color | #FF5EF6FF | XML: default #FF5EF6FF (14.0:1), pressed #FFFADD64 (10.0:1) | selector |
| thma11y_main_tab_bar_line_color | #FFE8003A | rule above tab bar (4.4:1) | hudLine |
| thma11y_title_color_selector | #FF6EE6E8 | XML: default #FF6EE6E8, pressed #FFFADD64 | selector |

## Images

Sizes are xxhdpi. All marks are original drawings: nothing is traced, and there are no game logos.

| resource | size | brief |
|---|---|---|
| theme_splash_image | 1440x2560 + 2560x1440 | Ground `#190105`, with a vertical gradient to `#0E0206` at the bottom. At 40% height, an original header: 56 px envelope glyph `#6EC6C9`, caps "MESSAGES" (~96 px, condensed, 8% tracking), 48 px ">" chevron, then "KAKAO" in `#A2F4FF`. A 6 px `#7CFDFB` underline under MESSAGES and a 6 px `#F45A63` underline under KAKAO. A 2 px `#4E161B` rule runs on to 70% of the width. Below that, one empty received plate (`#1B1B1B`, 3 px `#70BDC8` edge, 24 px cuts) holding a cyan block cursor with 35% bloom. Corner chrome bottom-left: a rule with an end tick and "VER_KT01" in `#FF5A50` at 32 px. 3 px halo on everything. Landscape: same group, centred, 1.0x. |
| theme_background_image | 1440x2880 | Skip (see Optional). |
| theme_chatroom_background_image | 1440x2880 | Flat `#190105`. Top-right corner only: a 2 px `#4E161B` rule 320 px long with a 12 px 45-degree tick, and "VER_MSG" in `#6A2F3C` at 28 px, inset 48 px from the edges. No full-width rules. The rest is flat, so bubbles always sit on solid colour. |
| theme_passcode_background_image | 1440x1440 | Ground `#190105`. Upper third: 64 px cyan envelope plus caps "LOCKED" in `#A2F4FF` (90 px, 10% tracking). Bottom-left and top-right corners: chrome rules, 2 px `#4E161B`, with ticks and a micro tag "SEC_01" in `#6A2F3C` at 28 px. No plate and no "ENTER CODE" label, because KakaoTalk places its own prompt and slots. Lower half is empty. 3 px halo. |
| theme_maintab_cell_image | 1080x144 9-patch | Fill `#0E0206`. A 2 px `#E8003A` line along the top, full width. A 1 px `#4E161B` line 6 px below it. In the outer 24 px at each end, the red line drops 10 px at 45 degrees (corner cut). |
| theme_maintab_ico_friends_image / _focused_image | 84x84 (152x152) | Original classic receiver, tilted 30 degrees, inside a 52 px box. Normal: 3 px `#4CB4BD` outline. Focused: solid `#7CFDFB` plus a 60x4 cyan underline at y=78. 2 px halo. |
| theme_maintab_ico_chats_image / _focused_image | 84x84 (152x152) | Envelope 54x38 with a V flap. Bottom-right corner cut 8 px. Normal: 3 px `#4CB4BD` outline. Focused: solid `#7CFDFB`, flap in `#12060A`, cyan underline. Halo. |
| theme_maintab_ico_now_image / _focused_image | 84x84 (152x152) | 10 px dot with two quarter-arcs at its upper right. Normal: `#4CB4BD` 3 px. Focused: `#7CFDFB` 4 px plus underline. Halo. |
| theme_maintab_ico_shopping_image / _focused_image | 84x84 (152x152) | Trapezoid bag, top-left and bottom-right cut 8 px, squared handle. Normal: 3 px outline. Focused: solid cyan with the handle cut out, plus underline. Halo. |
| theme_maintab_ico_local_image / _focused_image | 84x84 (152x152) | Pin with a 30 px diamond head on a 20 px stem. Normal: outline. Focused: solid `#7CFDFB` diamond, 8 px `#12060A` centre dot, underline. Halo. |
| theme_maintab_ico_call_image / _focused_image | 84x84 (152x152) | Horizontal handset with three 3 px ticks above. Normal: 3 px `#B4424C` outline. Focused: solid `#FF5A50` plus a 60x4 `#F45A63` underline. Halo. |
| theme_maintab_ico_more_image / _focused_image | 84x84 (152x152) | Three bars, 4 px tall, 10 px apart: 28 / 44 / 36 px long, left-aligned. Normal: `#4CB4BD`. Focused: the middle bar becomes a 44x12 `#FCE454` plate, the others turn `#7CFDFB`, plus underline. Halo. |
| theme_maintab_ico_piccoma_image / _focused_image | 84x84 (152x152) | Open book, two 24x34 pages, outer corners cut 6 px. Normal: outline. Focused: solid cyan pages, 2 px `#12060A` spine, underline. Halo. |
| theme_chatroom_bubble_me_01_image | 122x112 9-patch | Fill **`#255C44`**. 3 px `#52D09E` edge. 1 px `#84FFE2` highlight at 40%, along the top edge only. 14 px cuts top-left and bottom-right. Tail: a 10x12 flat step out of the top-right edge (y=10..22), in the edge colour. Bloom: `#52D09E` at 35%, 2 px. 2 px halo. |
| theme_chatroom_bubble_me_02_image | 122x112 9-patch | Same as me_01, but no tail and **no bloom**. Keep a 10 px empty margin on the right so runs line up. |
| theme_chatroom_bubble_you_01_image | 122x112 9-patch | Fill `#1B1B1B`. 2 px `#70BDC8` edge. 14 px cuts top-left and bottom-right. Tail: a 10x12 step out of the top-left edge (y=10..22). Second rim (graft): a 1 px `#318488` rule 4 px inside the bottom edge, from x=42 to x=92, so it sits inside the stretch zone. No bloom. 2 px halo. The bottom-left kink is dropped. |
| theme_chatroom_bubble_you_02_image | 122x112 9-patch | Same as you_01 without the tail. Keep a 10 px left margin. |
| theme_passcode_01..04_image | 132x132 each | 56x56 square, centred. 12 px cuts top-left and bottom-right. 3 px `#318488` outline, no fill. A 40x3 `#6A2F3C` tick at y=104. 3 px halo. No micro index (too small to read). |
| theme_passcode_01..04_checked_image | 132x132 each | Same square, filled `#5EF6FF`, with a 3 px `#55DEE7` edge. Bloom `#5EF6FF` at 35%, 2 px. The tick turns `#E8003A`. Halo. |
| theme_profile_01_image | 240x240 | Full square `#390711`. Centred: an original generic head-and-shoulders silhouette in `#F05058`, kept inside the central 160 px circle. A 2 px `#E8003A` bar 80 px wide, centred at y=48. No corner tag and no corner cuts, because KakaoTalk masks the avatar. |
| theme_find_add_friend_button_image / _pressed_image | 126x102 | Normal: a 110x80 plate, `#1E1216`, 2 px `#318488` edge, 12 px cuts. Inside, a 36 px handset with a "+" in `#5EF6FF`. Pressed: plate `#FCE454`, glyph `#12060A`, 35% yellow bloom. 2 px halo on both. |
| thma11y_list_ico_arrowright | 18x36 | ">" from two 3 px strokes, sharp point, square caps, 20 px tall. `#6EC6C9`, 1 px halo. |
| thma11y_list_ico_arrowup | 36x18 | The same chevron, pointing up. |
| thma11y_passlock_keypad_back_button_icon | 108x108 | Pentagon tag 60x40: pointed left end, square right end with the bottom-right corner cut 8 px. 3 px `#FF5A50` outline with an "x" of two 3 px strokes inside. 2 px halo. |
| icon (launcher) | 144x144 | Fill `#190105`. 20 px cuts top-left and bottom-right (the cut corners are transparent). 3 px `#E8003A` edge. A 64 px solid `#7CFDFB` envelope with 35% bloom. Under it, a 56x5 cyan bar and a 20x5 `#F45A63` bar. |

**theme_chatroom_bubble_me_01_image**
- Stretch: x 30..80, y 30..80 (clear of both cuts and the tail).
- Padding: L20 R30 T14 B14. The tail sits inside R30.

**theme_chatroom_bubble_me_02_image**
- Stretch: x 30..80, y 30..80.
- Padding: L20 R30 T14 B14, so its text lines up with me_01.

**theme_chatroom_bubble_you_01_image**
- Stretch: x 42..92, y 30..80. The inner bottom rule (x 42..92) stretches with the bubble.
- Padding: L30 R20 T14 B14. The tail sits inside L30.

**theme_chatroom_bubble_you_02_image**
- Stretch: x 42..92, y 30..80.
- Padding: L30 R20 T14 B14.

**theme_maintab_cell_image**
- Stretch: x 40..1040. No vertical stretch, no padding.
- The corner drops stay outside the stretch zone.

## Optional

- **theme_background_image (list): skip.** Flat `#16040A` keeps the red dividers and cyan names clean. KakaoTalk's header height changes per device, so any fixed rule would sit in the wrong place. If you want texture later, use RELIC's hex-dump column: right 30% only, `#3A0E16` (under 1.4:1), fading out at the top and bottom, glyphs 28 px or larger.
- **theme_chatroom_background_image: use, corner chrome only.** It is cheap and adds the frame language. Every mark is in a corner, so it cannot collide with bubbles, the header or the input bar.
- **theme_maintab_cell_image (tab strip): use.** The red top rule is the strongest phone-canon cue, and the 9-patch handles any width. If your KakaoTalk version ignores it, `theme_maintab_cell_color` plus `thma11y_main_tab_bar_line_color` still draw the same dark bar with a red rule.

## Alternatives kept

**RELIC / CORPO RED (16)**
- The whole app sits inside the pause-menu panel: maroon ground, dim red text, and cream-yellow `#E7FA77` on `#430C1A` for anything pressed.
- Hex-dump ghosts sit in the margins. Cyan appears only on the send button.
- Pick it for a warm, low-blue night theme, or to match the pause or journal screens instead of the phone.
- Costs: red text on maroon is tiring over long threads, and body text sits near 4.7:1. Sent and received bubbles look alike at a glance.

**NETRUNNER / ICE (14.5)**
- A breach terminal: true black, cyan everywhere, a green "done" sent bubble, and yellow kept for the CTA alone.
- Scanlines, an ICE grid and a breach-puzzle lock screen.
- Pick it for a generic neon-hacker look or the highest raw contrast.
- Costs: flat single-hue hierarchy, glare at night, 1 px rims that alias, and a lock screen and texture not found in the game's phone.
- Its translucent pressed wash would need pre-blending to an opaque colour.

## Open points

- **What a theme cannot change.**
  - Font: KakaoTalk uses its own or the system font. The caps and tracking only exist in your drawn images, and list names stay sentence case.
  - Layout: row heights, header and input-bar positions, slot positions, avatar mask shape.
  - Motion: no glow or flicker animation, no transitions.
  - Text colour on `theme_button_selected_background_color` and on both badges.
  - The system status bar.
- **Unverified roles.**
  - Exactly which views each key paints. Check `theme_direct_share_button_color` (a plate or a glyph?), `theme_body_secondary_cell_color`, `theme_feature_browse_tab_*` and the `thma11y_*` keys on the device.
  - Badge digits are assumed white on `#C41230` and dark on `#FCE454`. Check both.
  - Some versions may ignore `theme_maintab_cell_image` or the newer tabs (piccoma, shopping, now). Their flat colours must stand alone.
  - `bubble_me_color` may also colour "me" text in places with no bubble, such as reply previews. Check it is readable there.
- **Screens the theme doesn't reach** (gift, pay, some settings) keep KakaoTalk's yellow brand. They may clash with the yellow bar.
- **One-word bubbles** under about 60 px wide will crowd the tail step. Check a short "ok" on the device.
- **Chamfers:** if a 9-patch guide is one pixel off, the cuts smear into soft corners. Check every bubble in the 9-patch preview.