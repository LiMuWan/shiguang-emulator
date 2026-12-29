"""K21 offline browser smoke tests. Run python verify.py [--capture]."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent

def show_models(page):
    """Compose three states from the prototype for a printable concept view."""
    page.set_viewport_size(dict(width=1536, height=1060))
    page.evaluate("""() => {
      window.removeEventListener('resize',resize);
      const model=(finishName,sideName)=>{
          const live=$('#phone');
          const copy=live.cloneNode(true);
          copy.dataset.side=sideName;copy.dataset.finish=finishName;
          copy.style.cssText='position:relative;left:auto;top:auto;transform:scale(.604);';
          copy.querySelectorAll('canvas').forEach(c=>c.getContext('2d').drawImage(live.querySelector('#'+c.id),0,0));
          const slot=document.createElement('div');slot.style.cssText='width:326px;height:840px';slot.append(copy);
          return slot;
      };
      const logo=$('.brand').cloneNode(true);
      logo.querySelector('b').textContent='K21　·　外观提案';
      const rear=model('graphite','back');
      const front=model('cream','front');
      enter('games');enter('snake');
      game.body=[[12,6],[11,6],[10,6],[9,6],[8,6],[7,6],[7,7],[7,8],[7,9],[7,10],[7,11],[6,11],[5,11],[4,11]];
      game.food=[14,6];game.phase='play';drawSnake();
      const play=model('mint','front');
      game=null;
      document.body.innerHTML='<div id="product"></div>';
      const root=$('#product');
      root.style.cssText='height:1060px;width:1536px;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:100px 840px 120px;justify-items:center;align-items:center;padding:0 86px';
      const header=document.createElement('div');
      header.className='row';header.style.cssText='grid-column:1/-1;width:100%;align-self:center';
      header.append(logo);
      header.insertAdjacentHTML('beforeend','<span style="font-size:17px;letter-spacing:.04em;color:#575a52">2.8 英寸级　/　480 × 640　/　21 枚独立按键</span>');
      root.append(header,rear,front,play);
      for(const s of ['石墨黑　·　背面','米白　·　桌面','雾松绿　·　贪吃蛇']){
          const text=document.createElement('span');
          text.textContent=s;text.style.cssText='font-size:18px;letter-spacing:.06em;color:#4b504a';
          root.append(text);
      }
    }""")
    page.screenshot(path=ROOT/'K21-models.png')

def check(browser, capture):
    page = browser.new_page(viewport=dict(width=1440, height=932), reduced_motion="reduce")
    page.set_default_timeout(4000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("http:", "https:")) else None)
    page.goto((ROOT/"index.html").as_uri())
    key = page.keyboard.press
    click, js = page.click, page.evaluate
    def expect(name):
        actual = js("route")
        assert actual == name, (name, actual)
        assert js("$('#ui').scrollHeight <= 641"), f"{name} extends beyond the screen"
        assert not errors, errors
    def check_alignment():
        # Verify each click falls on its own switch at the specified board location.
        hits = js("""() => {
          const b=$('#mount').getBoundingClientRect();
          return keys.map(([k,l,x,y])=>[k,document.elementFromPoint(
            b.x+x*b.width/540,b.y+y*b.height/1390)?.closest('button')?.dataset.key])
        }""")
        assert len(hits) == 21
        assert all(k==v for k,v in hits), hits
    expect("home")
    check_alignment()
    assert js("document.documentElement.scrollWidth===innerWidth")
    if capture:
        page.screenshot(path=ROOT/"K21.png", full_page=True)
    click('[data-key="ok"]')
    expect("games")
    for n, name in enumerate(("mrp","j2me","bubble"),2):
        key(str(n))
        expect(name)
        key("Escape")
        expect("games")
    key("1")
    expect("snake")
    assert js("game.phase==='ready'")
    key("Enter")
    page.wait_for_function("game?.body.length===5")
    key("5")
    assert js("game.phase==='pause' && best===10")
    key("Enter")
    key("ArrowUp")
    page.wait_for_function("game?.dir===0")
    key("4")
    page.wait_for_function("game?.dir===3")
    page.wait_for_function("game?.phase==='over'",timeout=6000)
    key("Enter")
    assert js("game.phase==='play' && game.body.length===4")
    key("Escape")
    expect("games")
    assert js("game===null")
    key("End")
    expect("home")
    click("#launch")
    expect("snake")
    click("#overlay")
    assert js("game.phase==='play'")
    click('[data-side="back"][aria-pressed]')
    assert js("game.phase==='pause'")
    key("Enter")
    assert js("$('#phone').dataset.side==='front'")
    key("End")
    key("1")
    expect("dial")
    for k in "00001234567":
        click(f'[data-key="{k}"]')
    assert js("digits==='00001234567'")
    key("c")
    assert "未拨出" in page.locator("#ui").inner_text()
    key("Escape")
    assert js("digits==='1380000123'")
    key("q")
    assert js("digits===''")
    key("End")
    key("3")
    expect("camera")
    key("Enter")
    assert js("snapshot")
    key("End")
    key("4")
    expect("tools")
    key("1")
    expect("watch")
    key("Enter")
    page.wait_for_timeout(250)
    key("Enter")
    assert js("elapsed > 100")
    key("0")
    assert js("elapsed===0")
    key("Escape")
    key("2")
    expect("test")
    click("#clear")
    for k in ("ArrowLeft","ArrowUp","5","q"):
        page.keyboard.down(k)
    assert js("pressCount===4 && peak===4 && active.size===4")
    assert page.locator(".pressed").count()==4
    page.keyboard.down("5")
    assert js("pressCount===4"), "automatic keyboard repeats must be filtered"
    for k in ("ArrowLeft","ArrowUp","5","q"):
        page.keyboard.up(k)
    assert js("active.size===0")
    key("Escape")
    expect("tools")
    key("3")
    expect("calendar")
    key("ArrowRight")
    key("End")
    key("5")
    expect("apps")
    key("3")
    expect("about")
    key("End")
    key("6")
    expect("settings")
    for n, name in enumerate(("wifi","bt"),1):
        key(str(n))
        expect(name)
        key("Escape")
    key("3")
    key("4")
    assert js("sound && brightness===1")
    click("#reset")
    expect("home")
    assert js("!sound && !brightness && peak===0")
    key("Escape")
    expect("lock")
    key("Enter")
    expect("home")
    for w,h in ((1366,768),(1024,768),(855,950),(760,1000),(390,844),(320,640)):
        page.set_viewport_size(dict(width=w,height=h))
        page.wait_for_timeout(70)
        assert js("document.documentElement.scrollWidth===innerWidth"), (w,h)
        check_alignment()
    for finish in ["graphite","mint","cream"]:
        click(f'button[data-finish="{finish}"]')
        assert js("$('#phone').dataset.finish") == finish
    for view in ["back","base","front"]:
        click(f'button[data-side="{view}"]')
        assert js("$('#phone').dataset.side") == view
    if capture:
        show_models(page)
    assert not errors, errors
    print("OK: offline routes, phone controls, 21 switch hit targets, 7 viewports, key chords, Snake, 3 finishes and 3 views.")
    page.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture",action="store_true",help="Save K21.png and K21-models.png")
    parser.add_argument("--channel",default="chrome",help="Chrome, msedge or chromium")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser=p.chromium.launch(channel=args.channel, headless=True)
        try:
            check(browser, args.capture)
        finally:
            browser.close()
