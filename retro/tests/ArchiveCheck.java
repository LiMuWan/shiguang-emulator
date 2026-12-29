import k21.retro.RetroArchive;
import k21.retro.RetroArchive.Kind;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;
import static java.nio.charset.StandardCharsets.US_ASCII;

public final class ArchiveCheck {
    static int count;
    static void check(byte[] data, String name, Kind expected) throws Exception {
        File temp=File.createTempFile("k21-", ".tmp");
        try {
            Files.write(temp.toPath(),data);
            Kind actual;
            try { actual=RetroArchive.inspect(temp,name).kind; }
            catch (IOException bad) { actual=null; }
            if (expected!=actual) throw new AssertionError(name+" expected "+expected+" got "+actual);
            count++;
        } finally { Files.delete(temp.toPath()); }
    }
    static byte[] read(String path) throws Exception { return Files.readAllBytes(new File(path).toPath()); }
    static byte[] zip(String entry, byte[] data) throws Exception {
        ByteArrayOutputStream b=new ByteArrayOutputStream();
        try (ZipOutputStream out=new ZipOutputStream(b)) {
            out.putNextEntry(new ZipEntry(entry));
            out.write(data);
            out.closeEntry();
        }
        return b.toByteArray();
    }
    public static void main(String[] args) throws Exception {
        byte[] jar=read("midlet/KeyLab.jar");
        byte[] jad=read("midlet/KeyLab.jad");
        byte[] mrp=read("mrp/KeyLab.mrp");
        check(jar,"KeyLab.JAR",Kind.JAR);
        check(jad,"KeyLab.Jad",Kind.JAD);
        check(mrp,"KeyLab.MRP",Kind.MRP);
        check(mrp,"KeyLab.jar",null);
        check(jar,"KeyLab.mrp",null);
        check(jar,"KeyLab.apk",null);
        check(new byte[0],"empty.jar",null);
        check(Arrays.copyOf(mrp,100),"short.mrp",null);
        for (int offset : new int[]{0,4,8,12,240,244,253,257}) {
            byte[] bad=mrp.clone();
            ByteBuffer.wrap(bad).order(ByteOrder.LITTLE_ENDIAN).putInt(offset,-1);
            check(bad,"bad-"+offset+".mrp",null);
        }
        // Sequential format fixture, a single opaque start.mr payload. No code execution.
        ByteBuffer old=ByteBuffer.allocate(258).order(ByteOrder.LITTLE_ENDIAN);
        old.put("MRPG".getBytes(US_ASCII)).putInt(232).putInt(old.capacity()).putInt(0);
        old.position(240);
        old.putInt(9).put("start.mr\0".getBytes(US_ASCII)).putInt(1).put((byte)0);
        check(old.array(),"old.mrp",Kind.MRP);
        old.putInt(253,200);
        check(old.array(),"bad-old.mrp",null);
        check(zip("META-INF/MANIFEST.MF",jad),"missing-class.jar",null);
        check(zip("../bad",jar),"paths.jar",null);
        check(zip("META-INF/MANIFEST.MF",new byte[65537]),"large-mf.jar",null);
        String descriptor=new String(jad,US_ASCII);
        for (String path : new String[]{"../KeyLab.jar","https://invalid.invalid/demo.jar",
                "file:///KeyLab.jar","a%2fb.jar","other.ext"}) {
            check(descriptor.replace("KeyLab.jar",path).getBytes(US_ASCII),"bad.jad",null);
        }
        check(descriptor.replace("MIDlet-Jar-Size: ", "MIDlet-Jar-Size: -")
                .getBytes(US_ASCII),"size.jad",null);
        check((descriptor+"MIDlet-Jar-URL: twice.jar\r\n").getBytes(US_ASCII),"twice.jad",null);
        try {
            RetroArchive.copy(new ByteArrayInputStream(new byte[RetroArchive.MAX_BYTES+1]),
                    new java.io.OutputStream() {
                        public void write(int b) {}
                        public void write(byte[] b, int off, int len) {}
                    });
            throw new AssertionError("accepted oversize input");
        } catch (IOException expected) { count++; }
        System.out.println("PASS "+count+" archive checks");
        for (String file : args) {
            RetroArchive a=RetroArchive.inspect(new File(file),file);
            System.out.println(a.kind+"  "+a.description);
        }
    }
}
