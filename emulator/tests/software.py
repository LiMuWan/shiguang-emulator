"""Isolated library, offline Symbian adapter, and the real phone menu in Chromium."""
import io
import shutil
import struct
import sys
import tempfile
import time
import wave
import zipfile
from pathlib import Path
from unittest.mock import patch

from smoke import ROOT, endpoint
from playwright.sync_api import sync_playwright
from symbian import engine
from server import Host
from packages import manage

def check_files(folder):
    host=Host(folder)
    lib=host.lib
    def add(path):
        copy=folder/'incoming'/path.name
        shutil.copyfile(path,copy)
        return lib.add(copy,path.name)[0]

    def fails(fn,message):
        try:fn()
        except (ValueError,RuntimeError) as exc:
            assert message in str(exc),str(exc)
        else:raise AssertionError(message)
    card=folder/'card.zip'
    with zipfile.ZipFile(card,'w') as archive:
        for ext in ['app','aif']:archive.writestr('System/Apps/Sample/Sample.'+ext,b'fixture')
    z=add(card)
    filtered=folder/'ordinary.zip'
    with zipfile.ZipFile(filtered,'w') as archive:archive.writestr('readme.txt',b'hello')
    fails(lambda:add(filtered),'System/Apps')
    ng=folder/'demo.n-gage'
    ng.write_bytes(b'fixture'+b'\0'*1500)
    n=add(ng)
    bad=folder/'wrong.sisx'
    bad.write_bytes(b'<html>'+b'.'*100)
    fails(lambda:add(bad),'无法识别')
    modern=folder/'fixture.sisx'
    modern.write_bytes(struct.pack('<6I',0x10201A7A,0,0xEE012345,0,12,128)+bytes(128))
    i=add(modern)
    root=ROOT.parent/'塞班实测'
    optional=[f for f in root.rglob('*') if f.suffix.lower() in ('.sis','.sisx')]
    for path in optional:
        j=add(path)
        print('Inspected',path.name,lib.find(j)[0]['hint'])
        fails(lambda:manage(lib,dict(action='install',id=j,confirm=True)),'固件')
    fails(lambda:host.update('/start',{'id':i}),'塞班')
    fails(lambda:manage(lib,dict(action='install',id=i)),'确认')
    fails(lambda:manage(lib,dict(action='install',id=z,confirm=True)),'挂载')
    fails(lambda:manage(lib,dict(action='card',id=i,confirm=True)),'只允许')
    fails(lambda:manage(lib,dict(action='card',id=z,confirm=True)),'固件')
    assert not any(g.get('symState') for g in lib.items())
    app={'uid':'0xEE111111','name':'Test app'}
    with patch.object(engine,'install',return_value=dict(state='installed',added=[app],apps=[app])) as installer:
        r=manage(lib,dict(action='install',id=i,confirm=True))
        installer.assert_called_once_with(lib.find(i)[1],'sisx')
        assert next(g for g in r['games'] if g['id']==i)['symUid']==app['uid']
    with patch.object(engine,'install',return_value=dict(state='staged',uid=engine.GAMES_UID,added=[])):
        manage(lib,dict(action='install',id=n,confirm=True))
        assert lib.state['history'][n]['symState']=='staged'
    with patch.object(engine,'list_apps',return_value=[app]),patch.object(engine,'launch',return_value={'pid':1}) as launch:
        fails(lambda:manage(lib,dict(action='launch',id=i,uid='0xEE012345')),'找不到')
        manage(lib,dict(action='launch',id=i,uid=app['uid']))
        launch.assert_called_once_with(app['uid'])
    with patch.object(engine,'launch_card',return_value={'pid':2}) as mount:
        manage(lib,dict(action='card',id=z,confirm=True))
        mount.assert_called_once_with(lib.find(z)[1])
    lib.find(i)[1].write_bytes(b'changed')
    fails(lambda:manage(lib,dict(action='install',id=i,confirm=True)),'已更改')
    print('PASS package actions, confirmations, changed files, unconfigured engine and simulated guest')
    return modern,ng,card

def check_menu(path,samples):
    errors=[]
    with endpoint(path,None) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
        p=browser.new_page(viewport={'width':1280,'height':780})
        p.set_default_timeout(6000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.add_init_script("""window.audioLog=[];
          for (const k of ['play','playing','pause','ended']) {
            const OldAudio = window.Audio;
            window.Audio=class extends OldAudio {
              constructor(){ super(); this.addEventListener(k,()=>audioLog.push(k)) }
            };
          }""")
        p.goto(url)
        def until(exp):
            deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                if p.evaluate('!!('+exp+')'):return
                p.wait_for_timeout(50)
            raise AssertionError((exp,errors,p.locator('#content').text_content()))
        def click(css):p.locator(css).click()
        def press(key):p.keyboard.press(key)
        def select(id):
            click('#modelPicker')
            click('[data-device="'+id+'"]')
        select('n95')
        click('#host [data-hardware=MENU]')
        until("view==='apps'")
        press('6')
        until("active?.game.id==='calc'")
        for key in ['2','ArrowUp','3','Enter','e']:press(key)
        until("!active&&!busy")
        for num,name in [('7','calendar'),('8','watch')]:
            press('0')
            press(num)
            until("active?.game.id==='"+name+"'")
            for key in ['Enter','q','e']:press(key)
            until("!active&&!busy")
        click('[data-app=qq]')
        assert p.locator('a.external').get_attribute('href')=='https://im.qq.com/download/'
        click('#dismiss')
        click('[data-app=ngage]')
        p.get_by_text('缺少设备固件',exact=True).wait_for()
        assert '一代卡带' in p.locator('#content').inner_text()
        click('#dismiss')
        p.set_input_files('#files',[str(f) for f in samples])
        until("state.games.filter(isSymbian).length===3")
        p.locator('#filters button').last.click()
        assert p.locator('.entry').count()==3
        p.locator('.entry .row').first.click()
        p.get_by_text('缺少设备固件',exact=True).wait_for()
        assert '安装到设备' not in p.locator('#actions').text_content()
        click('#dismiss')
        select('n96')
        click('#host [data-hardware=PLAYER]')
        until("active?.game.id==='music'")
        assert p.locator('#library').is_hidden()
        audio=io.BytesIO()
        with wave.open(audio,'wb') as wavefile:
            wavefile.setparams((1,2,8000,0,'NONE',''))
            wavefile.writeframes(bytes(160000))
        p.set_input_files('#tracks',[dict(name=n+'.wav',mimeType='audio/wav',buffer=audio.getvalue()) for n in ['silent1','silent2']])
        until("audioLog.includes('playing')")
        press('5')
        until("audioLog.includes('pause')")
        click('#host [data-hardware=NEXT]')
        until("audioLog.filter(v=>v==='playing').length>=2")
        click('#host [data-hardware=PREV]')
        until("audioLog.filter(v=>v==='playing').length>=3")
        click('#host [data-hardware=STOP]')
        until("audioLog.at(-1)==='pause'")
        press('Escape')
        until("!active&&!busy&&!document.querySelector('#tracks')")
        browser.close()
        assert not errors,errors
        print('PASS menu, utilities, QQ destination, Symbian import, local audio playback, pause, next, close')

if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='sg-apps-') as tmp:
        folder=Path(tmp)
        with patch.object(engine,'ROOT',folder/'mock'),patch.object(engine,'_CHILD',None):
            for filename in [engine.EXE,'Qt6Core.dll','qt/plugins/platforms/qwindows.dll']:
                file=engine.ROOT/filename
                file.parent.mkdir(exist_ok=True,parents=True)
                file.touch()
            check_menu(folder/'browser',check_files(folder/'packages-test'))
