"""Playwright tests for play-only layout, press travel, input release and sound."""
from pathlib import Path
import argparse,tempfile
from playwright.sync_api import sync_playwright
from smoke import endpoint

def check(browser,url):
    tab=browser.new_page(viewport={'width':1280,'height':760},has_touch=True)
    errors=[]
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.add_init_script("""
      window.impulses=[];window.vibrations=[];
      const play=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(...args){
        impulses.push(Math.max(...this.buffer.getChannelData(0).map(Math.abs)));
        return play.apply(this,args)
      };
      Object.defineProperty(navigator,'vibrate',{value:ms=>{vibrations.push(ms);return true}});
    """)
    tab.set_default_timeout(15000)
    tab.goto(url)
    tab.locator('#host [data-key="5"]').wait_for(state='attached')
    def layout(inside=True):
        for el in ['header','#devices','#library','#controls']:
            assert tab.locator(el).is_hidden()==inside,el
        if inside:
            handset=tab.locator('#host .k21-handset').bounding_box()
            assert abs(2*handset['x']+handset['width']-tab.viewport_size['width'])<2
            assert 0<=handset['y'] and handset['y']+handset['height']<=tab.viewport_size['height']
            assert tab.evaluate('document.body.scrollHeight<=innerHeight+1')
    def key(k):
        return tab.locator('#host [data-key="'+k+'"]')
    def face(k):
        return tab.locator('#host [data-cap="'+k+'"] .k21-face').evaluate('e=>getComputedStyle(e).transform')
    def start():
        tab.locator('[data-id="snake"] .row').click()
        tab.locator('#screen canvas').wait_for()
        layout()
    picker=tab.locator('#modelPicker')
    query=tab.locator('#modelQuery')
    assert tab.locator('#pin').is_hidden()
    picker.click()
    assert tab.locator('[data-device]:visible').count()==5
    for text,expected in [('诺基亚',3),('n 95',1),('NOKIA N96',1),('诺基亚Ｎ９５',1),('240×320',4),
                          ('三星D900',1),('双向滑盖',2),('Motorola',1),('无匹配',0)]:
        query.fill(text)
        assert tab.locator('[data-device]:visible').count()==expected,text
    assert tab.locator('#modelEmpty').is_visible()
    tab.keyboard.press('Escape')
    assert tab.locator('#modelPopup').is_hidden()
    picker.click()
    query.fill('双向')
    tab.keyboard.press('ArrowDown')
    with tab.expect_response(lambda res:res.url.endswith('/preferences')):
        tab.keyboard.press('Enter')
    assert tab.evaluate('model==="n96"&&!active&&view==="home"&&held.size===0')
    tab.reload()
    tab.locator('#host [data-model=n96]').wait_for()
    for width,height in [(390,844),(844,390),(320,568),(1280,760)]:
        tab.set_viewport_size({'width':width,'height':height})
        picker.click()
        query.fill('三星')
        box=tab.locator('[data-device=samsung]').bounding_box()
        assert 0<=box['x'] and box['x']+box['width']<=width and box['y']+box['height']<=height,box
        tab.keyboard.press('Escape')
    print('PASS device search, keyboard selection, persistence, empty + small viewports')
    for device in ['nokia','n95','n96','samsung','moto']:
        picker.click()
        tab.locator('[data-device='+device+']').click()
        tab.wait_for_timeout(490)
        start()
        original=key('5').bounding_box()
        lcd=tab.locator('#screen').bounding_box()
        key('5').hover()
        tab.mouse.down()
        tab.keyboard.down('ArrowUp')
        tab.wait_for_timeout(110)
        assert tab.evaluate("active.arcade.paused && held.size===2")
        assert face('5')!='none' and face('U')!='none' and face('6')=='none'
        assert tab.locator('#host .held').count()==2
        assert original==key('5').bounding_box() and lcd==tab.locator('#screen').bounding_box()
        tab.mouse.move(1,1)
        tab.mouse.up()
        tab.keyboard.up('ArrowUp')
        assert tab.evaluate('held.size===0')
        tab.wait_for_timeout(240)
        assert face('5')=='none' and face('U')=='none'
        tab.keyboard.down('ArrowLeft')
        tab.keyboard.down('a')
        tab.keyboard.up('ArrowLeft')
        assert tab.evaluate('held.size===1 && active.arcade.keys.has("L")')
        tab.evaluate("window.dispatchEvent(new Event('blur'))")
        assert tab.evaluate('held.size===0 && !active.arcade.keys.size')
        tab.keyboard.up('a')
        # Game edges are never delayed to match a visual transition.
        assert tab.evaluate("""()=>{
          press('test','6'); lift('test');
          return !held.size && !active.arcade.keys.has('6') && !!document.querySelector('#host .held')
        }""")
        tab.wait_for_timeout(250)
        assert tab.locator('#host .held').count()==0
        tab.mouse.dblclick(25,48)
        layout(False)
        tab.keyboard.press('h')
        layout()
        assert tab.evaluate('active.arcade.paused')
        key('END').click()
        tab.locator('#library').wait_for()
        layout(False)
        print('PASS',device,'travel, rebound, chord, lost focus, quick tap, tools and red key')
    assert tab.evaluate('impulses.length>=12 && impulses.every(x=>x>.005 && x<=1)')
    tab.keyboard.press('m')
    count=tab.evaluate('impulses.length')
    key('OK').tap()
    assert tab.evaluate('impulses.length')==count
    assert tab.evaluate('vibrations.at(-1)===15')
    tab.keyboard.press('m')
    assert tab.evaluate('impulses.length')>count
    tab.emulate_media(reduced_motion='reduce')
    tab.set_viewport_size({'width':390,'height':844})
    start()
    tab.keyboard.down('ArrowDown')
    assert face('D')=='none'
    assert tab.locator('#host [data-cap=D] .k21-pocket').evaluate("e=>getComputedStyle(e).opacity")== '1'
    tab.keyboard.up('ArrowDown')
    for width,height in [(844,390),(320,568),(1366,768),(1920,1080)]:
        tab.set_viewport_size({'width':width,'height':height})
        layout()
    tab.keyboard.press('Escape')
    tab.locator('#library').wait_for()
    assert not errors,errors
    tab.close()
    print('PASS sound on/off, touch vibration request, reduced motion and small screens')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--exe',type=Path)
    with tempfile.TemporaryDirectory() as folder,endpoint(Path(folder),parser.parse_args().exe) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,chromium_sandbox=True)
        try:check(browser,url)
        finally:browser.close()
