"""Teaching features of v20: help that fades, the day's practice, the staff that stands still, words when nothing is heard,
the echo game, the concert, the parent's voice. Notes are handed over as if the microphone had heard them (mic()).
Usage: python3 learn_test.py [screenshot folder]   (CHROMIUM=/path/to/chrome). Exit code 1 on a failure."""
import os, sys, json, pathlib, tempfile, subprocess
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent; shots = sys.argv[1] if len(sys.argv) > 1 else None
import shutil
tmp = pathlib.Path(tempfile.mkdtemp()); shutil.copytree(HERE.parent / 'fonts', tmp / 'fonts'); app = tmp / 'app.html'; END = 'home();checkUpd();\n}'
html = (HERE.parent / 'index.html').read_text(encoding='utf-8'); assert html.count(END) == 1
app.write_text(html.replace(END, """window.mic=m=>{micM=m;onNote(m,true);micM=null};window.S=()=>({idx,stage,hide:hideLv(),want:notes[idx]&&notes[idx].m,n:notes.length,micOn});
window.G_=()=>game;window.C_=()=>conc;window.TG=()=>tgtM();window.back=ms=>{waitT-=ms};window.PG=()=>notes.map((n,i)=>page(i));window.LS=LES.map((l,i)=>({id:lid(i),h:handsFor(parse(l),l.f,geo(lessonKeys(parse(l)))).hands,p:parse(l)}));
window.AL=alike;window.VH={has:k=>vHave.has(k)};window.SP=x=>{quietUntil=0};""" + END), encoding='utf-8')
fails = []
def check(name, ok, info=''):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f'  ({info})' if not ok else ''), flush=True)
    if not ok: fails.append(name)
subprocess.run([sys.executable, str(HERE / 'make_held_wav.py'), str(tmp / 'q.wav'), '40', '1', '20', '1'], check=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None, args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f"--use-file-for-fake-audio-capture={tmp / 'q.wav'}", '--autoplay-policy=no-user-gesture-required'])
    errs = []
    def page(ls=None, mic=False):
        pg = b.new_context(viewport={'width': 1180, 'height': 700}, timezone_id='Europe/Ljubljana', device_scale_factor=2 if shots else 1).new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        if not mic: pg.add_init_script("Object.defineProperty(navigator,'mediaDevices',{value:undefined})")
        pg.goto(app.as_uri())
        if ls: pg.evaluate('o=>{localStorage.clear();for(const k in o)localStorage.setItem(k,JSON.stringify(o[k]))}', ls); pg.reload()
        pg.wait_for_timeout(150); return pg
    T = lambda pg, s: pg.evaluate("s=>{const b=document.body,c=b.classList.contains('caps');b.classList.remove('caps');const t=document.querySelector(s).innerText;b.classList.toggle('caps',c);return t}", s)
    S = lambda pg: pg.evaluate('S()'); LS = lambda pg, k: json.loads(pg.evaluate('k=>localStorage.getItem(k)', k) or 'null')
    def open_(pg, i): pg.evaluate("i=>document.querySelector(`.les[data-id=\"${i}\"]`).click()", i)
    def play(pg, n=999): pg.evaluate("n=>{while(n--&&S().idx<S().n)mic(S().want)}", n)
    def shot(pg, n):
        if shots: pg.wait_for_timeout(900); pg.screenshot(path=f'{shots}/{n}.png')
    ring = lambda pg: pg.locator('#marks .ring').count()
    # new lessons: every note has a finger and the hand can reach it
    pg = page()
    ok = pg.evaluate("LS.filter(l=>l.id.startsWith('most')).map(l=>l.p.length+':'+l.p.every((n,i)=>n.fg&&l.h[i][1]<l.h[i][5]))"); check('two bridging lessons with fingers', ok == ['14:true', '16:true'], str(ok))
    shot(pg, 'home-first')
    # the day's practice, first day: lesson 1, lesson 2, fun
    d = LS(pg, 'pk-day'); check('first day: two new lessons and fun', [x[1] for x in d['plan']] == ['c', 'cde', ''], str(d))
    pg.click('.go'); play(pg); pg.wait_for_timeout(700); pg.click('#ovnext'); check('Next follows the plan', '2.' in T(pg, '#pt'))
    play(pg); pg.wait_for_timeout(700); shot(pg, 'end-card'); pg.click('#ovnext'); check('then the choice for fun', pg.locator('.hero [data-b]').count() >= 2, T(pg, '#hero')); shot(pg, 'home-fun')
    pg.click('.hero [data-b=freeb]'); pg.click('#back'); check('the day ends with "enough for today"', 'dovolj' in T(pg, '#hero')); shot(pg, 'home-done')
    ALL = {k: 3 for k in ['c', 'cde', 'pet', 'mary', 'oda']}
    pg = page({'pk-stars': {**ALL, 'oda': 1}, 'pk-when': {'cde': ['2026-12-24', 3]}}); d = LS(pg, 'pk-day')
    check('later day: warm-up, weakest song, new lesson, fun', d['plan'] == [['warm', 'pet'], ['known', 'oda'], ['new', 'most1'], ['fun', '']], str(d['plan'])); shot(pg, 'home-day')
    pg = page({'pk-stars': ALL, 'pk-day': {'d': 'x', 'plan': 5}}); check('damaged plan is made again', len(LS(pg, 'pk-day')['plan']) == 4)
    pg = page({'lang': 0}); open_(pg, 'cde'); play(pg); pg.wait_for_timeout(700); pg.click('#ovhome'); check('a lesson done out of order: the plan goes on with the first one', '1.' in T(pg, '#hero')); open_(pg, 'c'); play(pg); pg.wait_for_timeout(700); pg.click('#ovhome'); check('and does not ask for it again', 'Izberi' in T(pg, '#hero'), T(pg, '#hero'))
    # help fades
    pg = page({'pk-stars': ALL, 'pk-good': {'mary': 2, 'oda': 4}}); open_(pg, 'mary'); check('first note has full help', ring(pg) == 1)
    play(pg, 1); check('stage 1: no frame, letter and finger stay', ring(pg) == 0 and pg.locator('#marks .pill').count() == 0 and T(pg, '#bigl') == 'D' and T(pg, '#bigf') == '2', T(pg, '#bigl')); shot(pg, 'fade1')
    pg.wait_for_timeout(4300); check('help comes back after 4 s', ring(pg) == 1); play(pg, 1); check('and goes again with the next note', ring(pg) == 0)
    pg.wait_for_timeout(200); pg.evaluate('mic(67)'); check('help comes back after a mistake, with the direction', ring(pg) == 1 and 'levo' in T(pg, '#hint'), T(pg, '#hint'))
    pg.click('#back'); open_(pg, 'oda'); play(pg, 2); r = pg.inner_html('#staff')
    check('stage 2: only the note', T(pg, '#bigl') == '?' and T(pg, '#bigf') == '' and 'Preberi' in T(pg, '#act') and pg.locator('#hand .fnum.on').count() == 0 and '>F<' not in r and pg.evaluate("!document.querySelector('.kbs .tgt')"), T(pg, '#act')); shot(pg, 'fade2')
    pg.click('#back'); pg.evaluate("localStorage.setItem('pk-good','{\"sn\":9}')"); pg.reload(); open_(pg, 'sn'); play(pg, 8); check('a hand move keeps full help', ring(pg) == 1 and 'Premakni' in T(pg, '#act'))
    pg.click('#back'); pg.evaluate("localStorage.setItem('pk-fade','false')"); open_(pg, 'sn'); play(pg, 2); check('fading can be switched off', ring(pg) == 1)
    # staff
    pg = page({'pk-stars': ALL}); open_(pg, 'sn1')
    q = pg.evaluate("PG()"); check('staff pages: at most 7 notes, each note on its page', all(x[1] - x[0] <= 7 and x[0] <= i < x[1] for i, x in enumerate(q)), str(q))
    x0 = pg.evaluate("document.querySelector('#staff ellipse').getAttribute('cx')+document.querySelectorAll('#staff ellipse').length"); play(pg, 2); x1 = pg.evaluate("document.querySelector('#staff ellipse').getAttribute('cx')+document.querySelectorAll('#staff ellipse').length"); check('staff stands still inside a page', x0 == x1); shot(pg, 'silent')
    for i in ['most1', 'most2']: pg.click('#back'); open_(pg, i); play(pg, 5 if i == 'most1' else 7); check(f'{i}: hand move shown', 'Premakni' in T(pg, '#act'), T(pg, '#act')); shot(pg, i); play(pg)
    # quiet
    pg = page({'pk-stars': ALL}, mic=True); open_(pg, 'mary'); pg.wait_for_function('S().micOn'); pg.evaluate('back(11000)'); pg.wait_for_timeout(1100); check('10 s without a key: calm words', 'Brez hitenja' in T(pg, '#fbk'), T(pg, '#fbk'))
    pg.evaluate('back(10000)'); pg.wait_for_timeout(1100); check('20 s: what may be wrong', 'liš' in T(pg, '#fbk'), T(pg, '#fbk')); pg.click('#back')
    # parent's voice
    pg.click('#foot'); check('parent guidance', 'Pohvali' in T(pg, '#how') and pg.is_visible('#lang')); shot(pg, 'parent')
    pg.select_option('#vsel', '3'); pg.click('#vrec'); pg.wait_for_timeout(900); pg.click('#vrec'); pg.wait_for_timeout(500); check('recording kept', pg.evaluate("VH.has('mary-sl')")); pg.reload(); pg.wait_for_timeout(400); open_(pg, 'mary')
    check('voice button shown for it and plays', pg.is_visible('#voice')); pg.click('#voice'); pg.wait_for_timeout(300); pg.click('#back'); pg.click('#foot'); pg.select_option('#vsel', '3'); pg.click('#vdel'); pg.wait_for_timeout(300); check('recording deleted', not pg.evaluate("VH.has('mary-sl')"))
    # echo game
    pg = page({'pk-stars': ALL}); pg.click('#echob'); check('echo: listening is off while it plays', pg.evaluate('TG()') == -1); wait = lambda: pg.wait_for_function('G_()&&G_().on', timeout=9000); wait()
    q = pg.evaluate('G_().seq'); check('echo: no key shown, no repeated note', ring(pg) == 0 and all(a != c for a, c in zip(q, q[1:])), str(q)); shot(pg, 'echo')
    for _ in range(2): pg.evaluate('mic(G_().seq[0]===60?62:60)'); pg.wait_for_timeout(1200); wait()
    check('echo: after two mistakes the first key is shown', ring(pg) == 1)
    for _ in range(5): wait(); pg.evaluate('G_().seq.slice().forEach(m=>mic(m))'); pg.wait_for_timeout(1300)
    check('echo: five rounds and the card', pg.is_visible('#ov') and 'ušesa' in T(pg, '#ovtx')); pg.click('#ovagain'); check('echo again', pg.evaluate('G_().round') == 0); pg.click('#ovhome', force=True) if pg.is_visible('#ov') else pg.click('#back')
    check('home after the game is clean', pg.evaluate("!document.body.classList.contains('game')&&!G_()"))
    # concert
    def concert(js): pg.click('#concb'); pg.click('#picks [data-i="3"]'); pg.evaluate(js)
    pg.click('#concb'); shot(pg, 'pick'); pg.click('#picks [data-i="3"]'); check('concert: only the first note is shown', ring(pg) == 1); shot(pg, 'concert')
    pg.evaluate('mic(C_().ns[0].m)'); check('concert: nothing shown after it', ring(pg) == 0 and pg.locator('#hand .fnum').count() == 0); shot(pg, 'concert-play')
    pg.evaluate('C_().ns.slice(1).forEach((n,i)=>{if(i!==5&&i!==11)mic(n.m)})'); pg.wait_for_timeout(1300); check('two missed notes do not stop it, song known', 'brez pomoči' in T(pg, '#ovtx') and LS(pg, 'pk-heart') == {'mary': 1}, T(pg, '#ovtx')); shot(pg, 'concert-end'); pg.click('#ovhome'); check('heart on the tile', '♥' in T(pg, '.les[data-id="mary"]'))
    concert('for(const m of [60,67,60,67,60,65,60])mic(m)'); pg.wait_for_function("document.querySelector('#ov').style.display==='grid'", timeout=9000); check('other notes: applause, no heart text, ends after silence', 'vadiš' in T(pg, '#ovtx'), T(pg, '#ovtx')); pg.click('#ovhome')
    check('likeness: random playing stays low', pg.evaluate("(()=>{const n=LS[3].p.map(x=>x.m%12);let hi=0;for(let k=0;k<200;k++)hi=Math.max(hi,AL(n.map(()=>[0,2,4,5,7][Math.floor(Math.random()*5)]),n));return hi})()") < .75)
    open_(pg, 'c'); check('lesson after a concert is normal', pg.is_visible('#staff') and ring(pg) == 1)
    check('no page errors', not errs, '; '.join(errs)); b.close()
print('all passed' if not fails else f'{len(fails)} failed'); sys.exit(1 if fails else 0)
