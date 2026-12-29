import k21.retro.MrpKeys;
import k21.retro.MrpProgram;
import k21.retro.RetroArchive;
import java.awt.Color;
import java.awt.Font;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.file.Files;
import java.util.Arrays;
import javax.imageio.ImageIO;

public final class RuntimeCheck implements MrpProgram.Display {
    private final BufferedImage image = new BufferedImage(240,320,BufferedImage.TYPE_INT_RGB);
    private final Graphics2D g=image.createGraphics();
    private boolean solved;
    private int present;
    private int checks;
    private void expect(boolean ok) { if (!ok) throw new AssertionError("Check "+checks); checks++; }

    public void rect(int x,int y,int w,int h,int color) {
        if (x==0 && y==0 && w==240 && h==320) solved=false;
        g.setColor(new Color(color));
        g.fillRect(x,y,w,h);
    }
    public void text(String label,int x,int y,int color) {
        if ("ALL NINE LIT !".equals(label)) solved=true;
        g.setFont(new Font("Monospaced",Font.PLAIN,14));
        g.setColor(new Color(color));
        g.drawString(label,x,y+13);
    }
    public void present() { present++; }

    private void snapshot(File file) throws IOException { ImageIO.write(image,"png",file); }
    private int pixel(int x,int y) { return image.getRGB(x,y) & 0xffffff; }

    private MrpProgram demo(String name) throws Exception {
        File file=new File("mrp",name+".mrp");
        expect(RetroArchive.inspect(file,file.getName()).kind==RetroArchive.Kind.MRP);
        byte[] bytes=Files.readAllBytes(file.toPath());
        MrpProgram result=MrpProgram.trusted(new ByteArrayInputStream(bytes));
        expect(result!=null);
        bytes[16]^=1;
        expect(MrpProgram.trusted(new ByteArrayInputStream(bytes))==null);
        result.start(this);
        return result;
    }

    private void cases() throws Exception {
        MrpProgram game=demo("NineLights");
        expect(game.lights && present==1 && !solved);
        snapshot(new File("mrp/NineLights.png"));
        int[] start=image.getRGB(0,0,240,320,null,0,240);
        for (int i=1; i<=9; i++) {
            expect(game.key(i,true) && game.key(i,false));
            expect(game.key(i,true) && game.key(i,false));
            expect(Arrays.equals(start,image.getRGB(0,0,240,320,null,0,240)));
        }
        for (int key : new int[]{1,5,8}) { game.key(key,true); game.key(key,false); }
        expect(solved);
        game.key(11,true);
        expect(!solved && Arrays.equals(start,image.getRGB(0,0,240,320,null,0,240)));
        expect(!game.key(10,true));
        MrpProgram pad=demo("KeyLab");
        expect(!pad.lights);
        pad.key(12,true); pad.key(15,true); pad.key(5,true);
        expect(pixel(91,42)==0x87e5c5 && pixel(161,77)==0x87e5c5 && pixel(91,186)==0x87e5c5);
        snapshot(new File("mrp/KeyLab.png"));
        pad.key(12,false);
        expect(pixel(91,42)==0x224556 && pixel(91,186)==0x87e5c5);
        pad.key(15,false); pad.key(5,false);
        expect(pixel(161,77)==0x224556 && pixel(91,186)==0x224556);
        expect(pad.key(18,true) && !pad.key(18,false));
        MrpKeys keys=new MrpKeys();
        expect(!keys.accept(-1,true,0) && !keys.accept(21,true,0));
        for (int key=0;key<=20;key++) {
            expect(keys.accept(key,true,0));
            expect(!keys.accept(key,true,0) && !keys.accept(key,true,2));
        }
        for (int key=0;key<=20;key++) expect(keys.releaseNext()==key);
        expect(keys.releaseNext()==-1 && !keys.accept(1,false,0));
        System.out.println("PASS "+checks+" VM/input checks, "+present+" screen updates");
    }

    public static void main(String[] args) throws Exception {
        RuntimeCheck run=new RuntimeCheck();
        try { run.cases(); } finally { run.g.dispose(); }
    }
}
