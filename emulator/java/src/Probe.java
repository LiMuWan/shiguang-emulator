import javax.microedition.lcdui.Display;
import javax.microedition.lcdui.Graphics;
import javax.microedition.lcdui.game.GameCanvas;
import javax.microedition.midlet.MIDlet;
import java.security.Permission;
import java.io.FilePermission;
import java.net.SocketPermission;

/**
 * Desktop-host regression harness only. Permission queries do not touch files or sockets.
 * This test fixture deliberately calls Java SE methods and is not a distributable game.
 */
public final class Probe extends MIDlet {
    private static void check(Permission permission) {
        try {
            System.getSecurityManager().checkPermission(permission);
            throw new AssertionError("Unexpected permission");
        } catch (SecurityException refused) { /* expected */ }
    }
    protected void startApp() {
        check(new FilePermission("C:/K21_PERMISSION_PROBE","read"));
        check(new FilePermission("C:/K21_PERMISSION_PROBE","write"));
        check(new SocketPermission("127.0.0.1:1234","connect"));
        check(new RuntimePermission("setSecurityManager"));
        check(new RuntimePermission("createClassLoader"));
        try {
            if (getClass().getResourceAsStream("/fixture.bin").read()!=90) throw new AssertionError();
        } catch (Exception e) { throw new AssertionError(e); }
        if (!"LOCAL".equals(getAppProperty("K21-Mode"))) throw new AssertionError("JAD properties");
        System.out.println("K21_PERMISSIONS_OK");
        Screen s = new Screen();
        Display.getDisplay(this).setCurrent(s);
        new Thread(s).start();
    }
    protected void pauseApp() {}
    protected void destroyApp(boolean force) {}

    static final class Screen extends GameCanvas implements Runnable {
        Screen() {
            super(true);
            setFullScreenMode(true);
        }
        public void run() {
            int prev = -1;
            for (;;) {
                int keys = getKeyStates();
                if (keys!=prev && isShown()) {
                    Graphics g = getGraphics();
                    g.setColor((keys&UP_PRESSED)!=0 ? 0x00ffff : 0x000040);
                    g.fillRect(0,0,getWidth(),getHeight());
                    flushGraphics();
                    System.out.println(new StringBuffer("K21_HELD_").append(keys).toString());
                    prev = keys;
                }
                try { Thread.sleep(16); } catch (InterruptedException e) { return; }
            }
        }
    }
}
