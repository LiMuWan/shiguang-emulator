"""Regression on actual screens & games. Uses isolated save data. Never installs to Android."""
import argparse,contextlib,os,sys,time,subprocess,tempfile,threading,zipfile,zlib,struct
from pathlib import Path
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from server import Host,LocalServer
from droid import check
import shutil

@contextlib.contextmanager
def endpoint(data,exe):
    if exe:
        address=data/'url.txt'
        proc=subprocess.Popen([str(exe.resolve()),'--server','--data',str(data)],
                              env=dict(os.environ,SHIGUANG_URL=str(address)),
                              creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for i in range(200):
                if address.exists() and address.stat().st_size:break
                assert proc.poll() is None,'executable stopped'
                time.sleep(.1)
            yield address.read_text()
        finally:
            if proc.poll() is None:subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
            proc.wait(timeout=6)
    else:
        host=Host(data)
        with LocalServer(host) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:yield 'http://'+server.address+'/'
            finally:server.shutdown();host.stop()

def check_app(page,work,capture,mock):
    page.set_default_timeout(9500)
    def state(exp):
        for count in range(170):
            if page.evaluate('!!('+exp+')'):return
            page.wait_for_timeout(55)
        raise AssertionError(exp)
    def click(selector):page.locator(selector).click()
    def select_device(device):
        click('#modelPicker')
        click('[data-device="'+device+'"]')
        assert page.locator('#host .k21-handset').get_attribute('data-model')==device
    def phone_only():
        assert all(page.locator(sel).is_hidden() for sel in ['header','#devices','#library','#controls'])
        assert page.locator('#host .k21-handset').is_visible()
    def run(name):
        click('.entry[data-id="'+name+'"] .row')
        state("active?.live && active.game.id==='"+name+"'")
        phone_only()
    def quit():
        page.keyboard.press("Escape")
        state("!active && !busy")
        assert page.locator('#library').is_visible() and page.locator('#controls').is_visible()
    def shot():
        return Image.open(BytesIO(page.locator('#screen').screenshot())).convert('RGB')
    def pixel(img,x,y):
        return img.getpixel((int(img.width*x/240),int(img.height*y/320)))
    def image_ready():
        state("document.querySelector('#stream')?.width>1 && active?.live")
        page.wait_for_timeout(170)
    def capture_screen(name):
        if capture:page.screenshot(path=ROOT/name)
    state('state.games.length===7')
    assert page.evaluate("state.mrp && state.jar"),'Prepare local Java ME and vmrp first.'
    page.wait_for_timeout(230)
    capture_screen('preview.png')
    assert page.locator('#host [data-key]').count()==21
    for device in ['n95','n96','samsung','moto','nokia']:
        select_device(device)
        assert page.locator('#host [data-key]').count()==21
        page.wait_for_timeout(550)
    click('#host [data-key=OK]')
    state('view==="games"')
    page.keyboard.press('Enter')
    state('active?.live && active.game.id==="neon"')
    phone_only()
    page.keyboard.press('ArrowRight');page.keyboard.press('5');quit()
    run('snake');page.keyboard.press('Enter')
    state("active.arcade.paused");quit()
    print('OK / skins, hardware buttons, desktop, arcade')
    run('lights')
    before=shot();assert pixel(before,20,55)[0]<100
    page.keyboard.press('1');click('#host [data-key="5"]')
    page.keyboard.press('z');state('zoom');page.keyboard.press('8')
    page.wait_for_timeout(190);after=shot()
    for x in (22,94,168):
        for y in (55,125,195):assert pixel(after,x,y)[0]>200,(x,y,pixel(after,x,y))
    assert pixel(after,16,260)[1]>200
    page.keyboard.press('z');state('!zoom')
    guest=page.frame_locator('#screen iframe').locator('body')
    guest.evaluate("()=>{FS.mkdir('/mythroad/demo');FS.writeFile('/mythroad/demo/a.dat',new Uint8Array([7,14,99]))}")
    quit();run('lights')
    assert guest.evaluate("()=>Array.from(FS.readFile('/mythroad/demo/a.dat'))")==[7,14,99]
    page.keyboard.press('h')
    assert guest.evaluate("()=>Array.from(FS.readFile('/mythroad/demo/a.dat'))")==[7,14,99]
    click('#modelPicker')
    click('[data-device=samsung]')
    click('#actions .primary')
    state('active?.live && model==="samsung"')
    phone_only()
    page.wait_for_timeout(800);capture_screen('samsung.png')
    quit();run('mtest')
    for k in ['ArrowUp','ArrowRight','5']:page.keyboard.down(k)
    page.wait_for_timeout(170)
    img=shot()
    for x,y in ((91,42),(168,80),(92,189)):assert pixel(img,x,y)[1]>200,(x,y,pixel(img,x,y))
    for k in ['ArrowUp','ArrowRight','5']:page.keyboard.up(k)
    page.keyboard.press('e');page.wait_for_timeout(250)
    print('MRP exit by RS:',page.evaluate('!active'))
    if page.evaluate("!!active"):quit()
    print('OK / live MRP, solved grid after zoom, independent file, restart, chord')
    select_device('moto');page.wait_for_timeout(650)
    run('jlights');image_ready()
    assert page.locator('#stream').evaluate('img=>img.width')==176
    page.keyboard.press('1');page.keyboard.press('5');page.keyboard.press('8')
    page.wait_for_timeout(380);win=shot()
    assert pixel(win,38,84)[0]>200
    capture_screen('moto.png');quit();run('jlights');image_ready()
    assert pixel(shot(),38,84)[0]>200
    page.keyboard.press('Enter');page.wait_for_timeout(260)
    assert shot().tobytes()!=win.tobytes()
    quit()
    click('.entry[data-id="jtest"] .more');page.get_by_text('屏幕尺寸',exact=True).click()
    page.locator('select.resolution').select_option('128x160');click('#actions .primary')
    state("byId('jtest').size==='128x160'")
    run('jtest');image_ready()
    assert page.locator('#stream').evaluate('img=>img.width')==128
    quit()
    print('OK / live Java, RMS reopen, alternate resolution')
    select_device('nokia')
    cartridge=bytearray((ROOT/'games/NineLights.mrp').read_bytes())
    cartridge[28:34]=b'Tester';cartridge[84:88]=b'\0'*4
    struct.pack_into('<I',cartridge,84,zlib.crc32(cartridge))
    cart=work/'测试一.mrp';cart.write_bytes(cartridge)
    jar=work/'测试二.jar';shutil.copyfile(ROOT/'java/demo/NineLights.jar',jar)
    with zipfile.ZipFile(jar,'a') as z:z.writestr('readme.txt',b'original K21 import test')
    # A manifest-only APK test fixture checks inspection only. It is never launched.
    app=work/'测试三.apk'
    with zipfile.ZipFile(ROOT/'games/K21-debug.apk') as z:
        app.write_bytes(check._apk(z.read('AndroidManifest.xml')).getvalue())
    page.set_input_files('#files',[cart,jar,app,cart,ROOT/'games/K21-debug.apk'])
    state("state.games.length===10 && document.querySelector('#toast').textContent.includes('已有 2')")
    assert page.evaluate("state.games.slice(0,3).map(g=>g.kind)")==['apk','jar','mrp']
    uid=page.evaluate('state.games[2].id')
    run(uid);quit()
    click('#games .entry:nth-child(2) .row');click('#actions .primary')
    image_ready();quit()
    click('#games .entry:first-child .more');page.get_by_text('加入收藏',exact=True).click()
    state('state.games[0].favorite')
    page.reload();state('state.games.length===10 && state.games[0].favorite')
    click('#favorites');assert page.locator('#games .entry').count()==1
    click('#games .more');page.get_by_text('移出库',exact=True).click();click('#actions .danger')
    state("state.games.length===9");assert app.is_file()
    click('#favorites');click('#searchBtn');page.fill('#search','像素')
    assert page.locator('#games .entry').count()==1
    click('#searchBtn')
    bad=work/'bad.jar';bad.write_bytes(b'non-jar')
    page.set_input_files('#files',bad)
    page.locator('#modal[open]').wait_for()
    assert 'bad.jar' in page.locator('#content').inner_text()
    click('#dismiss')
    print('OK / imports MRP, Java, APK, duplicates, favorites, search, delete, invalid JAR')
    click('[data-id=k21] .row')
    page.locator('#modal[open]').wait_for()
    if mock:
        assert page.locator('#caption').inner_text()=='安装到安卓虚拟设备'
        assert not mock.bridge.uploaded
        click('#actions .primary');image_ready()
        assert mock.bridge.uploaded==(ROOT/'games/K21-debug.apk').read_bytes()
        phone_only()
        page.keyboard.press('h')
        click('[data-id=k21] .more');page.get_by_text('触屏映射',exact=True).click()
        click('.diagram img');click('#actions .primary')
        state("!!byId('k21').keys?.OK")
        page.keyboard.press('Enter');page.keyboard.press('ArrowLeft')
        mock.wait_for(lambda:any("input tap " in x for x in mock.bridge.commands))
        mock.wait_for(lambda:any("keyevent 21" in x for x in mock.bridge.commands))
        quit()
        assert not mock.bridge.bad,mock.bridge.bad
        print('OK / simulated ADB, approval, PNG, remap, key and exit')
    else:
        print('APK detection only:',page.locator('#caption').inner_text())
        click('#dismiss')
    assert not page.evaluate('!!active')
    page.close()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--exe',type=Path)
    parser.add_argument('--capture',action='store_true')
    args=parser.parse_args()
    errors=[]
    with tempfile.TemporaryDirectory() as temp,contextlib.ExitStack() as stack:
        mock=None
        if not args.exe:
            mock=check.BridgeTests()
            stack.callback(mock.doCleanups)
            mock.setUp()
        work=Path(temp)
        with endpoint(work,args.exe) as url,sync_playwright() as pw:
            browser=pw.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
            page=browser.new_page(viewport={'width':1380,'height':900})
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('console',lambda m:print(m.type,m.text[:135]) if m.type=='error' else None)
            page.goto(url)
            try:check_app(page,work,args.capture,mock)
            except Exception:
                if not page.is_closed():
                    print(page.locator('body').inner_text()[-350:],errors)
                    page.screenshot(path=Path(tempfile.gettempdir())/'sg-error.png')
                raise
            finally:browser.close()
    assert not errors,errors
    print('All browser checks passed.')
if __name__=='__main__':main()
