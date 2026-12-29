package k21.retro;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import java.util.jar.Attributes;
import java.util.jar.Manifest;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** Bounded structural checks only. Never loads code or extracts a file to a caller-supplied path. */
public final class RetroArchive {
    public enum Kind { JAR, JAD, MRP }
    public final Kind kind;
    public final String description;
    public static final int MAX_BYTES = 16 * 1024 * 1024;
    private static final int MAX_ENTRIES = 4096;
    private static final int MAX_METADATA = 64 * 1024;

    private RetroArchive(Kind kind, String detail) {
        this.kind = kind;
        this.description = detail;
    }

    static void require(boolean ok, String why) throws IOException {
        if (!ok) throw new IOException(why);
    }

    public static void copy(InputStream input, OutputStream output) throws IOException {
        require(input != null, "无法读取所选文档");
        byte[] buffer = new byte[16384];
        int n, total = 0;
        while ((n = input.read(buffer)) != -1) {
            total += n;
            require(total <= MAX_BYTES, "仅接受 16 MiB 以内的怀旧应用");
            output.write(buffer, 0, n);
        }
        require(total > 0, "文件为空");
    }

    public static RetroArchive inspect(File file, String displayName) throws IOException {
        require(file.length() > 0 && file.length() <= MAX_BYTES, "文件为空或超过 16 MiB");
        String name = displayName == null ? "" : displayName.toLowerCase(Locale.ROOT);
        if (name.endsWith(".mrp")) return inspectMrp(file);
        if (name.endsWith(".jar")) return inspectJar(file);
        if (name.endsWith(".jad")) {
            require(file.length() <= MAX_METADATA, "JAD 描述文件过大");
            try (InputStream in = new FileInputStream(file)) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                copy(in, out);
                String text = new String(out.toByteArray(), "UTF-8");
                // J2ME Loader can fetch JARs referenced by a JAD. Permit only one local basename.
                Set<String> keys = new HashSet<String>();
                for (String line : text.split("[\\r\\n]+")) {
                    if (line.isEmpty()) continue;
                    int colon = line.indexOf(':');
                    require(colon > 0 && !line.startsWith(" ") && line.indexOf(':', colon + 1) < 0 &&
                            keys.add(line.substring(0, colon).trim().toLowerCase(Locale.ROOT)),
                            "仅支持简单的本地 JAD，请直接选择配套 JAR");
                }
                Attributes attrs = new Manifest(new ByteArrayInputStream((text + "\r\n\r\n")
                        .getBytes("UTF-8"))).getMainAttributes();
                String jar = field(attrs, "MIDlet-Jar-URL");
                require(jar.matches("[a-zA-Z0-9_][-a-zA-Z0-9_ .]{0,125}\\.[jJ][aA][rR]"),
                        "仅支持本地 JAD，请直接选择配套 JAR");
                String size = field(attrs, "MIDlet-Jar-Size");
                require(size.matches("[1-9][0-9]{0,7}") && Long.parseLong(size) <= MAX_BYTES,
                        "JAD 中的 JAR 大小无效");
                return new RetroArchive(Kind.JAD, title(attrs) + "\n运行时还需选择 " + jar);
            }
        }
        throw new IOException("请选择 .jar、.jad 或 .mrp 文件");
    }

    private static String field(Attributes attrs, String key) throws IOException {
        String value = attrs.getValue(key);
        require(value != null && !value.trim().isEmpty(), "缺少 " + key);
        return value.trim();
    }

    private static String title(Attributes attrs) throws IOException {
        field(attrs, "MIDlet-Vendor");
        String text = field(attrs, "MIDlet-Name") + " " + field(attrs, "MIDlet-Version");
        require(text.length() <= 160 && !text.matches("(?s).*[\\p{Cc}\\p{Cf}].*"), "名称过长或格式异常");
        return text;
    }

    private static RetroArchive inspectJar(File file) throws IOException {
        Attributes attrs = null;
        Set<String> entries = new HashSet<String>();
        byte[] buffer = new byte[8192];
        int total = 0;
        try (ZipInputStream zip = new ZipInputStream(new FileInputStream(file))) {
            ZipEntry entry;
            while ((entry = zip.getNextEntry()) != null) {
                String name = entry.getName();
                require(name.length() <= 512 && !name.startsWith("/") && name.indexOf('\\') == -1 &&
                        name.indexOf('\0') == -1 && !("/" + name + "/").contains("/../") &&
                        !name.contains(":") && entries.add(name) && entries.size() <= MAX_ENTRIES,
                        "JAR 路径、重复项或条目数异常");
                boolean isManifest = "META-INF/MANIFEST.MF".equals(name);
                ByteArrayOutputStream metadata = isManifest ? new ByteArrayOutputStream() : null;
                int n;
                while ((n = zip.read(buffer)) != -1) {
                    total += n;
                    require(total <= 2 * MAX_BYTES, "JAR 解压后超过 32 MiB");
                    if (isManifest) {
                        require(metadata.size() + n <= MAX_METADATA, "清单过大");
                        metadata.write(buffer, 0, n);
                    }
                }
                if (isManifest) {
                    attrs = new Manifest(new ByteArrayInputStream(metadata.toByteArray())).getMainAttributes();
                }
            }
        }
        require(attrs != null, "缺少 Java ME 清单");
        String[] first = field(attrs, "MIDlet-1").split(",", -1);
        require(first.length == 3 && !first[2].trim().isEmpty() &&
                entries.contains(first[2].trim().replace('.', '/') + ".class"), "MIDlet 入口类缺失");
        return new RetroArchive(Kind.JAR, title(attrs));
    }

    private static long u32(RandomAccessFile f) throws IOException {
        return Integer.reverseBytes(f.readInt()) & 0xffffffffL;
    }

    private static RetroArchive inspectMrp(File file) throws IOException {
        try (RandomAccessFile f = new RandomAccessFile(file, "r")) {
            require(f.length() >= 16 && f.readInt() == 0x4d525047, "缺少 MRPG 文件头");
            long start = u32(f) + 8;
            long length = u32(f);
            long index = u32(f);
            require(length == f.length() && start >= 16 && start < length, "MRP 文件长度异常");
            boolean indexed = start > 240;
            if (indexed) require(index >= 16 && index < start, "MRP 索引偏移异常");
            long end = indexed ? start : length;
            f.seek(indexed ? index : start);
            int count = 0;
            boolean hasStart = false;
            while (f.getFilePointer() < end) {
                require(++count <= MAX_ENTRIES, "MRP 条目过多");
                long n = u32(f);
                require(n >= 1 && n < 128 && f.getFilePointer() + n + (indexed ? 12 : 4) <= end,
                        "MRP 资源名或索引长度异常");
                byte[] bytes = new byte[(int)n];
                f.readFully(bytes);
                int size = bytes.length;
                if (bytes[size - 1] == 0) size--;
                String name = new String(bytes, 0, size, "ISO-8859-1");
                require(!name.isEmpty() && name.indexOf('\0') == -1 && !name.startsWith("/") &&
                        !name.startsWith("\\") && !name.contains(":") &&
                        !("/" + name.replace('\\','/') + "/").contains("/../"), "MRP 资源路径异常");
                long offset = indexed ? u32(f) : f.getFilePointer() + 4;
                long amount = u32(f);
                require(offset >= start && offset + amount <= length, "MRP 资源超出包范围");
                if ("start.mr".equals(name) && amount != 0) hasStart = true;
                if (indexed) u32(f);
                else f.seek(offset + amount);
            }
            require(count > 0 && f.getFilePointer() == end, "MRP 索引不完整");
            require(hasStart, "缺少 start.mr，可能是插件或非标准入口");
            return new RetroArchive(Kind.MRP, (indexed ? "索引式" : "顺序式") + " MRP · " + count + " 项");
        }
    }
}
