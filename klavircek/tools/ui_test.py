"""Plays the app by touch in headless Chromium and checks the lesson flow and that saved data survives.
Covers: "Find middle C" from the start screen to the end, wrong key (no step, one mistake, direction hint),
Silent Night hand move (shown one note early, hand moves), repeated note D D, the example phrase (does not move
the lesson, a key tap stops it), free play, Next after the end, progress after reload, English note names,
data saved by older versions (stars, log, sensitivity, rhythm, language), capital letters switch.
Usage: python3 ui_test.py   (CHROMIUM=/path/to/chrome to use an installed browser). Exit code 1 on a failure."""
import os, sys, json, pathlib
from playwright.sync_api import sync_playwright
APP = (pathlib.Path(__file__).resolve().parent.parent / 'index.html').as_uri()
fails = []
def check(name, ok, info=''):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f'  ({info})' if info and not ok else ''))
    if not ok: fails.append(name)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None)
    ctx = b.new_context(viewport={'width': 1180, 'height': 820}); pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    # data written by v10: must still be read
    pg.goto(APP); pg.evaluate("""localStorage.clear();localStorage.setItem('pk-stars',JSON.stringify({5:2}));localStorage.setItem('pk-sens','7');
      localStorage.setItem('pk-rhy','true');localStorage.setItem('pk-log',JSON.stringify({'2026-12-08':{s:600,l:2,w:3}}));localStorage.setItem('pk-lang','"sl"')""")
    pg.reload(); pg.wait_for_timeout(300)
    key = lambda m: pg.dispatch_event(f'#kb [data-m="{m}"]', 'pointerdown')
    st = lambda: pg.evaluate("({idx:+document.querySelector('#pg').style.width.replace('%','')||0})")
    # v15 shows the child's text in capitals (CSS); the checks read the text as written
    txt = lambda s: pg.evaluate("s=>{const b=document.body,c=b.classList.contains('caps');b.classList.remove('caps');const t=document.querySelector(s).innerText;b.classList.toggle('caps',c);return t}", s)
    check('old stars shown', '★★☆' in txt('.les[data-id="sn1"]'))
    pg.click('#foot'); check('old log shown', '10' in txt('#log') and '3' in txt('#log')); check('old sensitivity', txt('#sensv') == '7')
    check('old rhythm setting', pg.is_checked('#rhy')); pg.click('#foot')
    check('start screen leads to lesson 1', '1. Najdi srednji C' in txt('#hero') and pg.is_visible('.go'))
    pg.click('.go'); pg.wait_for_timeout(300)
    check('lesson 1 opens with the landmark hint', 'dve črni tipki' in txt('#hint'), txt('#hint'))
    check('target key, thumb and note agree', txt('#bigl') == 'C' and txt('#bigf') == '1' and pg.locator('#kb .tgt').get_attribute('data-m') == '60' and 'palcem' in txt('#act'))
    pg.wait_for_timeout(1600); key(62); pg.wait_for_timeout(100)
    check('wrong key: no step, says which way', st()['idx'] == 0 and 'D' in txt('#fbk') and 'levo' in txt('#hint'), txt('#hint'))
    key(60); pg.wait_for_timeout(100)
    check('first right key: clear "I hear C"', 'Slišim C' in txt('#fbk') and st()['idx'] == 25, txt('#fbk'))
    pg.click('#listen'); pg.wait_for_timeout(400); check('example phrase plays without moving the lesson', st()['idx'] == 25 and txt('#listen').startswith('■'))
    key(60); pg.wait_for_timeout(100); check('a key tap stops the example and counts', st()['idx'] == 50 and txt('#listen').startswith('▶'))
    key(60); pg.wait_for_timeout(350); key(60); pg.wait_for_timeout(900)
    check('end screen with stars', pg.is_visible('#ov') and '★★★' in txt('#ovst'), txt('#ovst'))
    pg.click('#ovnext'); pg.wait_for_timeout(300); check('Next opens lesson 2', '2. C, D in E' in txt('#pt'))
    pg.reload(); pg.wait_for_timeout(300)
    check('progress kept after reload', '★★★' in txt('.les[data-id="c"]') and '2. C, D in E' in txt('#hero'))
    # Silent Night whole song: hand move shown one note early, then the hand moves
    pg.click('.les[data-id="sn"]'); pg.wait_for_timeout(300)
    for m in [67, 69, 67, 64, 67, 69, 67]: key(m); pg.wait_for_timeout(120)
    check('hand move announced one note early', 'palec na G' in txt('#hint') and pg.locator('#top .ghost').count() == 1, txt('#hint'))
    thumb0 = pg.evaluate("document.querySelector('#hand .fnum[data-k=\"1\"]').getAttribute('x')")
    key(64); pg.wait_for_timeout(900)
    check('hand move shown on the move note', 'Premakni roko desno' in txt('#act') and 'palec na G' in txt('#hint').lower().replace(' g', ' G') and txt('#bigl') == 'D' and txt('#bigf') == '5', txt('#act') + ' / ' + txt('#hint'))
    check('move state: yellow block, arrow, old hand', pg.locator('.say.mvg').count() == 1 and pg.locator('#top .mvarr').count() == 1 and pg.locator('#old .old').count() == 1)
    thumb1 = pg.evaluate("document.querySelector('#hand .fnum[data-k=\"1\"]').getAttribute('x')")
    check('drawn hand moved to G', thumb0 != thumb1, f'{thumb0} -> {thumb1}')
    key(74); pg.wait_for_timeout(350); check('repeated D: first D counted', txt('#bigl') == 'D' and txt('#bigf') == '5')
    check('move state ends with the right note', pg.locator('.say.mvg').count() == 0 and pg.locator('#top .mvarr').count() == 0 and pg.locator('#old .old').count() == 0)
    key(74); pg.wait_for_timeout(350); check('repeated D: second D moves on to H', txt('#bigl') == 'H', txt('#bigl'))
    # v17: letter on the key the thumb moves to, finger on a black key, keyboard never moves, readable Christmas end card
    pg.click('#back'); pg.click('.les[data-id="md2"]'); pg.wait_for_timeout(200)
    tgt = lambda: pg.evaluate("(()=>{const e=document.querySelector('#kb .tgt');return e?+e.dataset.m:null})()")
    tops, letters, black = set(), [], None
    while (m := tgt()) is not None:
        tops.add(pg.evaluate("Math.round(document.querySelector('#kb .w').getBoundingClientRect().top)"))
        letters += pg.evaluate("document.querySelector('#top .ghost')?[...document.querySelectorAll('#kb .wl.mv')].filter(e=>getComputedStyle(e).display!=='none').length>0:null") is not False,
        if m == 70: black = pg.evaluate("(()=>{const k=document.querySelector('#kb .k.tgt').getBoundingClientRect(),n=document.querySelector('#hand .nail.on').getBoundingClientRect();return n.top>k.top&&n.bottom<k.bottom&&Math.abs(n.left+n.right-k.left-k.right)<12})()")
        key(m); pg.wait_for_timeout(20)
    check('keyboard stays in place through a whole song', len(tops) == 1, str(tops))
    check('the key for the next hand move has its letter', all(letters))
    check('finger 4 is drawn on the black key', black is True, str(black))
    pg.wait_for_timeout(700)
    check('Christmas end card: dark text', pg.evaluate("getComputedStyle(document.querySelector('#ovtx')).color") == 'rgb(29, 35, 64)')
    pg.click('#ovhome'); pg.click('.les[data-id="c"]'); pg.wait_for_timeout(100)
    pg.click('#back'); pg.click('#freeb'); pg.wait_for_timeout(200); key(64); pg.wait_for_timeout(100)
    check('free play shows the note', txt('#bigl') == 'E' and 'Slišim E' in txt('#act'))
    pg.click('#back'); pg.evaluate("document.querySelector('#lang').click()"); pg.click('.les[data-id="pet"]'); pg.wait_for_timeout(200)
    for m in [60, 62, 64, 65, 67, 67, 65, 64, 62]: key(m); pg.wait_for_timeout(110)
    check('English: H is called B, finger names', txt('#bigl') == 'C' and 'thumb' in txt('#act'))
    pg.click('#back'); pg.click('.les[data-id="sn2"]'); pg.wait_for_timeout(200)
    for m in [69,69,72]: key(m); pg.wait_for_timeout(120)
    check('English note name B', txt('#bigl') == 'B', txt('#bigl'))
    pg.click('#back')
    # capital print letters: on by default for the child's text, parent card stays normal, switch in the parent panel turns them off and back on
    pg.evaluate("document.querySelector('#lang').click()")
    check('capitals on by default', pg.inner_text('.les[data-id="c"] span') == 'NAJDI SREDNJI C' and pg.inner_text('#freeb').isupper(), pg.inner_text('.les[data-id="c"] span'))
    check('parent card not in capitals', 'Na Casiu' in pg.inner_text('#setup'))
    pg.click('#foot'); pg.uncheck('#caps'); check('capitals can be turned off', pg.inner_text('.les[data-id="c"] span') == 'Najdi srednji C')
    pg.reload(); pg.wait_for_timeout(200); check('capitals setting kept', pg.inner_text('.les[data-id="c"] span') == 'Najdi srednji C')
    pg.click('#foot'); pg.check('#caps'); check('capitals back on', pg.inner_text('.les[data-id="c"] span') == 'NAJDI SREDNJI C'); pg.click('#foot')
    # v16 listening log: lesson, screen keys and the parent's mark are written, kept over a reload, and Send hands over a text file
    pg.click('.les[data-id="c"]'); pg.wait_for_timeout(300); pg.evaluate("document.querySelector('.heard').click()"); key(60); pg.wait_for_timeout(100); pg.click('#back')
    lgl = '\n'.join(pg.evaluate('klLog().LG'))
    check('log has lesson, screen key and parent mark', '=== lesson 1' in lgl and 'screen key C' in lgl and 'PARENT MARK' in lgl, lgl[-400:])
    pg.reload(); pg.wait_for_timeout(200); pg.click('#foot')
    check('log panel with send button', pg.is_visible('#lgsend') and 'Pošlji dnevnik' in pg.inner_text('#lgsend') and 'Dnevnik poslušanja' in pg.inner_text('#hlg'))
    with pg.expect_download() as dl: pg.click('#lgsend')
    body = pathlib.Path(dl.value.path()).read_text(encoding='utf-8')
    check('sent log kept over reload', dl.value.suggested_filename.startswith('klavircek-dnevnik') and 'PARENT MARK' in body and 'why codes' in body, dl.value.suggested_filename)
    pg.click('#foot')
    check('no page errors', not errs, '; '.join(errs))
    b.close()
print('all passed' if not fails else f'{len(fails)} failed'); sys.exit(1 if fails else 0)
