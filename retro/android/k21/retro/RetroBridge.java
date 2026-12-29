package k21.retro;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ContentResolver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.widget.Toast;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.lang.ref.WeakReference;
import java.util.concurrent.atomic.AtomicBoolean;

/** One local file at a time. Call all public methods from the foreground Activity. */
public final class RetroBridge {
    private static final String J2ME = "ru.playsoftware.j2meloader";
    private static final String MRP = "com.mrpoid.mrpliset";
    private static final String MRP_ACTIVITY = "com.mrpoid.app.K21OpenActivity";
    private static final AtomicBoolean BUSY = new AtomicBoolean();
    private RetroBridge() {}

    public static void pick(Activity activity, int requestCode) {
        Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .putExtra(Intent.EXTRA_LOCAL_ONLY, true)
                .setType("*/*");
        try {
            activity.startActivityForResult(pick, requestCode);
        } catch (RuntimeException unavailable) {
            hint(activity, "未找到可用的系统文件选择器");
        }
    }

    public static void launch(Activity activity, boolean mrp) {
        if (mrp) {
            new AlertDialog.Builder(activity)
                    .setTitle("MRP · 本机演示")
                    .setItems(new String[]{"九宫灯 · 全部点亮", "按键测试", "外部完整运行时"},
                            (unused, which) -> {
                                if (which==2) launchExternal(activity, true);
                                else builtin(activity, which==0 ? "NineLights.mrp" : "KeyLab.mrp");
                            }).show();
        } else launchExternal(activity, false);
    }

    private static void builtin(Activity activity, String name) {
        if (!BUSY.compareAndSet(false,true)) {
            hint(activity,"文件检查中，请稍后重试");
            return;
        }
        Context app = activity.getApplicationContext();
        WeakReference<Activity> owner = new WeakReference<>(activity);
        new Thread(() -> {
            try (InputStream input = app.getAssets().open(name)) {
                MrpProgram demo = MrpProgram.trusted(input);
                if (demo==null) throw new IOException();
                play(owner, demo);
            } catch (IOException | RuntimeException e) {
                deliver(owner,null,null,"内置示例缺失或校验失败");
            } finally {
                BUSY.set(false);
            }
        }, "k21-mrp-open").start();
    }

    private static void play(WeakReference<Activity> owner, MrpProgram demo) {
        new Handler(Looper.getMainLooper()).post(() -> {
            Activity activity=owner.get();
            if (activity!=null) MrpPlayer.open(activity, demo);
        });
    }

    private static void launchExternal(Activity activity, boolean mrp) {
        PackageManager pm = activity.getPackageManager();
        if (mrp && !trustedMrp(activity)) {
            hint(activity, "未安装同签名的 K21 MRP 运行时");
            return;
        }
        Intent home = pm.getLaunchIntentForPackage(mrp ? MRP : J2ME);
        if (home == null) {
            hint(activity, mrp ? "未找到 MRP 主界面" : "请先安装 J2ME Loader 正式版");
            return;
        }
        start(activity, home);
    }

    public static void open(Activity activity, Uri uri) {
        if (uri == null || !"content".equals(uri.getScheme())) {
            hint(activity, "请通过系统选择器打开本地文件");
            return;
        }
        if (!BUSY.compareAndSet(false, true)) {
            hint(activity, "上一份文件还在检查中");
            return;
        }
        Context app = activity.getApplicationContext();
        WeakReference<Activity> owner = new WeakReference<>(activity);
        new Thread(() -> {
            try {
                preview(app, uri, owner);
            } catch (IOException e) {
                String message = e.getMessage();
                deliver(owner, uri, null, message == null || message.length() > 80
                        ? "文件格式异常或无法读取" : message);
            } catch (RuntimeException e) {
                deliver(owner, uri, null, "文件读取失败，请重新选择");
            } finally {
                BUSY.set(false);
            }
        }, "k21-retro-check").start();
    }

    private static void preview(Context app, Uri uri, WeakReference<Activity> owner) throws IOException {
        ContentResolver resolver = app.getContentResolver();
        String name;
        try (Cursor cursor = resolver.query(uri, new String[]{OpenableColumns.DISPLAY_NAME},
                null, null, null)) {
            if (cursor == null || !cursor.moveToFirst()) throw new IOException("文件名不可读");
            name = cursor.getString(0);
        }
        File file = File.createTempFile("retro-", ".tmp", app.getCacheDir());
        try {
            try (InputStream input = resolver.openInputStream(uri);
                 FileOutputStream out = new FileOutputStream(file)) {
                RetroArchive.copy(input, out);
            }
            RetroArchive info=RetroArchive.inspect(file, name);
            if (info.kind==RetroArchive.Kind.MRP && file.length()<=MrpProgram.MAX_DEMO) {
                try (InputStream input=new FileInputStream(file)) {
                    MrpProgram demo=MrpProgram.trusted(input);
                    if (demo!=null) {
                        play(owner,demo);
                        return;
                    }
                }
            }
            deliver(owner,uri,info,null);
        } finally {
            file.delete();
        }
    }

    private static void deliver(WeakReference<Activity> owner, Uri uri,
                                RetroArchive info, String error) {
        new Handler(Looper.getMainLooper()).post(() -> {
            Activity activity = owner.get();
            if (activity == null || activity.isDestroyed() || activity.isFinishing()) return;
            if (info == null) {
                hint(activity, error);
                return;
            }
            boolean mrp = info.kind == RetroArchive.Kind.MRP;
            String mime = mrp ? "application/mrp" :
                    info.kind == RetroArchive.Kind.JAD ?
                            "text/vnd.sun.j2me.app-descriptor" : "application/java-archive";
            Intent view = new Intent(Intent.ACTION_VIEW)
                    .setDataAndType(uri, mime)
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            if (mrp) view.setClassName(MRP, MRP_ACTIVITY);
            else view.setPackage(J2ME);
            boolean available = (!mrp || trustedMrp(activity)) &&
                    view.resolveActivityInfo(activity.getPackageManager(), 0) != null;
            String help = available ? "请确认文件来源可信，仅向运行时临时授权读取。"
                    : mrp ? "未安装同签名的 K21 MRP 适配版，无法运行。"
                          : "需安装 J2ME Loader 正式版后重新导入。";
            AlertDialog.Builder dialog = new AlertDialog.Builder(activity)
                    .setTitle(mrp ? "MRP 文件检查" : "Java ME 文件检查")
                    .setMessage(info.description + "\n\n" + help)
                    .setNegativeButton(available ? "取消" : "返回", null);
            if (available) dialog.setPositiveButton("交给运行时",
                    (unused, which) -> start(activity, view));
            dialog.show();
        });
    }

    private static boolean trustedMrp(Activity activity) {
        return activity.getPackageManager().checkSignatures(activity.getPackageName(), MRP)
                == PackageManager.SIGNATURE_MATCH;
    }

    private static void start(Activity activity, Intent intent) {
        try {
            activity.startActivity(intent);
        } catch (RuntimeException e) {
            hint(activity, "无法启动，请检查运行时及授权");
        }
    }

    private static void hint(Context context, String text) {
        Toast.makeText(context, text, Toast.LENGTH_LONG).show();
    }
}
