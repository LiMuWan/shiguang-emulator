import javax.microedition.lcdui.Canvas;
import javax.microedition.lcdui.Display;
import javax.microedition.lcdui.Graphics;
import javax.microedition.lcdui.Font;
import javax.microedition.midlet.MIDlet;

/** Offline MIDP 2.0 input diagnostic for a Nokia-layout runtime. */
public final class KeyLab extends MIDlet {
    private Pad pad;
    protected void startApp() {
        if (pad == null) pad = new Pad();
        Display.getDisplay(this).setCurrent(pad);
    }
    protected void pauseApp() { if (pad != null) pad.releaseAll(); }
    protected void destroyApp(boolean unconditional) { pauseApp(); }

    private final class Pad extends Canvas {
        private final int[] codes = {-6,-1,-7, -3,-5,-4, -2, 49,50,51, 52,53,54, 55,56,57, 42,48,35};
        private final String[] labels = {"L","UP","R", "<","OK",">", "DN", "1","2","3","4","5","6",
                "7","8","9","*","0","#"};
        private final boolean[] held = new boolean[codes.length];
        private int down, up, repeat, last;
        private boolean first = true;

        Pad() { setFullScreenMode(true); }
        private void mark(int code, boolean pressed) {
            last = code;
            for (int i = 0; i < codes.length; i++) {
                if (codes[i] == code) held[i] = pressed;
            }
            repaint();
        }
        protected void keyPressed(int code) {
            down++;
            mark(code, true);
            if (held[16] && held[18]) KeyLab.this.notifyDestroyed();
        }
        protected void keyRepeated(int code) { repeat++; last = code; repaint(); }
        protected void keyReleased(int code) { up++; mark(code, false); }
        protected void hideNotify() { releaseAll(); }
        void releaseAll() {
            for (int i = 0; i < held.length; i++) held[i] = false;
            repaint();
        }
        protected void paint(Graphics g) {
            int w = getWidth(), h = getHeight();
            Font f = Font.getFont(Font.FACE_SYSTEM, Font.STYLE_PLAIN, Font.SIZE_SMALL);
            g.setFont(f);
            int line = f.getHeight();
            int rowHeight = (h - line * 3 - 8) / 7;
            if (rowHeight < 1) return;
            int center = Graphics.HCENTER | Graphics.TOP;
            g.setColor(0x0e2333);
            g.fillRect(0, 0, w, h);
            g.setColor(0x8ceacc);
            g.drawString(new StringBuffer("K21  /  LAST  ").append(last).toString(), w/2, 1, center);
            int colWidth = (w - 8) / 3;
            for (int i = 0; i < codes.length; i++) {
                int slot = i < 6 ? i : i == 6 ? 7 : i + 2;
                int x = 4 + slot % 3 * colWidth;
                int y = line + 4 + slot / 3 * rowHeight;
                g.setColor(held[i] ? 0x8ceacc : 0x234456);
                g.fillRoundRect(x, y, colWidth-2, rowHeight-2, 6, 6);
                g.setColor(held[i] ? 0x0e2333 : 0xffffff);
                g.drawString(labels[i], x + (colWidth - 2)/2, y + (rowHeight-line-2)/2, center);
            }
            g.setColor(0xffffff);
            g.drawString(new StringBuffer("D ").append(down).append("  U ").append(up)
                    .append("  R ").append(repeat).toString(), w/2, h - 2*line - 1, center);
            g.setColor(0x8ceacc);
            g.drawString("* + #  EXIT", w/2, h - line, center);
            if (first) {
                first = false;
                System.out.println(new StringBuffer("K21_PAINT_OK ").append(w).append('x').append(h).toString());
            }
        }
    }
}
