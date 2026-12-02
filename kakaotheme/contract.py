"""The KakaoTalk 26.10 theme contract: what an APK must contain for the v2 theme to read it.
Holds only names, sizes and templates, no theme values (those come from the theme's theme.json):
the colour keys and their selectors, the tab icon names, the XML drawables, the image resource
names with their box sizes, the manifest and the launcher activity.
Read by manifest.py (to validate), ninepatch.py, icons.py, ground.py and resources.py."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# the 51 plain colour keys, in the order colors.xml lists them (the ten selectors make up the 61)
COLOR_KEYS = (
    "theme_background_color", "theme_body_cell_color", "theme_body_secondary_cell_color",
    "theme_body_cell_pressed_color", "theme_body_cell_border_color",
    "theme_navigationbar_background_color", "theme_navigationrail_background_color",
    "theme_title_color", "theme_title_pressed_color", "theme_paragraph_color",
    "theme_paragraph_pressed_color", "theme_description_color", "theme_description_pressed_color",
    "theme_section_title_color", "theme_header_cell_color", "theme_header_color",
    "thma11y_action_bar_title_font_color", "theme_maintab_cell_color",
    "thma11y_main_tab_bar_line_color", "theme_feature_browse_tab_color",
    "theme_feature_browse_tab_focused_color", "theme_feature_primary_color",
    "theme_feature_primary_pressed_color", "theme_tab_bannerbadge_background_color",
    "theme_tab_lightbannerbadge_background_color", "theme_chatroom_background_color",
    "theme_chatroom_bubble_you_color", "theme_chatroom_bubble_me_color",
    "theme_chatroom_unread_count_color", "theme_chatroom_input_bar_background_color",
    "theme_chatroom_input_bar_color", "theme_chatroom_input_bar_menu_button_color",
    "theme_chatroom_input_bar_menu_icon_color", "theme_chatroom_input_bar_send_button_color",
    "theme_chatroom_input_bar_send_icon_color", "theme_notification_background_color",
    "theme_notification_background_pressed_color", "theme_notification_color",
    "theme_direct_share_background_color", "theme_direct_share_button_color",
    "theme_direct_share_color", "theme_button_background_color",
    "theme_button_pressed_background_color", "theme_button_selected_background_color",
    "theme_passcode_background_color", "theme_passcode_color", "theme_passcode_keypad_background_color",
    "theme_passcode_keypad_color", "theme_passcode_keypad_pressed_background_color",
    "theme_passcode_keypad_pressed_color", "theme_passcode_pattern_line_color",
)

# res/color selectors: name -> (normal key, pressed or selected key, the state it keys on);
# the keypad one keys on state_selected, as Kakao's own Simple theme does
SELECTORS = {
    "theme_title_color_selector": ("theme_title_color", "theme_title_pressed_color", "state_pressed"),
    "theme_paragraph_color_selector": ("theme_paragraph_color", "theme_paragraph_pressed_color",
                                       "state_pressed"),
    "theme_description_color_selector": ("theme_description_color", "theme_description_pressed_color",
                                         "state_pressed"),
    "thma11y_title_color_selector": ("thma11y_action_bar_title_font_color", "theme_section_title_color",
                                     "state_pressed"),
    "theme_feature_primary_color_selector": ("theme_feature_primary_color",
                                             "theme_feature_primary_pressed_color", "state_pressed"),
    "theme_feature_gift_color_selector": ("theme_feature_primary_color",
                                          "theme_feature_primary_pressed_color", "state_pressed"),
    "theme_feature_music_color_selector": ("theme_feature_primary_color",
                                           "theme_feature_primary_pressed_color", "state_pressed"),
    "thma11y_chat_tool_icon_bg": ("theme_body_cell_pressed_color", "theme_body_cell_border_color",
                                  "state_pressed"),
    "thma11y_chat_tool_text_color": ("theme_title_color", "theme_section_title_color", "state_pressed"),
    "theme_passcode_keypad_color_selector": ("theme_passcode_keypad_color",
                                             "theme_passcode_keypad_pressed_color", "state_selected"),
}

# the eight main tabs, in the order of the emblem cells that go to them
TABS = ("friends", "chats", "now", "shopping", "local", "call", "more", "piccoma")
TAB_BOXES = ((84, ""), (152, "_tablet"))   # box px and file suffix; _tablet goes to drawable-sw600dp-xxxhdpi

# images other than the tabs and the bubbles: box (w, h) px
PASSCODE_BOX = (132, 132)
PROFILE_BOX = (240, 240)
ADD_FRIEND_BOX = (126, 102)
KEYPAD_BOX = (108, 108)
LAUNCHER_BOX = (144, 144)
CHEVRON_RIGHT = (18, 36)    # thma11y_list_ico_arrowright, points right
CHEVRON_UP = (36, 18)       # thma11y_list_ico_arrowup
GROUND_SIZE = (1440, 2880)
GROUND_NAMES = ("theme_background_image", "theme_chatroom_background_image")   # the lists, the chat room
PASSCODE_GROUND = "theme_passcode_background_image"   # the lock screen: a square, as CQ Sera ships it (not in GROUND_NAMES: the editor pairs those with home/chat)
PASSCODE_GROUND_SIZE = (1440, 1440)
BUBBLE_FILES = ("theme_chatroom_bubble_me_01_image", "theme_chatroom_bubble_me_02_image",
                "theme_chatroom_bubble_you_01_image", "theme_chatroom_bubble_you_02_image")

# res/drawable XML: what KakaoTalk 26.10 reads for the tabs and the states (its Simple module and the
# CQ Sera theme both ship these; the plain PNGs alone are ignored for the tab bar)
XML_HEAD = '<?xml version="1.0" encoding="utf-8"?>\n'
NS = 'xmlns:android="http://schemas.android.com/apk/res/android"'
TAB_XML = {"friend": "friends", "chats": "chats", "now": "now", "shopping": "shopping",
           "local": "local", "call": "call", "more": "more", "piccoma": "piccoma",   # theme_tab_<x>_icon -> ico_<y>
           # tabs Kakao has had before (the 2018 CQ Sera theme) or may bring back: a cog rather than Kakao's
           # own icon if one returns. A tab with a new name still falls back to Kakao's icon: a theme can
           # only name resources, not catch unknown ones.
           "browse": "now", "find": "local", "game": "shopping", "openchat": "local", "view": "now"}


def drawables():
    out = {}
    for x, y in TAB_XML.items():
        out["theme_tab_%s_icon" % x] = (
            '<selector %s>\n    <item android:state_selected="true" android:drawable="@drawable/theme_maintab_ico_%s_focused_image"/>\n'
            '    <item android:drawable="@drawable/theme_maintab_ico_%s_image"/>\n</selector>\n' % (NS, y, y))
    out["theme_body_cell_color_selector"] = (
        '<selector %s>\n    <item android:state_pressed="true" android:drawable="@color/theme_body_cell_pressed_color"/>\n'
        '    <item android:state_selected="true" android:drawable="@color/theme_body_cell_pressed_color"/>\n'
        '    <item android:state_focused="true" android:drawable="@color/theme_body_cell_pressed_color"/>\n'
        '    <item android:drawable="@color/theme_body_cell_color"/>\n</selector>\n' % NS)
    out["theme_find_add_friend_button_image_selector"] = (
        '<selector %s>\n    <item android:state_pressed="true" android:drawable="@drawable/theme_find_add_friend_button_pressed_image"/>\n'
        '    <item android:state_focused="true" android:drawable="@drawable/theme_find_add_friend_button_pressed_image"/>\n'
        '    <item android:drawable="@drawable/theme_find_add_friend_button_image"/>\n</selector>\n' % NS)
    out["theme_notification_background"] = (
        '<selector %s>\n    <item android:state_pressed="true" android:drawable="@color/theme_notification_background_pressed_color"/>\n'
        '    <item android:drawable="@color/theme_notification_background_color"/>\n</selector>\n' % NS)
    out["theme_passcode_keypad_background_color_land"] = (
        '<shape %s>\n    <solid android:color="@color/theme_passcode_keypad_background_color"/>\n'
        '    <corners android:radius="4dp"/>\n</shape>\n' % NS)
    out["theme_passcode_keypad_pressed_background_color_selector"] = (
        '<ripple %s android:color="@color/theme_passcode_keypad_pressed_background_color">\n'
        '    <item android:id="@android:id/mask" android:gravity="center">\n        <shape android:shape="oval">\n'
        '            <solid android:color="@color/theme_passcode_keypad_pressed_background_color"/>\n'
        '            <size android:width="58dp" android:height="58dp"/>\n        </shape>\n    </item>\n'
        '    <item android:drawable="@android:color/transparent"/>\n</ripple>\n' % NS)
    out["thma11y_list_ico_arrowup_selector"] = (
        '<selector %s>\n    <item android:state_selected="true">\n'
        '        <rotate android:drawable="@drawable/thma11y_list_ico_arrowup" android:fromDegrees="180" android:toDegrees="180"'
        ' android:pivotX="50%%" android:pivotY="50%%"/>\n    </item>\n'
        '    <item android:drawable="@drawable/thma11y_list_ico_arrowup"/>\n</selector>\n' % NS)
    return out


TARGET_SDK = 33        # the sideloaded APK's target: what the phone has run all along
PLAY_TARGET_SDK = 36   # Google Play's floor for new apps and updates since 2026-08-31; Play raises it each August

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="%s" android:versionCode="%d" android:versionName="%s">
    <uses-sdk android:minSdkVersion="21" android:targetSdkVersion="%d"/>
    <uses-permission android:name="com.kakao.talk.v2.theme"/>
    <application android:label="@string/app_name" android:icon="@drawable/icon" android:allowBackup="false">
        <activity android:name=".MainActivity" android:exported="true" android:excludeFromRecents="true"
            android:theme="@android:style/Theme.Translucent.NoTitleBar">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
    </application>
</manifest>
"""


def activity_source(package):
    """MainActivity.java beside this file with its `{package}` placeholder filled in."""
    with open(os.path.join(HERE, "MainActivity.java"), encoding="utf-8", newline="") as f:
        return f.read().replace("{package}", package)
