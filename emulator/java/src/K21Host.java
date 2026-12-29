package k21.host;

import java.awt.image.BufferedImage;
import java.awt.image.DataBufferInt;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import javax.imageio.ImageIO;
import javax.microedition.lcdui.Command;
import org.microemu.*;
import org.microemu.app.Common;
import org.microemu.app.Config;
import org.microemu.app.classloader.MIDletClassLoader;
import org.microemu.app.ui.noui.NoUiDisplayComponent;
import org.microemu.app.util.DeviceEntry;
import org.microemu.app.util.FileRecordStoreManager;
import org.microemu.device.*;
import org.microemu.device.impl.DeviceImpl;
import org.microemu.device.impl.Rectangle;
import org.microemu.device.impl.SoftButton;
import org.microemu.device.impl.ui.CommandManager;
import org.microemu.device.j2se.*;

/** One MIDlet per process. The emulator owns the LCDUI dispatch thread. */
public final class K21Host implements EmulatorContext {
    private final NoUiDisplayComponent lcd = new NoUiDisplayComponent();
    private final J2SEInputMethod input = new J2SEInputMethod();
    private final J2SEDeviceDisplay display = new J2SEDeviceDisplay(this);
    private final J2SEFontManager fonts = new J2SEFontManager();
    private final Map<Integer, Long> held = new HashMap<>();
    private final int width, height;
    private final int[] latest;
    private volatile boolean closed;
    private volatile boolean exited;
    private boolean dirty;
    private boolean touched;
    private DisplayAccess events;

    K21Host(int w, int h) {
        if (w < 96 || h < 96 || w > 800 || h > 800 || w*h > 384000) throw new IllegalArgumentException();
        width = w;
        height = h;
        latest = new int[w*h];
    }

    public DisplayComponent getDisplayComponent() { return lcd; }
    public InputMethod getDeviceInputMethod() { return input; }
    public DeviceDisplay getDeviceDisplay() { return display; }
    public FontManager getDeviceFontManager() { return fonts; }
    public boolean platformRequest(String url) { return false; }
    public InputStream getResourceAsStream(String resource) {
        return MIDletBridge.getCurrentMIDlet().getClass().getResourceAsStream(resource);
    }

    private void boot() throws Exception {
        Common engine = new Common(this) {
            @Override public void notifyDestroyed(MIDletContext midlet) { exited = true; }
        };
        // Capture the private profile while still on the trusted host stack. MIDlet names
        // are untrusted display strings, never use them to construct Windows file paths.
        File profile = Config.getConfigPath();
        if (profile==null || !profile.isAbsolute()) throw new IOException("Missing RMS profile");
        File suite = new File(profile,"suite");
        engine.setRecordStoreManager(new FileRecordStoreManager() {
            @Override protected File getSuiteFolder() { return suite; }
        });
        List<String> options = new ArrayList<>(Arrays.asList("--appclassloader", "strict"));
        if (new File("nokia.jar").isFile()) {
            options.add("--appclasspath");
            options.add("game.jar"+File.pathSeparator+"nokia.jar");
        }
        options.addAll(Arrays.asList("--rms", "file", "--resizableDevice", ""+width, ""+height, "game.jad"));
        engine.initParams(options, new DeviceEntry("K21", null, DeviceImpl.RESIZABLE_LOCATION, true, false),
                          J2SEDevice.class);
        display.setDisplayPaintable(new Rectangle(0,22,width,height-44));
        for (Object item : DeviceFactory.getDevice().getSoftButtons()) {
            SoftButton button = (SoftButton)item;
            Rectangle p = button.getPaintable();
            if (p == null) continue;
            if (button.getType() == SoftButton.TYPE_COMMAND) {
                p.x = "SOFT2".equals(button.getName()) ? width/2+8 : 1;
                p.y = height-17;
                p.width = width/2-9;
            } else {
                p.x = width/2-6;
                p.y = height-14;
            }
        }
        engine.initMIDlet(true);
        MIDletAccess app = MIDletBridge.getMIDletAccess();
        if (app == null || !(app.midlet.getClass().getClassLoader() instanceof MIDletClassLoader)) {
            throw new IOException("MIDlet did not start with isolated loader");
        }
        events = app.getDisplayAccess();
        if (events == null) throw new IOException("Missing display");
        CountDownLatch ready = new CountDownLatch(1);
        lcd.addDisplayRepaintListener(this::painted);
        events.getDisplay().callSerially(ready::countDown);
        if (!ready.await(6, TimeUnit.SECONDS)) throw new IOException("MIDlet display timeout");
        // MIDP 1.0 games may call setCurrent in the constructor. Once the launcher
        // yields, refresh the soft keys so its "Start" command cannot outlive it.
        var initial = events.getCurrentUI();
        if (initial!=null && !events.isFullScreenMode()) {
            CommandManager.getInstance().updateCommands(initial.getCommandsUI());
        }
        events.repaint();
        events.serviceRepaints();
        MutableImage first = lcd.getDisplayImage();
        if (first!=null) painted(first);
    }

    private void painted(MutableImage frame) {
        BufferedImage image = (BufferedImage)((J2SEMutableImage)frame).getImage();
        if (image.getWidth()!=width || image.getHeight()!=height) return;
        synchronized (latest) {
            int[] rgb = ((DataBufferInt)image.getRaster().getDataBuffer()).getData();
            System.arraycopy(rgb,0,latest,0,latest.length);
            dirty = true;
            latest.notify();
        }
    }

    /** Coalesce to one pending frame. PNG compression and pipe I/O never block key dispatch. */
    private void encode(DataOutputStream out) {
        BufferedImage frame = new BufferedImage(width,height,BufferedImage.TYPE_INT_RGB);
        int[] pixels = ((DataBufferInt)frame.getRaster().getDataBuffer()).getData();
        ByteArrayOutputStream png = new ByteArrayOutputStream(65536);
        boolean first = true;
        try {
            while (!closed) {
                synchronized (latest) {
                    while (!dirty && !closed) latest.wait(500);
                    if (closed) return;
                    dirty = false;
                    if (!first && Arrays.equals(latest,pixels)) continue;
                    System.arraycopy(latest,0,pixels,0,pixels.length);
                }
                long start = System.nanoTime();
                first = false;
                png.reset();
                if (!ImageIO.write(frame,"png",png)) throw new IOException("No PNG writer");
                out.writeInt(png.size());
                png.writeTo(out);
                out.flush();
                long millis = 20-(System.nanoTime()-start)/1000000;
                if (millis>0) Thread.sleep(millis);
            }
        } catch (Exception ex) {
            ex.printStackTrace();
            System.exit(3);
        }
    }

    private boolean softCommand(int key) {
        if (display.isFullScreenMode() || (key!=-6 && key!=-7)) return false;
        String name = key==-6 ? "SOFT1" : "SOFT2";
        for (Object item : DeviceFactory.getDevice().getSoftButtons()) {
            SoftButton button = (SoftButton)item;
            if (!name.equals(button.getName())) continue;
            Command command = button.getCommand();
            if (command == null) return false;
            if (CommandManager.CMD_MENU.equals(command)) CommandManager.getInstance().commandAction(command);
            else events.commandAction(command, events.getCurrent());
            return true;
        }
        return false;
    }

    private synchronized void key(int key, boolean down) {
        if (down) {
            if (held.containsKey(key)) return;
            if (softCommand(key)) {
                held.put(key, Long.MAX_VALUE);
                return;
            }
            held.put(key, System.nanoTime()+360000000L);
            events.keyPressed(key);
        } else {
            Long deadline = held.remove(key);
            if (deadline!=null && deadline!=Long.MAX_VALUE) events.keyReleased(key);
        }
    }

    private synchronized void repeat() {
        long now = System.nanoTime();
        for (Map.Entry<Integer,Long> entry : held.entrySet()) {
            if (now >= entry.getValue()) {
                events.keyRepeated(entry.getKey());
                entry.setValue(now+85000000L);
            }
        }
        MIDletAccess current = MIDletBridge.getMIDletAccess();
        if (exited || current == null || current.getDisplayAccess()!=events) System.exit(0);
    }

    private void touch(int x,int y,boolean down) {
        if (!display.isFullScreenMode()) y-=22;
        if (down) {
            if (touched) events.pointerDragged(x,y);
            else events.pointerPressed(x,y);
        } else if (touched) events.pointerReleased(x,y);
        touched = down;
    }

    private void run(BufferedReader controls,DataOutputStream out) throws Exception {
        boot();
        Thread encoder = new Thread(() -> encode(out),"K21-PNG");
        encoder.setDaemon(true);
        encoder.start();
        ScheduledExecutorService timer = Executors.newSingleThreadScheduledExecutor();
        timer.scheduleWithFixedDelay(this::repeat,20,20,TimeUnit.MILLISECONDS);
        try {
            String command;
            while ((command = controls.readLine())!=null && !command.equals("Q")) {
                String[] fields = command.split(" ");
                if (fields[0].equals("K")) key(Integer.parseInt(fields[1]),fields[2].equals("1"));
                if (fields[0].equals("T")) touch(Integer.parseInt(fields[1]),Integer.parseInt(fields[2]),
                        fields[3].equals("1"));
            }
        } finally {
            closed = true;
            timer.shutdownNow();
            Common.dispose();
        }
    }

    @SuppressWarnings("removal")
    public static void main(String[] args) {
        try {
            if (Runtime.version().feature()!=17 || System.getSecurityManager()==null)
                throw new SecurityException("Requires restricted Java 17");
            DataOutputStream frames = new DataOutputStream(new BufferedOutputStream(System.out));
            BufferedReader commands = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.US_ASCII));
            System.setIn(InputStream.nullInputStream());
            System.setOut(System.err);
            // Parent assigns the Windows Job Object before allowing any MIDlet I/O.
            if (!"BOOT".equals(commands.readLine())) throw new IOException("No parent handshake");
            ImageIO.setUseCache(false);
            K21Host host = new K21Host(Integer.parseInt(args[0]),Integer.parseInt(args[1]));
            host.run(commands,frames);
            System.exit(0);
        } catch (Throwable ex) {
            ex.printStackTrace();
            System.exit(2);
        }
    }
}
