package {package};

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;

/** The launcher entry of the theme APK: opens KakaoTalk's theme settings (or its store page) and leaves. */
public class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("kakaotalk://settings/theme/")));
        } catch (ActivityNotFoundException e) {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=com.kakao.talk")));
        }
        finish();
    }
}
