package com.mrpoid.app;

import android.view.KeyEvent;
import com.mrpoid.core.Emulator;
import com.mrpoid.core.MrDefines;
import k21.retro.MrpAndroidKeys;
import k21.retro.MrpKeys;

/** One instance per EmulatorActivity. Use only for the focused VM surface, not text dialogs. */
public final class K21Input {
    private final MrpKeys keys=new MrpKeys();

    public boolean dispatch(KeyEvent event) {
        int mr=MrpAndroidKeys.map(event.getKeyCode());
        if (mr<0 || event.getAction()==KeyEvent.ACTION_MULTIPLE) return false;
        boolean down=event.getAction()==KeyEvent.ACTION_DOWN;
        if (keys.accept(mr,down,event.getRepeatCount())) {
            Emulator.getInstance().postMrpEvent(down ? MrDefines.MR_KEY_PRESS : MrDefines.MR_KEY_RELEASE,mr,0);
        }
        return true;
    }

    /** Call before pausing the VM, including screen lock, task switch and call overlay. */
    public void releaseAll() {
        int mr;
        while ((mr=keys.releaseNext())!=-1)
            Emulator.getInstance().postMrpEvent(MrDefines.MR_KEY_RELEASE,mr,0);
    }
}
