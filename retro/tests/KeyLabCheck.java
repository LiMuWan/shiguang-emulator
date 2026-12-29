import java.io.File;
import java.awt.image.BufferedImage;
import java.lang.reflect.Field;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import javax.imageio.ImageIO;
import org.microemu.MIDletBridge;
import org.microemu.DisplayAccess;
import org.microemu.app.Headless;
import org.microemu.device.DeviceFactory;
import org.microemu.device.j2se.J2SEMutableImage;
import org.microemu.device.j2se.J2SEDeviceDisplay;

/** Drives the actual MIDlet through MicroEmulator's LCDUI display adapter, without Android. */
public final class KeyLabCheck {
    static void flush(DisplayAccess lcd) throws Exception {
        CountDownLatch done = new CountDownLatch(1);
        lcd.getDisplay().callSerially(done::countDown);
        if (!done.await(3, TimeUnit.SECONDS)) throw new AssertionError("LCD queue timeout");
    }
    static Object field(Object pad, String name) throws Exception {
        Field f = pad.getClass().getDeclaredField(name);
        f.setAccessible(true);
        return f.get(pad);
    }
    public static void main(String[] args) {
        try {
            Headless.main(new String[]{args[0]});
            DisplayAccess lcd = MIDletBridge.getMIDletAccess().getDisplayAccess();
            flush(lcd);
            Object pad = lcd.getCurrent();
            if (!"KeyLab$Pad".equals(pad.getClass().getName())) throw new AssertionError("wrong MIDlet");
            lcd.keyPressed(-1);
            lcd.keyPressed(-4);
            lcd.keyPressed(53);
            lcd.keyRepeated(53);
            flush(lcd);
            lcd.serviceRepaints();
            boolean[] held = (boolean[])field(pad, "held");
            if (!held[1] || !held[5] || !held[11]) throw new AssertionError("incomplete chord");
            J2SEDeviceDisplay display = (J2SEDeviceDisplay)DeviceFactory.getDevice().getDeviceDisplay();
            J2SEMutableImage image = (J2SEMutableImage)display.getDisplayImage();
            if (image.getWidth()!=240 || image.getHeight()!=320) throw new AssertionError("wrong dimensions");
            ImageIO.write((BufferedImage)image.getImage(), "png", new File(args[1]));
            lcd.keyReleased(-1);
            lcd.keyReleased(53);
            lcd.keyReleased(-4);
            flush(lcd);
            if ((Integer)field(pad,"down") != 3 || (Integer)field(pad,"up") != 3 ||
                    (Integer)field(pad,"repeat") != 1) throw new AssertionError("counts");
            for (boolean b : held) if (b) throw new AssertionError("stuck key");
            System.out.println("PASS KeyLab 240x320, 3 down / 3 up / 1 repeat");
            System.exit(0);
        } catch (Throwable e) {
            e.printStackTrace();
            System.exit(1);
        }
    }
}
