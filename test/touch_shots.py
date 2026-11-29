# Touch-mode checks + screenshots: phone-over-Moonlight sized window (1920x1080 at 150%).
import sys, pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
out = pathlib.Path(sys.argv[1]); out.mkdir(exist_ok=True)
url = (root / 'renderer' / 'index.html').as_uri()
errors, checks = [], []
def check(name, cond): checks.append((name, bool(cond)))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files'])
    # 1) auto mode: first real touch switches the layout and is swallowed
    ctx = b.new_context(viewport={'width': 1920, 'height': 1080}, has_touch=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(url); pg.wait_for_timeout(700)
    check('starts in normal mode', not pg.evaluate("document.body.classList.contains('touch')"))
    pg.touchscreen.tap(960, 600); pg.wait_for_timeout(300)
    check('auto: touch turns touch mode on', pg.evaluate("document.body.classList.contains('touch')"))
    check('auto: the switching tap did not open a details sheet', not pg.evaluate("document.querySelector('#detail').classList.contains('on')"))
    ctx.close()
    # 2) launched with --touch
    ctx = b.new_context(viewport={'width': 1280, 'height': 720}, has_touch=True)  # what 1920x1080 at 150% lays out as
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    pg.goto(url + '?touch'); pg.wait_for_timeout(700)
    pg.evaluate("document.body.style.zoom=''")  # viewport already models the zoom
    check('--touch flag starts in touch mode', pg.evaluate("document.body.classList.contains('touch')"))
    check('sidebar has Exit touch button', pg.evaluate("!!document.querySelector('[data-act=touch]') && document.querySelector('[data-act=touch]').textContent.includes('Exit')"))
    pg.screenshot(path=str(out / 't1-home.png'))
    # mouse-style drag (older Moonlight sends taps as clicks) scrolls a row and doesn't open a card
    pg.evaluate("window.__row = [...document.querySelectorAll('.row')].find(r => r.scrollWidth > r.clientWidth + 50); __row.scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    row = pg.evaluate_handle("__row").as_element(); bb = row.bounding_box()
    y = bb['y'] + 80
    pg.mouse.move(bb['x'] + 700, y); pg.mouse.down(); 
    for i in range(1, 11): pg.mouse.move(bb['x'] + 700 - i * 40, y); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(500)
    check('mouse drag scrolls a row', pg.evaluate("__row.scrollLeft") > 100)
    check('drag did not open details', not pg.evaluate("document.querySelector('#detail').classList.contains('on')"))
    # tap a card -> details; swipe right closes
    pg.click('[data-v=movies]'); pg.wait_for_timeout(300); pg.screenshot(path=str(out / 't2-movies.png'))
    pg.click('.card >> nth=0'); pg.wait_for_timeout(400)
    check('tap opens details', pg.evaluate("document.querySelector('#detail').classList.contains('on')"))
    pg.screenshot(path=str(out / 't3-detail.png'))
    pg.mouse.move(300, 500); pg.mouse.down()
    for i in range(1, 11): pg.mouse.move(300 + i * 25, 505); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(300)
    check('swipe right closes details', not pg.evaluate("document.querySelector('#detail').classList.contains('on')"))
    # search opens the on-screen keyboard and types
    pg.click('#q'); pg.wait_for_timeout(200)
    check('tapping search opens OSK', pg.evaluate("document.querySelector('#osk').classList.contains('on')"))
    pg.screenshot(path=str(out / 't4-osk.png'))
    for ch in 'ma': pg.click(f'#oskRows [data-ch="{ch}"]')
    pg.wait_for_timeout(400)
    check('OSK types into search', pg.evaluate("document.querySelector('#q').value") == 'ma')
    pg.click('#oskRows [data-op=done]'); pg.wait_for_timeout(300)
    check('OSK closes', not pg.evaluate("document.querySelector('#osk').classList.contains('on')"))
    pg.screenshot(path=str(out / 't5-search.png'))
    pg.evaluate("document.querySelector('#q').value='';document.querySelector('#q').dispatchEvent(new Event('input'))"); pg.wait_for_timeout(300)
    # games: press and hold a tile opens the picture menu, and the tile doesn't open
    pg.click('[data-v=games]'); pg.wait_for_timeout(500); pg.screenshot(path=str(out / 't6-games.png'))
    t = pg.query_selector('[data-col]'); tb = t.bounding_box()
    pg.mouse.move(tb['x'] + 60, tb['y'] + 60); pg.mouse.down(); pg.wait_for_timeout(750); pg.mouse.up(); pg.wait_for_timeout(200)
    check('press and hold opens tile menu', pg.evaluate("document.querySelector('#tmenu').classList.contains('on')"))
    check('hold did not enter the collection', pg.evaluate("!document.querySelector('#gBack')"))
    pg.screenshot(path=str(out / 't7-tilemenu.png'))
    pg.mouse.click(1200, 680); pg.wait_for_timeout(200)
    check('tap outside closes tile menu', not pg.evaluate("document.querySelector('#tmenu').classList.contains('on')"))
    pg.click('[data-col] >> nth=0'); pg.wait_for_timeout(400)
    check('tap enters the collection', pg.evaluate("!!document.querySelector('#gBack')"))
    pg.click('[data-v=setup]'); pg.wait_for_timeout(300)
    pg.evaluate("[...document.querySelectorAll('.card2 h3')].find(h => h.textContent.startsWith('Touch')).scrollIntoView()"); pg.wait_for_timeout(200)
    pg.screenshot(path=str(out / 't8-setup.png'))
    check('sunshine command shown', '--touch' in pg.evaluate("document.querySelector('#sunCmd').value"))
    pg.click('[data-act=touch]'); pg.wait_for_timeout(300)
    check('Exit touch leaves touch mode', not pg.evaluate("document.body.classList.contains('touch')"))
    # built-in player touch controls
    pg2 = ctx.new_page(); pg2.on('pageerror', lambda e: errors.append(str(e)))
    pg2.goto((root / 'renderer' / 'player.html').as_uri() + '?touch=1&title=The%20Matrix&src=nothing.mp4'); pg2.wait_for_timeout(500)
    check('player shows touch controls', pg2.evaluate("getComputedStyle(document.getElementById('tc')).display") == 'flex')
    check('player native controls off', not pg2.evaluate("document.getElementById('v').controls"))
    pg2.screenshot(path=str(out / 't9-player.png'))
    b.close()
for n, ok in checks: print(('PASS ' if ok else 'FAIL ') + n)
print('errors:', errors)
