import javax.microedition.lcdui.Canvas;
import javax.microedition.lcdui.Display;
import javax.microedition.lcdui.Font;
import javax.microedition.lcdui.Graphics;
import javax.microedition.midlet.MIDlet;
import javax.microedition.rms.RecordStore;

/** K21. Original, silent, offline MIDP 2.0 keypad puzzle and RMS exercise. */
public final class NineLights extends MIDlet {
    private Board board;
    protected void startApp() {
        if (board == null) board = new Board();
        Display.getDisplay(this).setCurrent(board);
    }
    protected void pauseApp() {}
    protected void destroyApp(boolean force) {}

    private final class Board extends Canvas {
        private static final int ALL = 511, INK = 0x0a1c2b, AQUA = 0x69f3d0, GOLD = 0xffcd61;
        private static final int CENTER = Graphics.HCENTER | Graphics.TOP;
        private final String[] stages = {"158","2468","13795","12896","14678","123468","1267895","123456789"};
        private final Font small = Font.getFont(Font.FACE_SYSTEM,Font.STYLE_PLAIN,Font.SIZE_SMALL);
        private final Font large = Font.getFont(Font.FACE_SYSTEM,Font.STYLE_BOLD,Font.SIZE_LARGE);
        private int mask, moves, cursor, stage;
        private boolean saved;

        Board() {
            setFullScreenMode(true);
            reset();
            store(false);
        }
        private void store(boolean write) {
            RecordStore db = null;
            try {
                db = RecordStore.openRecordStore("lights",true);
                if (write) {
                    byte[] b = {1,(byte)stage,(byte)(mask>>8),(byte)mask,(byte)cursor,
                                (byte)(moves>>8),(byte)moves};
                    if (db.getNumRecords()==0) db.addRecord(b,0,b.length);
                    else db.setRecord(1,b,0,b.length);
                } else if (db.getNumRecords()>0) {
                    byte[] b = db.getRecord(1);
                    if (b!=null && b.length==7 && b[0]==1 && b[1]>=0 && b[1]<stages.length &&
                        b[2]>=0 && b[2]<=1 && b[4]>=0 && b[4]<9) {
                        stage = b[1];
                        mask = (b[2]<<8) | (b[3]&255);
                        cursor = b[4];
                        moves = ((b[5]&255)<<8) | (b[6]&255);
                    }
                }
                saved = true;
            } catch (Exception ex) {
                saved = false;
                ex.printStackTrace();
            } finally {
                if (db != null) try { db.closeRecordStore(); } catch (Exception e) { saved = false; }
            }
        }
        private void flip(int index) {
            for (int i=0; i<9; ++i)
                if (Math.abs(index%3-i%3)+Math.abs(index/3-i/3)<=1) mask ^= (1<<i);
        }
        private void reset() {
            mask = ALL;
            String taps = stages[stage];
            for (int i=0; i<taps.length(); ++i) flip(taps.charAt(i)-'1');
            cursor = 4;
            moves = 0;
        }
        private boolean navigate(int key) {
            if (key==-1) cursor = (cursor+6)%9;
            else if (key==-2) cursor = (cursor+3)%9;
            else if (key==-3) cursor = (cursor/3)*3+(cursor+2)%3;
            else if (key==-4) cursor = (cursor/3)*3+(cursor+1)%3;
            else return false;
            repaint();
            return true;
        }
        protected void keyRepeated(int key) { navigate(key); }
        protected void keyPressed(int key) {
            if (key==KEY_STAR || key==-7) {
                NineLights.this.notifyDestroyed();
                return;
            }
            if (key==KEY_POUND || key==-6) reset();
            else if (navigate(key)) return;
            else if (key==-5 && mask==ALL) {
                stage = (stage+1)%stages.length;
                reset();
            } else if (mask!=ALL && (key==-5 || (key>=KEY_NUM1 && key<=KEY_NUM9))) {
                if (key!=-5) cursor = key-KEY_NUM1;
                flip(cursor);
                if (moves<65535) ++moves;
            } else return;
            store(true);
            repaint();
        }
        private int cell() {
            return Math.max(9, Math.min(getWidth()-14,getHeight()-small.getHeight()*5-8)/3);
        }
        protected void pointerPressed(int x,int y) {
            int d = cell(), w = getWidth(), h = getHeight();
            if (y>=h-small.getHeight()-6) {
                keyPressed(x<w/2 ? KEY_POUND : KEY_STAR);
                return;
            }
            x -= (w-3*d)/2;
            y -= (h-3*d)/2;
            if (x>=0 && y>=0 && x<3*d && y<3*d)
                keyPressed(mask==ALL ? -5 : KEY_NUM1+3*(y/d)+x/d);
        }
        private void label(Graphics g,String s,int x,int y,int color,Font f) {
            g.setFont(f);
            g.setColor(color);
            g.drawString(s,x,y-f.getHeight()/2,CENTER);
        }
        protected void paint(Graphics g) {
            int w=getWidth(), h=getHeight(), d=cell(), x0=(w-d*3)/2, y0=(h-d*3)/2;
            int line=small.getHeight(), gap=Math.max(2,d/15);
            boolean won = mask==ALL;
            g.setColor(INK); g.fillRect(0,0,w,h);
            Font title = w<150 || y0<42 ? small : large;
            label(g,won?"ALL LIT!":"NINE LIGHTS",w/2,y0/3,won?GOLD:0xf2faff,title);
            int n=0;
            for (int i=0; i<9; ++i) {
                int x=x0+i%3*d, y=y0+i/3*d, a=d-2*gap;
                boolean lit=(mask & (1<<i))!=0;
                if (lit) ++n;
                if (i==cursor && !won) {
                    g.setColor(AQUA);
                    g.fillRoundRect(x+1,y+1,d-2,d-2,gap*3,gap*3);
                }
                g.setColor(lit?0xa96633:0x152c3b);
                g.fillRoundRect(x+gap,y+gap,a,a,gap*2,gap*2);
                g.setColor(lit?GOLD:0x244358);
                g.fillRoundRect(x+gap,y+gap,a,a-Math.max(1,gap/2),gap*2,gap*2);
                g.setColor(lit?0xffebae:0x36576a);
                g.drawLine(x+gap*2,y+gap+1,x+d-2*gap,y+gap+1);
                label(g, String.valueOf(i+1),x+d/2,y+d/2,lit?INK:0x9ab4c4,
                      a>large.getHeight()+1 ? large : small);
            }
            String status = new StringBuffer("LV ").append(stage+1).append("   ")
                    .append(n).append("/9   +").append(moves).toString();
            label(g,status,w/2,y0*3/4,AQUA,small);
            label(g,!saved?"RMS ERROR":won?"OK   NEXT":w<150?"1-9  PLAY":"1-9   LIGHT THEM ALL",
                  w/2,h-y0*3/4,won?GOLD:AQUA,small);
            g.setColor(0x142f42); g.fillRect(0,h-line-4,w,line+4);
            label(g,"# RESET",w/4,h-line/2-2,0xeaf6fd,small);
            label(g,"* EXIT",w*3/4,h-line/2-2,0xeaf6fd,small);
        }
    }
}
