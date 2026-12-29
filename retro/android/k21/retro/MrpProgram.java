package k21.retro;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.Map;

/**
 * Interpreter for a small forward-only subset of Mythroad 0x80 bytecode.
 * Only the two exact first-party packages may execute in the launcher's UID.
 * There is no ARM loader, general Lua evaluator, I/O or Java reflection.
 */
public final class MrpProgram {
    private static final String KEYS = "e55a183bf77af0841426dcebc37168466e3693d5ea22441cfea2bf584567a595";
    private static final String LIGHTS = "8d461602a73e44b7dd28c0dabd2e987b061f4914b52bda808ecff4bc7c34c8a8";
    public static final int MAX_DEMO = 16384;

    public interface Display {
        void rect(int x, int y, int w, int h, int rgb);
        void text(String text, int x, int y, int rgb);
        void present();
    }

    private static final class Function {
        final Object[] constants;
        final Function child;
        final int[] code;
        Function(ByteBuffer in, int depth) throws IOException {
            string(in);
            in.getInt();
            check(in.get()==0 && in.get()==(depth==0 ? 0 : 3) && in.get()==0 && in.get()==16);
            check(in.getInt()==0 && in.getInt()==0 && in.getInt()==0);
            constants = new Object[size(in, 256)];
            for (int j=0; j<constants.length; j++) {
                int tag = in.get();
                if (tag==3) {
                    constants[j] = in.getInt();
                } else {
                    check(tag==4);
                    constants[j] = string(in);
                }
            }
            int nested = size(in, depth==0 ? 1 : 0);
            child = nested==0 ? null : new Function(in, depth+1);
            code = new int[size(in, 2048)];
            for (int j=0; j<code.length; j++) code[j] = in.getInt();
        }
        private static int size(ByteBuffer in, int limit) throws IOException {
            int n = in.getInt();
            check(n>=0 && n<=limit);
            return n;
        }
        private static String string(ByteBuffer in) throws IOException {
            int n = size(in, 128);
            check(n>=1);
            byte[] bytes = new byte[n-1];
            in.get(bytes);
            check(in.get()==0);
            return new String(bytes, StandardCharsets.US_ASCII);
        }
    }

    private final Function main;
    private final Object[] regs = new Object[16];
    private final Map<String,Object> globals = new HashMap<>();
    public final boolean lights;
    private Display display;
    private boolean closed;

    private MrpProgram(Function main, boolean lights) {
        this.main = main;
        this.lights = lights;
    }

    private static void check(boolean ok) throws IOException {
        if (!ok) throw new IOException("不支持的 MRP 字节码");
    }

    /** Returns null for external packages. The caller owns the input stream. */
    public static MrpProgram trusted(InputStream input) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] temp = new byte[2048];
        int n;
        while ((n=input.read(temp))!=-1) {
            if (out.size()+n > MAX_DEMO) return null;
            out.write(temp,0,n);
        }
        byte[] file = out.toByteArray();
        StringBuilder hash = new StringBuilder(64);
        try {
            for (byte b : MessageDigest.getInstance("SHA-256").digest(file)) {
                hash.append(Character.forDigit((b & 255) >>> 4,16));
                hash.append(Character.forDigit(b & 15,16));
            }
        } catch (NoSuchAlgorithmException impossible) {
            throw new IOException(impossible);
        }
        boolean lights = LIGHTS.contentEquals(hash);
        if (!lights && !KEYS.contentEquals(hash)) return null;
        ByteBuffer in = ByteBuffer.wrap(file).order(ByteOrder.LITTLE_ENDIAN);
        check(in.getInt()==0x4750524d);
        int endIndex = in.getInt()+8;
        check(in.getInt()==file.length);
        int index = in.getInt();
        in.position(index);
        check("start.mr".equals(Function.string(in)));
        int offset = in.getInt(), amount = in.getInt();
        in.getInt();
        check(in.position()==endIndex && offset >= endIndex && offset+amount==file.length);
        in.position(offset);
        check(in.getInt()==0x50524d1b && in.getShort()==0x0180);
        Function root = new Function(in,0);
        check(!in.hasRemaining() && root.child!=null);
        return new MrpProgram(root, lights);
    }

    public void start(Display screen) throws IOException {
        check(display == null);
        display = screen;
        execute(main);
    }

    /** Each event is one complete make/break edge, with no auto repeat. */
    public boolean key(int key, boolean down) throws IOException {
        if (closed) return false;
        check(display!=null && key>=0 && key<=20);
        regs[0] = down ? 0 : 1;
        regs[1] = key;
        regs[2] = 0;
        execute((Function)globals.get("dealevent"));
        return !closed;
    }

    private Object operand(Function f, int ref) {
        return ref>=250 ? f.constants[ref-250] : regs[ref];
    }

    private void execute(Function f) throws IOException {
        check(f!=null);
        int pc=0, budget=2048, draws=128;
        while (pc<f.code.length && !closed) {
            check(--budget>=0);
            int word=f.code[pc++], op=word&63, a=word>>>24, bx=(word>>>6)&262143;
            int b=bx>>>9, c=bx&511;
            check(a<regs.length);
            switch (op) {
                case 1: regs[a]=f.constants[bx]; break; // LOADK
                case 5: { // GETGLOBAL
                    String name=(String)f.constants[bx];
                    regs[a]=name.startsWith("_") ? name : globals.get(name);
                    break;
                }
                case 7: // SETGLOBAL
                    check(globals.size()<32);
                    globals.put((String)f.constants[bx],regs[a]);
                    break;
                case 12: regs[a]=(Integer)operand(f,b)+(Integer)operand(f,c); break;
                case 13: regs[a]=(Integer)operand(f,b)-(Integer)operand(f,c); break;
                case 20: // JMP, forward only
                    check(bx>=131071 && pc+(bx-131071)<f.code.length);
                    pc+=bx-131071;
                    break;
                case 21: // EQ, conditional skip
                    if (operand(f,b).equals(operand(f,c)) != (a!=0)) pc++;
                    break;
                case 25: // CALL host primitives with no return values
                    check(--draws>=0 && b>=1 && a+b<=regs.length && c==1);
                    call((String)regs[a],a+1,b-1);
                    break;
                case 27: return;
                case 34:
                    check(bx==0 && f.child!=null);
                    regs[a]=f.child;
                    break;
                default: throw new IOException("未知指令");
            }
        }
    }

    private int value(int i) { return (Integer)regs[i]; }
    private int rgb(int i) { return (value(i)<<16) | (value(i+1)<<8) | value(i+2); }
    private void call(String name, int start, int count) throws IOException {
        switch (name) {
            case "_clearScr":
                check(count==3);
                display.rect(0,0,240,320,rgb(start));
                break;
            case "_drawRect":
                check(count==7);
                display.rect(value(start),value(start+1),value(start+2),value(start+3),rgb(start+4));
                break;
            case "_drawText":
                check(count==6);
                display.text((String)regs[start],value(start+1),value(start+2),rgb(start+3));
                break;
            case "_dispUpEx": check(count==4); display.present(); break;
            case "_exit": check(count==0); closed=true; break;
            default: throw new IOException("不支持的 MRP 函数");
        }
    }
}
