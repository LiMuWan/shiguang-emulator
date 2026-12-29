package k21.retro;

import static android.view.KeyEvent.*;

/** Maps phone keys only. The Android system retains telephone and power keys. */
public final class MrpAndroidKeys {
    private MrpAndroidKeys() {}
    public static int map(int code) {
        if (code>=KEYCODE_0 && code<=KEYCODE_9) return code-KEYCODE_0;
        switch (code) {
            case KEYCODE_STAR: return 10;
            case KEYCODE_POUND: return 11;
            case KEYCODE_DPAD_UP: return 12;
            case KEYCODE_DPAD_DOWN: return 13;
            case KEYCODE_DPAD_LEFT: return 14;
            case KEYCODE_DPAD_RIGHT: return 15;
            case KEYCODE_SOFT_LEFT: return 17;
            case KEYCODE_BACK:
            case KEYCODE_SOFT_RIGHT: return 18;
            case KEYCODE_DPAD_CENTER:
            case KEYCODE_ENTER: return 20;
            default: return -1;
        }
    }
}
