package com.mrpoid.app;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.widget.Toast;

import com.mrpoid.MrpoidMain;
import com.mrpoid.core.Emulator;
import k21.retro.RetroArchive;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.security.DigestOutputStream;
import java.security.MessageDigest;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Receiver for an authorized, modernized MRP runtime. Install with a signature permission.
 * All emulator processes must already use the same app-private VM root and display profile.
 * Keep the entry activity alive while the asynchronous process manager starts the VM.
 */
public final class K21OpenActivity extends Activity {
    private static final AtomicBoolean BUSY=new AtomicBoolean();
    private String pending;
    private boolean started;
    private boolean foreground;

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        Intent intent=getIntent();
        Uri uri=intent.getData();
        if (!Intent.ACTION_VIEW.equals(intent.getAction()) || !"application/mrp".equals(intent.getType())
                || uri==null || !"content".equals(uri.getScheme()) ||
                (intent.getFlags()&Intent.FLAG_GRANT_READ_URI_PERMISSION)==0) {
            stopWith("请选择有效的 MRP 文档");
            return;
        }
        if (!BUSY.compareAndSet(false,true)) {
            stopWith("请等待当前文件导入完成");
            return;
        }
        new Thread(() -> {
            try {
                String target=stage(uri);
                runOnUiThread(() -> {
                    pending=target;
                    launchIfReady();
                });
            } catch (Exception e) {
                runOnUiThread(() -> stopWith("导入失败，请检查文件、存储空间和私有目录设置"));
            } finally {
                BUSY.set(false);
            }
        },"k21-mrp-import").start();
    }

    private String stage(Uri uri) throws Exception {
        File dir=new File(Emulator.getInstance().getVmFullPath()).getCanonicalFile();
        String prefix=getFilesDir().getCanonicalPath()+File.separator;
        if (!dir.getPath().startsWith(prefix) || !dir.isDirectory()) {
            throw new IOException("Expected initialized private VM directory");
        }
        File temp=File.createTempFile("k21-in-", ".tmp",dir);
        try {
            MessageDigest hash=MessageDigest.getInstance("SHA-256");
            try (InputStream source=getContentResolver().openInputStream(uri);
                 FileOutputStream out=new FileOutputStream(temp);
                 DigestOutputStream digest=new DigestOutputStream(out,hash)) {
                RetroArchive.copy(source,digest);
                out.getFD().sync();
            }
            RetroArchive.inspect(temp,"import.mrp");
            StringBuilder name=new StringBuilder("k21-");
            for (byte b:hash.digest()) {
                name.append(Character.forDigit((b & 255)>>>4,16));
                name.append(Character.forDigit(b & 15,16));
            }
            File destination=new File(dir,name.append(".mrp").toString());
            if (!destination.equals(destination.getCanonicalFile())) throw new IOException("Invalid destination");
            File[] files=dir.listFiles();
            if (files==null) throw new IOException("Unreadable directory");
            long used=temp.length();
            for (File old : files) {
                if (old.getName().startsWith("k21-") && old.getName().endsWith(".mrp")
                        && !old.equals(destination)) used+=old.length();
            }
            if (used>64L*1024*1024) throw new IOException("Imported package quota exceeded");
            if (!temp.renameTo(destination)) throw new IOException("Unable to publish private file");
            return destination.getName();
        } finally {
            if (temp.exists()) temp.delete();
        }
    }

    private void launchIfReady() {
        if (!foreground || isDestroyed() || isFinishing() || pending==null || started) return;
        started=true;
        try {
            MrpoidMain.runMrp(this,pending);
        } catch (RuntimeException e) {
            stopWith("MRP 进程启动失败");
        }
    }
    @Override protected void onResume() {
        super.onResume();
        foreground=true;
        launchIfReady();
    }
    @Override protected void onPause() {
        foreground=false;
        super.onPause();
    }
    @Override protected void onRestart() {
        super.onRestart();
        if (started) finish();
    }
    private void stopWith(String message) {
        if (isDestroyed()) return;
        Toast.makeText(this,message,Toast.LENGTH_LONG).show();
        finish();
    }
}
