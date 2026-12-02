using System.ComponentModel;
using System.Windows.Data;
using System.Windows.Markup;

namespace KakaoTheme.Gui;

/// <summary>Every string of the window, Korean and English side by side, switchable live: XAML binds through
/// {l:T key} (the indexer below, refreshed by "Item[]"), code reads Loc.T(key) and redraws on Loc.Changed.</summary>
public sealed class Loc : INotifyPropertyChanged
{
    public static Loc I { get; } = new();
    public event PropertyChangedEventHandler? PropertyChanged;
    public static event Action? Changed;

    string _lang = "ko";

    public string Lang
    {
        get => _lang;
        set
        {
            if (_lang == value) return;
            _lang = value;
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs("Item[]"));
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(Lang)));
            Changed?.Invoke();
        }
    }

    public string this[string key] => Get(key);

    string Get(string key) => Table.TryGetValue(key, out var v) ? (_lang == "ko" ? v.ko : v.en) : key;

    public static string T(string key) => I.Get(key);
    public static bool Has(string key) => Table.ContainsKey(key);

    public static Binding Bind(string key) => new("[" + key + "]") { Source = I, Mode = BindingMode.OneWay };

    // ko, en
    static readonly Dictionary<string, (string ko, string en)> Table = new()
    {
        // ---- window ----
        ["app_name"] = ("카카오톡 테마 만들기", "Kakao Theme Builder"),
        ["prev_apps"] = ("앱 화면", "Apps"),
        ["prev_home"] = ("홈", "Home"),
        ["prev_chat"] = ("채팅", "Chat"),
        ["prev_lock"] = ("잠금화면", "Lock screen"),

        // ---- the file picker ----
        ["dlg_images"] = ("그림 파일", "Pictures"),

        // ---- the phone ----
        ["zone_home"] = ("홈 화면으로", "Back to the home screen"),
        ["zone_lock"] = ("잠금화면 보기", "Show the lock screen"),
        ["hint_size"] = ("권장 크기 {0}px", "Best at {0} px"),
        ["pic_replace"] = ("바꾸기", "Replace"),
        ["pic_remove"] = ("빼기", "Remove"),
        ["pic_pos"] = ("그림 위치", "Picture position"),
        ["pic_pos_left"] = ("왼쪽", "Left"),
        ["pic_pos_right"] = ("오른쪽", "Right"),
        ["wait_drawing"] = ("그리는 중…", "Drawing..."),
        ["wait_warm"] = ("만들기 도구를 준비하는 중…", "Getting the builder ready..."),
        ["wait_prepare"] = ("도구를 준비하는 중… {0}%", "Getting the tools ready... {0}%"),
        ["wait_retry"] = ("다시 시도", "Retry"),
        ["wait_details"] = ("자세히", "Details"),

        // ---- the toolbar: the theme, the app icon ----
        ["th_menu"] = ("테마 메뉴", "Theme menu"),
        ["th_name"] = ("테마 이름", "Theme name"),
        ["th_default"] = ("내 테마", "My theme"),
        ["ghost_hint"] = ("사진을 폰 위에 끌어다 놓거나, 눌러서 색을 바꾸세요", "Drop pictures on the phone, or click to change colours"),
        ["th_new"] = ("새 테마", "New theme"),
        ["th_open"] = ("폴더 열기…", "Open folder..."),
        ["th_save"] = ("저장", "Save"),
        ["th_save_tip"] = ("저장되지 않은 변경이 있습니다. 눌러서 저장 (Ctrl+S)", "There are changes not saved yet. Click to save (Ctrl+S)"),
        ["th_save_as"] = ("다른 이름으로 저장…", "Save as..."),
        ["th_info"] = ("정보…", "Info..."),
        ["th_saved"] = ("저장한 테마", "Saved themes"),
        ["th_none"] = ("저장한 테마가 없어요", "No saved themes yet"),
        ["th_saveas_hint"] = ("새 이름을 적고 Enter (Esc: 취소)", "Type the new name and press Enter (Esc: cancel)"),
        ["info_title_ko"] = ("한국어 이름", "Korean name"),
        ["info_title_en"] = ("영어 이름", "English name"),
        ["info_version"] = ("버전", "Version"),
        ["info_code"] = ("버전 번호", "Version number"),
        ["ask_unsaved"] = ("‘{0}’의 바뀐 내용을 저장할까요?", "Save the changes to ‘{0}’?"),
        ["ask_save"] = ("저장", "Save"),
        ["ask_dont"] = ("저장 안 함", "Don't save"),
        ["ask_cancel"] = ("취소", "Cancel"),
        ["icon_tip"] = ("앱 아이콘", "App icon"),

        // ---- getting ready, Build and Phone ----
        ["rd_chip"] = ("준비 중 {0}%", "Getting ready {0}%"),
        ["rd_ok"] = ("준비됨", "Ready"),
        ["rd_failed"] = ("준비하지 못했어요", "Could not get ready"),
        ["lic_text"] = ("Android SDK 약관에 동의해야 앱을 만들 수 있어요", "Building the app needs your agreement to the Android SDK licence"),
        ["lic_agree"] = ("동의", "Agree"),
        ["bt_queued"] = ("준비되면 {0} {1}%", "{0} when ready {1}%"),
        ["bt_phone"] = ("폰", "Phone"),
        ["bt_building"] = ("만드는 중 {0}%", "Building {0}%"),
        ["bt_sending"] = ("보내는 중…", "Sending..."),
        ["bt_installed"] = ("폰에 설치됨", "Installed"),
        ["bt_nophone"] = ("폰 없음", "No phone"),
        ["bt_allow"] = ("폰에서 허용", "Allow on phone"),
        ["bt_failed"] = ("실패", "Failed"),
        ["nt_saved"] = ("저장했어요.", "Saved."),
        ["nt_built"] = ("APK를 만들었어요.", "The APK is built."),
        ["nt_show_file"] = ("파일 보기", "Show file"),
        ["nt_installed"] = ("카카오톡 > 더보기 > 설정 > 테마", "KakaoTalk > More (더보기) > Settings (설정) > Theme (테마)"),
        ["nt_nophone"] = ("연결된 폰이 없어요. APK는 만들어 두었어요.", "No phone is connected. The APK is built."),
        ["nt_nophone_tip"] = ("설정 > 휴대전화 정보 > 빌드 번호 7번 > USB 디버깅 켜기 > 케이블 연결", "Settings > About phone > tap Build number 7 times > turn on USB debugging > plug in the cable"),
        ["nt_allow"] = ("폰 화면에서 ‘허용’을 누르세요.", "Tap ‘Allow’ on the phone's screen."),
        ["nt_build_failed"] = ("만들지 못했어요. 진행 기록을 확인하세요.", "The build failed. See the log."),
        ["nt_install_failed"] = ("폰에 설치하지 못했어요. 진행 기록을 확인하세요.", "The install failed. See the log."),
        ["log_title"] = ("진행 기록", "Log"),

        // ---- problems ----
        ["err_no_python"] = ("Python을 찾을 수 없습니다. 도구 준비가 끝난 뒤 다시 시도하세요.", "Python was not found. Try again once the tools are ready."),
        ["err_no_root"] = ("kakaotheme 폴더를 찾을 수 없습니다. 프로그램 폴더를 통째로 옮겼는지 확인하세요.", "The kakaotheme folder was not found. Keep the program folder together."),
        ["err_worker_lost"] = ("만들기 도구가 멈췄습니다. ‘다시 시도’를 누르세요.", "The builder stopped. Press Retry."),
        ["err_worker_crash"] = ("만들기 도구가 계속 멈춥니다. ‘자세히’에서 이유를 볼 수 있습니다.", "The builder keeps stopping. Details shows why."),
        ["err_bad_reply"] = ("만들기 도구가 읽을 수 없는 답을 보냈습니다.", "The builder gave an answer this window cannot read."),
        ["err_no_theme"] = ("이 폴더에는 form.json도 theme.json도 없습니다.", "This folder holds neither form.json nor theme.json."),
        ["err_bad_image"] = ("이 파일은 그림으로 열 수 없습니다. PNG나 JPG 파일로 다시 시도하세요.", "This file cannot be opened as a picture. Try a PNG or JPG file."),
        ["err_title_empty"] = ("테마 이름을 한글이나 영어로 적어 주세요.", "Give the theme a name, Korean or English."),
        ["err_color_format"] = ("{1}: #3D7BF7 같은 색 번호를 쓰세요.", "{1}: use a colour code such as #3D7BF7."),
        ["err_file_missing"] = ("{1}: 그림 파일이 없어졌습니다. 다시 고르거나 빼세요.", "{1}: the picture file is gone. Choose it again or remove it."),
        ["err_no_home"] = ("홈 화면에 배경 그림을 먼저 끌어다 놓으세요.", "Drop a home background picture on the home screen first."),
        ["err_bad_value"] = ("{1}: 이 값은 쓸 수 없습니다.", "{1}: this value is not allowed."),
        ["warn_low_contrast"] = ("‘{1}’과(와) ‘{2}’이(가) 비슷해서 읽기 어렵습니다 (대비 {0:0.0}:1). 한쪽을 더 밝거나 어둡게 하세요.", "‘{1}’ and ‘{2}’ look alike, so text is hard to read (contrast {0:0.0}:1). Make one lighter or darker."),
        ["warn_narrow_image"] = ("{1}: 그림이 폰 화면보다 좁아서 위아래가 잘립니다. 늘어나지는 않습니다.", "{1}: the picture is narrower than a phone screen, so the top and bottom are cropped. Nothing is stretched."),
        ["warn_small_image"] = ("{1}: 그림이 작아서(짧은 변 128px 미만) 흐리게 보일 수 있습니다.", "{1}: the picture is small (under 128 px), so it may look blurry."),

        // ---- requirements and their install ----
        ["req_python"] = ("Python 3.12 + Pillow + numpy", "Python 3.12 + Pillow + numpy"),
        ["req_python_size"] = ("내려받기 약 50 MB", "Download about 50 MB"),
        ["req_java"] = ("Java (JDK 21)", "Java (JDK 21)"),
        ["req_java_size"] = ("내려받기 약 200 MB", "Download about 200 MB"),
        ["req_android"] = ("안드로이드 빌드 도구", "Android build tools"),
        ["req_android_size"] = ("내려받기 약 130 MB", "Download about 130 MB"),
        ["req_missing"] = ("아직 없음", "Not there yet"),
        ["req_license_read"] = ("계약 읽기", "Read it"),
        ["setup_failed"] = ("설치가 끝나지 못했습니다.", "The install did not finish."),
        ["setup_py_download"] = ("Python 내려받는 중…", "Downloading Python..."),
        ["setup_unpack"] = ("압축을 푸는 중…", "Unpacking..."),
        ["setup_pip_get"] = ("pip(설치 도우미) 준비 중…", "Getting pip (the package installer)..."),
        ["setup_pip_pkgs"] = ("Pillow와 numpy 설치 중…", "Installing Pillow and numpy..."),
        ["setup_pip_failed"] = ("Python 꾸러미를 설치하지 못했습니다. 아래 기록을 확인하세요.", "A Python package could not be installed. See the log below."),
        ["setup_jdk_download"] = ("Java 내려받는 중…", "Downloading Java..."),
        ["setup_and_list"] = ("구글 목록을 읽는 중…", "Reading Google's package list..."),
        ["setup_and_nolist"] = ("구글 목록에 이 꾸러미가 없습니다:", "Not in Google's package list:"),
        ["setup_and_download"] = ("안드로이드 도구 내려받는 중:", "Downloading the Android tools:"),
        ["setup_and_hash"] = ("내려받은 파일이 구글의 체크섬과 다릅니다. 다시 시도하세요.", "The download does not match Google's checksum. Try again."),

        // ---- colour presets and roles ----
        ["s3_light"] = ("밝게", "Light"),
        ["s3_dark"] = ("어둡게", "Dark"),
        ["s3_from_home"] = ("내 배경에서 뽑기", "From my background"),
        ["s3_from_home_need"] = ("홈 배경 그림을 고르면 그 그림에서 어울리는 색을 뽑습니다.", "Choose a home background, and the colours are taken from that picture."),
        ["pal_grounds"] = ("배경", "Backgrounds"),
        ["pal_text"] = ("글자", "Text"),
        ["pal_accent"] = ("강조", "Accent"),
        ["col_bg"] = ("기본 배경", "Main background"),
        ["colw_bg"] = ("친구·채팅·더보기 목록의 바탕 (홈 배경 그림이 있으면 그림이 덮습니다)", "Behind the Friends, Chats and More lists (a home picture covers it)"),
        ["col_chat_bg"] = ("채팅방 배경", "Chat room background"),
        ["colw_chat_bg"] = ("대화 내용 뒤의 바탕 (채팅 배경 그림이 있으면 그림이 덮습니다)", "Behind the messages in a chat room (a chat picture covers it)"),
        ["col_card"] = ("카드·버튼 바탕", "Cards and buttons"),
        ["colw_card"] = ("배경 위에 놓인 상자와 버튼 (공유 창, 일반 버튼)", "Boxes and buttons sitting on the background (share sheet, plain buttons)"),
        ["col_pressed"] = ("누른 느낌", "Pressed"),
        ["colw_pressed"] = ("줄이나 버튼을 누르는 동안 보이는 색", "The colour a row or button shows while you press it"),
        ["col_line"] = ("알림 끔 표시", "Muted mark"),
        ["colw_line"] = ("채팅 목록에서 알림을 끈 방의 종 모양 표시", "The bell on muted chats in the chats list"),
        ["col_input_bar"] = ("메시지 입력창", "Message box"),
        ["colw_input_bar"] = ("채팅방 맨 아래, 글을 쓰는 줄", "The bar at the bottom of a chat where you type"),
        ["col_text"] = ("글자", "Text"),
        ["colw_text"] = ("이름, 제목 등 대부분의 글자", "Names, titles and most text"),
        ["col_subtext"] = ("보조 글자", "Soft text"),
        ["colw_subtext"] = ("작고 흐린 글자: 상태 메시지, 마지막 대화, 날짜", "Small grey text: status messages, the last message, dates"),
        ["col_me_text"] = ("내 말풍선 글자", "My message text"),
        ["colw_me_text"] = ("내가 보낸 말풍선 안의 글자", "Text inside the bubbles you send"),
        ["col_you_text"] = ("상대 말풍선 글자", "Their message text"),
        ["colw_you_text"] = ("받은 말풍선 안의 글자", "Text inside the bubbles you receive"),
        ["col_accent"] = ("강조색", "Accent"),
        ["colw_accent"] = ("보내기 버튼, 안 읽은 수, 구역 제목, 선택된 버튼", "The send button, unread counts, section titles, selected buttons"),
        ["col_accent2"] = ("보조 강조색", "Second accent"),
        ["colw_accent2"] = ("누른 강조 버튼, 누른 알림 막대 (미리보기에는 보이지 않음)", "Pressed accent buttons and the pressed notification bar (not shown in the preview)"),
        ["col_on_accent"] = ("강조색 위의 글자", "Text on the accent"),
        ["colw_on_accent"] = ("강조색 위에 놓이는 글자와 아이콘 (보내기 화살표, 알림 글자)", "Text and icons on the accent colour (the send arrow, notification text)"),

        // ---- picture names (Wiz.KeyName) ----
        ["img_home"] = ("홈 배경 그림", "Home background"),
        ["img_chat"] = ("채팅방 배경 그림", "Chat room background"),

        // ---- bubbles ----
        ["s5_drawn"] = ("직접 그리기", "Drawn"),
        ["s5_image"] = ("내 그림", "My image"),
        ["bub_me_fill"] = ("내 말풍선 안쪽", "My bubble fill"),
        ["bubw_me_fill"] = ("내가 보낸 말풍선의 안쪽 색", "The inside of the bubbles you send"),
        ["bub_me_border"] = ("내 말풍선 테두리", "My bubble border"),
        ["bubw_me_border"] = ("내가 보낸 말풍선의 테두리 색", "The outline of the bubbles you send"),
        ["bub_you_fill"] = ("상대 말풍선 안쪽", "Their bubble fill"),
        ["bubw_you_fill"] = ("받은 말풍선의 안쪽 색", "The inside of the bubbles you receive"),
        ["bub_you_border"] = ("상대 말풍선 테두리", "Their bubble border"),
        ["bubw_you_border"] = ("받은 말풍선의 테두리 색", "The outline of the bubbles you receive"),
        ["s5_round_label"] = ("둥글기", "Roundness"),
        ["s5_square"] = ("네모", "Square"),
        ["s5_pill"] = ("알약", "Pill"),
        ["s5_tail_label"] = ("첫 말풍선에 꼬리 붙이기", "Put a tail on the first bubble"),
        ["s5_size_label"] = ("크기", "Size"),
        ["s5_small"] = ("작게", "Smaller"),
        ["s5_big"] = ("크게", "Bigger"),
        ["img_bubble_file"] = ("말풍선 그림", "Bubble picture"),
        ["bub_fine"] = ("다듬기", "Fine-tune"),
        ["bub_fine_need"] = ("먼저 말풍선 그림을 넣으세요", "Add a bubble picture first"),
        ["fine_hint"] = ("선을 끌어 맞추세요. 파란 선 안쪽이 늘어나는 부분, 점선 상자는 글이 들어가는 자리입니다.", "Drag the lines. The blue lines mark the part that stretches; the dashed box is where the text goes."),
        ["fine_sheet"] = ("말풍선 시트", "Bubbles sheet"),

        // ---- picture names: tabs ----
        ["img_tabs_friends"] = ("친구", "Friends"),
        ["img_tabs_chats"] = ("채팅", "Chats"),
        ["img_tabs_now"] = ("지금", "Now"),
        ["img_tabs_shopping"] = ("쇼핑", "Shopping"),
        ["img_tabs_local"] = ("동네", "Local"),
        ["img_tabs_call"] = ("통화", "Call"),
        ["img_tabs_more"] = ("더보기", "More"),
        ["img_tabs_piccoma"] = ("픽코마", "Piccoma"),

        // ---- picture names: lock screen ----
        ["img_passcode_0"] = ("암호 동그라미 1", "Passcode circle 1"),
        ["img_passcode_1"] = ("암호 동그라미 2", "Passcode circle 2"),
        ["img_passcode_2"] = ("암호 동그라미 3", "Passcode circle 3"),
        ["img_passcode_3"] = ("암호 동그라미 4", "Passcode circle 4"),
        ["img_keypad_back"] = ("키패드 지우기 키", "Keypad delete key"),

        // ---- picture names: other ----
        ["img_profile"] = ("기본 프로필 사진", "Default profile picture"),
        ["img_add_friend"] = ("친구 추가 버튼", "Add-friend button"),
        ["img_launcher"] = ("앱 아이콘", "App icon"),

        // ---- build ----
        ["s9_title"] = ("만들기", "Build"),
    };
}

/// <summary>{l:T key}: a live-translated string for XAML.</summary>
public class TExtension : MarkupExtension
{
    public TExtension(string key) => Key = key;

    public string Key { get; set; }

    public override object ProvideValue(IServiceProvider serviceProvider) => Loc.Bind(Key).ProvideValue(serviceProvider);
}
