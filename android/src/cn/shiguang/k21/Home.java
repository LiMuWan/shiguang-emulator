package cn.shiguang.k21;

import android.app.Activity;
import android.content.*;
import android.content.pm.ResolveInfo;
import android.graphics.*;
import android.net.Uri;
import android.os.*;
import android.provider.*;
import android.view.*;
import android.widget.Toast;
import static android.view.KeyEvent.*;
import java.io.*;
import java.util.*;
import java.text.*;
import k21.retro.RetroBridge;

/** Launcher for 480 x 640. All navigation and touch hit testing share one focus index. */
public final class Home extends Activity {
    private enum Page { HOME, GAMES, TOOLS, SETTINGS, APPS, GAME, WATCH, KEYS }
    private static final int PICK = 21;
    private static final String[] MAIN = {"拨号","游戏","相机","工具","应用","设置"};
    private static final String[] GAMES = {"贪吃蛇","打开 JAR / JAD / MRP","Java ME 运行库","MRP · 九宫灯 / 测键","冒泡社区 · 官网介绍"};
    private static final String[] TOOLS = {"秒表","按键测试","系统时钟","联系人"};
    private static final String[] SETTINGS = {"无线局域网","蓝牙","系统设置","选择默认桌面"};
    private static final String[] EMPTY = {};
    private Page page = Page.HOME;
    private int selected=1, homeChoice=1, gameChoice, toolChoice;
    private final ArrayList<ComponentName> apps = new ArrayList<>();
    private String[] names = EMPTY;
    private int queryGeneration;
    private final Snake snake = new Snake(System.nanoTime());
    private final LinkedHashSet<Integer> held = new LinkedHashSet<>();
    private long presses, elapsed, since, deliveryMs;
    private boolean running;
    private String lastKey = "请按实体键";
    private Panel panel;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        setContentView(panel = new Panel(this));
    }
    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        if (Intent.ACTION_MAIN.equals(intent.getAction())) show(Page.HOME);
    }
    @Override protected void onResume() {
        super.onResume();
        panel.active = true;
        panel.schedule();
        if (page==Page.APPS) loadApps();
    }
    @Override protected void onPause() {
        panel.active = false;
        panel.removeCallbacks(panel);
        held.clear();
        if (page==Page.GAME) snake.pause();
        super.onPause();
    }
    @Override protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        if (code==PICK && result==RESULT_OK && data!=null) RetroBridge.open(this,data.getData());
    }
    private String[] menu() {
        switch(page) {
            case HOME:return MAIN;
            case GAMES:return GAMES;
            case TOOLS:return TOOLS;
            case APPS:return names;
            case SETTINGS:return SETTINGS;
            default:return EMPTY;
        }
    }
    private void show(Page target) {
        queryGeneration++;
        page = target;
        selected = target==Page.HOME ? homeChoice : target==Page.GAMES ? gameChoice : target==Page.TOOLS ? toolChoice : 0;
        held.clear();
        if (page==Page.APPS) loadApps();
        if (page==Page.KEYS) { presses=0; deliveryMs=0; lastKey="请按实体键"; }
        panel.schedule();
    }
    @Override public void onBackPressed() {
        if(page==Page.HOME) {
            if(!isDefaultHome()) finish();
        } else show(page==Page.GAME ? Page.GAMES :
                page==Page.WATCH || page==Page.KEYS ? Page.TOOLS : Page.HOME);
    }
    private boolean isDefaultHome() {
        ResolveInfo home = getPackageManager().resolveActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME),0);
        return home!=null && home.activityInfo!=null && getPackageName().equals(home.activityInfo.packageName);
    }
    private void open(Intent i) {
        try { startActivity(i); }
        catch (RuntimeException e) { Toast.makeText(this, "此设备没有提供相应功能",Toast.LENGTH_SHORT).show(); }
    }
    private void loadApps() {
        final int id=++queryGeneration;
        names=EMPTY;
        apps.clear();
        panel.invalidate();
        final Context app=getApplicationContext();
        new Thread(()-> {
            TreeMap<String, ComponentName> found = new TreeMap<>();
            Intent i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
            try {
                for(ResolveInfo r:app.getPackageManager().queryIntentActivities(i,0)){
                    if(!r.activityInfo.exported || app.getPackageName().equals(r.activityInfo.packageName)) continue;
                    ComponentName c=new ComponentName(r.activityInfo.packageName,r.activityInfo.name);
                    String name=r.loadLabel(app.getPackageManager()).toString();
                    found.put(name+"\u0001"+c.flattenToString(),c);
                }
            } catch(RuntimeException ignored) { found.clear(); }
            runOnUiThread(()-> {
                if (isDestroyed() || id!=queryGeneration) return;
                names=new String[found.size()];
                for(Map.Entry<String,ComponentName> e:found.entrySet()){
                    names[apps.size()]=e.getKey().split("\u0001",2)[0];
                    apps.add(e.getValue());
                }
                if(selected>=names.length) selected=0;
                panel.invalidate();
            });
        },"k21-apps").start();
    }
    private long watchTime() { return elapsed+(running?SystemClock.elapsedRealtime()-since:0); }
    private void choose() {
        switch(page) {
        case HOME:
            homeChoice=selected;
            switch(selected){
                case 0: open(new Intent(Intent.ACTION_DIAL)); break;
                case 1: show(Page.GAMES); break;
                case 2: open(new Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA)); break;
                case 3: show(Page.TOOLS); break;
                case 4: show(Page.APPS); break;
                case 5: show(Page.SETTINGS); break;
            } break;
        case GAMES:
            gameChoice=selected;
            switch(selected) {
                case 0: snake.reset(); show(Page.GAME); break;
                case 1: RetroBridge.pick(this,PICK); break;
                case 2: RetroBridge.launch(this,false); break;
                case 3: RetroBridge.launch(this,true); break;
                case 4: open(new Intent(Intent.ACTION_VIEW,Uri.parse("https://www.kmgame1.com/about.html"))); break;
            } break;
        case TOOLS:
            toolChoice=selected;
            if(toolChoice==0) show(Page.WATCH);
            else if(toolChoice==1) show(Page.KEYS);
            else if(toolChoice==2) open(new Intent(AlarmClock.ACTION_SHOW_ALARMS));
            else if(toolChoice==3) open(new Intent(Intent.ACTION_VIEW, ContactsContract.Contacts.CONTENT_URI));
            break;
        case SETTINGS:
            open(new Intent(new String[]{Settings.ACTION_WIFI_SETTINGS, Settings.ACTION_BLUETOOTH_SETTINGS,
                    Settings.ACTION_SETTINGS,Settings.ACTION_HOME_SETTINGS}[selected])); break;
        case APPS: if(selected<apps.size()) open(Intent.makeMainActivity(apps.get(selected))); break;
        case GAME: snake.toggle(); panel.schedule(); break;
        case WATCH:
            elapsed=watchTime();
            since=SystemClock.elapsedRealtime(); running=!running;
            panel.schedule(); break;
        default: break;
        }
    }
    private void direction(int d) {
        if(page==Page.GAME) snake.turn(d);
        int n = menu().length;
        if (n>0) {
            int stride=page==Page.HOME?3:1;
            int delta=(d==Snake.UP?-stride:d==Snake.DOWN?stride:d==Snake.LEFT?-1:1);
            selected=(selected+n+delta)%n;
        }
        panel.invalidate();
    }
    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        int k=e.getKeyCode();
        if(page==Page.KEYS && k!=KEYCODE_BACK && k!=KEYCODE_SOFT_RIGHT && k!=KEYCODE_ESCAPE &&
            k!=KEYCODE_POWER && k!=KEYCODE_VOLUME_UP && k!=KEYCODE_VOLUME_DOWN) {
            if(e.getAction()==ACTION_UP) held.remove(k);
            else if(e.getAction()==ACTION_DOWN && held.add(k)) {
                presses++;
                deliveryMs=Math.max(0,SystemClock.uptimeMillis()-e.getEventTime());
            }
            lastKey=keyCodeToString(k).replace("KEYCODE_","")+"   ·   "+e.getScanCode();
            panel.invalidate();
            return true;
        }
        return super.dispatchKeyEvent(e);
    }
    @Override public boolean onKeyDown(int k, KeyEvent e) {
        int d=k==KEYCODE_DPAD_UP?0:k==KEYCODE_DPAD_RIGHT?1:k==KEYCODE_DPAD_DOWN?2:k==KEYCODE_DPAD_LEFT?3:-1;
        if(d>=0) { direction(d); return true; }
        if(k==KEYCODE_BACK || k==KEYCODE_SOFT_RIGHT || k==KEYCODE_ESCAPE) {
            if(e.getRepeatCount()==0) onBackPressed(); return true;
        }
        if(k==KEYCODE_DPAD_CENTER || k==KEYCODE_ENTER || k==KEYCODE_SOFT_LEFT || k==KEYCODE_MENU) {
            if(e.getRepeatCount()==0) choose(); return true;
        }
        if(k==KEYCODE_CALL) { if(e.getRepeatCount()==0) open(new Intent(Intent.ACTION_DIAL)); return true; }
        if(k==KEYCODE_ENDCALL) { show(Page.HOME); return true; }
        int num = k-KEYCODE_0;
        if(num>=0 && num<=9) {
            if(e.getRepeatCount()>0) return true;
            if(page==Page.GAME) {
                if(num==5) choose();
                else if(num==2 || num==6 || num==8 || num==4) direction(num==2?0:num==6?1:num==8?2:3);
            } else if(page==Page.WATCH && num==0) {
                elapsed=0; since=SystemClock.elapsedRealtime(); panel.invalidate();
            } else if(num>0 && num<=menu().length) { selected=num-1; choose(); }
            return true;
        }
        return super.onKeyDown(k,e);
    }

    private final class Panel extends View implements Runnable {
        private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final int ink=0xff192824, ivory=0xfff6f4ed, orange=0xfffa6029, muted=0xff52625c, light=0xffe5e9df;
        private final DateFormat clock=new SimpleDateFormat("HH:mm",Locale.CHINA);
        private final DateFormat date=new SimpleDateFormat("M 月 d 日   EEEE",Locale.CHINA);
        private float sx=1,sy=1,downY;
        boolean active;
        private Bitmap wall;
        private final Bitmap[] icons=new Bitmap[6];
        private final BatteryManager power;
        Panel(Context c) {
            super(c); setFocusable(true); setFocusableInTouchMode(true);
            power=(BatteryManager)c.getSystemService(BATTERY_SERVICE);
            wall=asset("wall.png");
            for(int n=0;n<icons.length;n++) icons[n]=asset(n+".png");
        }
        private Bitmap asset(String name) {
            try (InputStream s=getAssets().open(name)) { return BitmapFactory.decodeStream(s); }
            catch(IOException e) { return null; }
        }
        private void centered(Canvas c,String s,int x,int y,int size) {
            p.setTextAlign(Paint.Align.CENTER);
            text(c,s,x,y,size,Color.WHITE,true);
            p.setTextAlign(Paint.Align.LEFT);
        }
        void schedule() {
            removeCallbacks(this); invalidate();
            if (!active) return;
            if (page==Page.GAME && !snake.paused() && !snake.ended()) postDelayed(this,165);
            if (page==Page.WATCH && running) postDelayed(this,100);
            if (page==Page.HOME) postDelayed(this,60000-System.currentTimeMillis()%60000+30);
        }
        @Override public void run(){ if(page==Page.GAME) snake.tick(); schedule(); }
        private void box(Canvas c,float x,float y,float w,float h,int color,float radius){
            p.setColor(color); c.drawRoundRect(x,y,x+w,y+h,radius,radius,p);
        }
        private void text(Canvas c,String s,int x,int y,int size,int color,boolean bold){
            p.setColor(color); p.setTextSize(size); p.setFakeBoldText(bold); c.drawText(s,x,y,p);
        }
        private int offset() { return Math.max(0,selected-4); }
        @Override protected void onDraw(Canvas c) {
            sx=getWidth()/480f; sy=getHeight()/640f;
            c.save(); c.scale(sx,sy); c.drawColor(ivory);
            String[] a=menu();
            String hint="确认";
            if(page==Page.HOME) {
                Date now=new Date();
                c.drawColor(0xff141830);
                if(wall!=null)c.drawBitmap(wall,0,0,null);
                text(c,"K21",19,32,21,Color.WHITE,true);
                int battery=power==null?-1:power.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
                if(battery>=0 && battery<=100) centered(c,battery+"%",428,32,21);
                centered(c,clock.format(now),240,127,86);
                centered(c,date.format(now),240,169,27);
                for(int i=0;i<6;i++){
                    int x=30+i%3*146,y=282+i/3*140;
                    box(c,x,y,128,134,i==selected?0x70424965:0x3e0c102b,19);
                    if(i==selected){
                        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(3);
                        box(c,x,y,128,134,Color.WHITE,19);
                        p.setStyle(Paint.Style.FILL);
                    }
                    if(icons[i]!=null)c.drawBitmap(icons[i],x+24,y+10,null);
                    else centered(c,"0"+(i+1),x+64,y+68,35);
                    centered(c,a[i],x+64,y+121,27);
                }
                box(c,22,577,436,2,0x66ffffff,1);
                centered(c,"选择",55,620,26);
                centered(c,"打开",240,620,26);
                centered(c,"返回",425,620,26);
                c.restore();
                return;
            } else if(page==Page.GAME) {
                text(c,"贪吃蛇    /    "+snake.score(),30,59,33,ink,true);
                box(c,32,94,416,416,light,12);
                for(int i=-1;i<snake.size();i++){
                    int b=i<0?snake.food():snake.cell(i);
                    if(b>=0) box(c,41+b%16*25,103+b/16*25,23,23,i<0?orange:i==0?ink:muted,i<0?12:5);
                }
                text(c,snake.ended()?"本局结束":snake.paused()?"已暂停":"方向键或 2 / 4 / 6 / 8",34,555,26,muted,false);
                hint=snake.ended()?"重开":snake.paused()?"继续":"暂停";
            } else if(page==Page.WATCH) {
                long t=watchTime();
                text(c,"秒表",26,80,48,ink,true);
                text(c,String.format(Locale.ROOT,"%02d:%02d.%d",t/60000,t/1000%60,t/100%10),25,322,80,ink,true);
                text(c,"按 0 或轻触此处清零",28,435,29,muted,false);
                hint=running?"暂停":"开始";
            } else if(page==Page.KEYS) {
                text(c,"按键测试",25,80,48,ink,true);
                box(c,377,26,72,72,held.isEmpty()?light:ink,3);
                text(c,"按下次数   "+presses,26,143,32,ink,false);
                text(c,"同时按住   "+held.size(),26,199,32,ink,false);
                text(c,"事件到应用   "+deliveryMs+" ms",26,253,27,muted,false);
                text(c,lastKey,26,322,29,orange,true);
                int n=0;
                for(int k:held) {
                    text(c,keyCodeToString(k).replace("KEYCODE_",""),26,380+35*n,24,muted,false);
                    if(++n==5)break;
                }
                hint="按键 / 扫描码";
            } else {
                text(c,page==Page.GAMES?"游戏":page==Page.TOOLS?"工具":page==Page.APPS?"应用":"设置",22,74,48,ink,true);
                if(a.length==0) text(c,"暂无可显示的应用",25,200,30,muted,false);
                for(int i=offset();i<Math.min(a.length,offset()+5);i++){
                    int y=116+90*(i-offset());
                    box(c,18,y,444,81,selected==i?ink:light,16);
                    text(c,""+(i+1),35,y+52,23,selected==i?orange:muted,true);
                    c.save(); c.clipRect(90,y,450,y+81);
                    text(c,a[i],90,y+52,29,selected==i?Color.WHITE:ink,true); c.restore();
                }
            }
            box(c,22,577,436,2,0xffcdd4ca,1);
            text(c,hint,24,620,26,ink,true);
            text(c,page==Page.HOME?"主页":"返回",396,620,26,ink,true);
            c.restore();
        }
        @Override public boolean performClick() { super.performClick(); return true; }
        @Override public boolean onTouchEvent(MotionEvent e) {
            if(e.getAction()==MotionEvent.ACTION_DOWN) downY=e.getY()/sy;
            if(e.getAction()!=MotionEvent.ACTION_UP) return true;
            performClick();
            float x=e.getX()/sx, y=e.getY()/sy;
            if(page==Page.APPS && Math.abs(y-downY)>45 && names.length>0) {
                selected=Math.max(0, Math.min(names.length-1,selected+(y<downY?5:-5)));
                invalidate();
            } else if(y>=577) { if(x>320) onBackPressed(); else choose(); }
            else if(page==Page.GAME) {
                float dx=x-240,dy=y-302;
                if(Math.abs(dx)+Math.abs(dy)<62) choose();
                else direction(Math.abs(dx)>Math.abs(dy)?(dx<0?3:1):(dy<0?0:2));
            } else if(page==Page.WATCH) {
                if(y>=385) { elapsed=0; since=SystemClock.elapsedRealtime(); invalidate(); }
                else choose();
            } else if(page==Page.HOME && x>=21 && x<459 && y>=280 && y<560) {
                selected=(int)((y-280)/140)*3+(int)((x-21)/146); choose();
            } else if(page!=Page.HOME && y>=116 && y<566) {
                int index=offset()+(int)((y-116)/90);
                if(index<menu().length) { selected=index; choose(); }
            }
            return true;
        }
    }
}
