package k21.retro;

import android.app.Activity;
import android.app.Dialog;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.Typeface;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.widget.Toast;

import java.io.IOException;

/** One 240x320 framebuffer per visible player. No render loop or background wakeups. */
final class MrpPlayer extends View implements MrpProgram.Display {
    private final Dialog window;
    private final Bitmap frame = Bitmap.createBitmap(240,320,Bitmap.Config.RGB_565);
    private final Canvas canvas = new Canvas(frame);
    private final Rect screen = new Rect();
    private final Paint paint = new Paint();
    private final MrpProgram program;
    private final MrpKeys keys = new MrpKeys();
    private int touched = -1;

    private MrpPlayer(Activity host, MrpProgram program) {
        super(host);
        this.program = program;
        window = new Dialog(host, android.R.style.Theme_Material_NoActionBar_Fullscreen);
        paint.setTypeface(Typeface.MONOSPACE);
        paint.setTextSize(14);
        setBackgroundColor(Color.BLACK);
    }

    static void open(Activity host, MrpProgram program) {
        if (host.isFinishing() || host.isDestroyed()) return;
        MrpPlayer player = new MrpPlayer(host, program);
        try {
            program.start(player);
            player.window.setContentView(player);
            player.window.setOnKeyListener((ignored, code, event) -> {
                int key=MrpAndroidKeys.map(code);
                if (key<0 || event.getAction()==KeyEvent.ACTION_MULTIPLE) return false;
                player.edge(key,event.getAction()==KeyEvent.ACTION_DOWN,event.getRepeatCount());
                return true;
            });
            player.window.show();
        } catch (IOException | RuntimeException e) {
            player.fail();
        }
    }

    public void rect(int x, int y, int w, int h, int color) {
        paint.setColor(0xff000000 | color);
        canvas.drawRect(x,y,x+w,y+h,paint);
    }
    public void text(String text, int x, int y, int color) {
        paint.setColor(0xff000000 | color);
        canvas.drawText(text,x,y+13,paint);
    }
    public void present() { invalidate(); }

    @Override protected void onSizeChanged(int w, int h, int oldW, int oldH) {
        float scale=Math.min(w/240f,h/320f);
        if (scale>=1) scale=(int)scale;
        int width=(int)(240*scale), height=(int)(320*scale);
        int left=(w-width)/2, top=(h-height)/2;
        screen.set(left,top,left+width,top+height);
    }

    @Override protected void onDraw(Canvas host) {
        paint.setFilterBitmap(false);
        host.drawBitmap(frame,null,screen,paint);
    }

    private void fail() {
        window.dismiss();
        Toast.makeText(getContext(),"无法执行此 MRP 示例",Toast.LENGTH_SHORT).show();
    }

    private void send(int key, boolean down) {
        try {
            if (!program.key(key,down)) window.dismiss();
        } catch (IOException | RuntimeException e) {
            fail();
        }
    }
    private void edge(int key, boolean down, int repeats) {
        if (keys.accept(key,down,repeats)) send(key,down);
    }

    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (!focus) {
            touched=-1;
            int key;
            while ((key=keys.releaseNext())!=-1) send(key,false);
        }
    }

    @Override public boolean onTouchEvent(MotionEvent event) {
        int action=event.getActionMasked();
        if (action==MotionEvent.ACTION_DOWN && screen.contains((int)event.getX(),(int)event.getY())) {
            int x=(int)((event.getX()-screen.left)*240/screen.width());
            int y=(int)((event.getY()-screen.top)*320/screen.height());
            int key=hit(x,y);
            if (keys.accept(key,true,0)) {
                touched=key;
                send(key,true);
            }
        } else if ((action==MotionEvent.ACTION_UP || action==MotionEvent.ACTION_CANCEL) && touched!=-1) {
            edge(touched,false,0);
            touched=-1;
        }
        return true;
    }

    private static final int[] SLOTS = {17,12,18,14,20,15,-1,13,-1,1,2,3,4,5,6,7,8,9,10,0,11};
    private int hit(int x, int y) {
        if (program.lights) {
            if (y>=278) return x<120 ? 11 : 10;
            if (x>=13 && x<232 && y>=43 && y<253) return 1+(x-13)/73+3*((y-43)/70);
        } else {
            if (y>=284) return 18;
            if (x>=7 && x<235 && y>=37 && y<289) return SLOTS[(x-7)/76+3*((y-37)/36)];
        }
        return -1;
    }
}
