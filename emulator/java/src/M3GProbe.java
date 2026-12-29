import javax.microedition.lcdui.Graphics;
import javax.microedition.lcdui.Image;
import javax.microedition.m3g.Background;
import javax.microedition.m3g.Graphics3D;
import javax.microedition.m3g.Image2D;
import javax.microedition.m3g.Loader;

/** Sanity check the optional renderer from within an isolated MIDlet. */
final class M3GProbe {
    static void check() {
        try {
            Image2D texture = (Image2D) Loader.load("/pixel.png")[0];
            if (texture.getWidth() != 1 || texture.getHeight() != 1)
                throw new AssertionError("Texture size");
        } catch (Exception e) { throw new AssertionError(e); }

        Image image = Image.createImage(8, 8);
        Graphics g = image.getGraphics();
        g.setColor(0x102030);
        g.fillRect(0, 0, 8, 8);
        g.translate(1, 2);
        g.setClip(1, 1, 4, 3);
        Graphics3D renderer = Graphics3D.getInstance();
        Background bg = new Background();
        bg.setColor(0xff336699);
        renderer.bindTarget(g);
        try { renderer.clear(bg); }
        finally { renderer.releaseTarget(); }
        int[] pixels = new int[64];
        image.getRGB(pixels, 0, 8, 0, 0, 8, 8);
        for (int y = 0; y < 8; y++) {
            for (int x = 0; x < 8; x++) {
                boolean inside = x >= 2 && x < 6 && y >= 3 && y < 6;
                if ((pixels[8*y+x] & 0xffffff) != (inside ? 0x336699 : 0x102030))
                    throw new AssertionError("M3G clipping at " + x + "," + y
                            + " color " + Integer.toHexString(pixels[8*y+x]));
            }
        }
        System.out.println("K21_M3G_OK");
    }
}
