"""The faults found in the review of v18 (25 Dec 2026) must stay fixed. Runs the app in headless Chromium: by touch, with notes
handed over as if the microphone had heard them (mic()), and with a real fake microphone where the sound matters.
Usage: python3 faults_test.py   (CHROMIUM=/path/to/chrome). Exit code 1 on a failure."""
import os, sys, json, pathlib, subprocess, tempfile, threading, functools, http.server
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; tmp = pathlib.Path(tempfile.mkdtemp())
app = (ROOT / 'index.html').read_text(encoding='utf-8')
HOOK = """window.mic=m=>{micM=m;onNote(m,true);micM=null};window.S=()=>({idx,wrong,cur,sens,micOn,deaf,left:notes.length-idx,want:notes[idx]&&notes[idx].m});
window.cs=calSens;window.MV=k=>!!notes[k]&&(k===0||!!moveDir(k));window.HP=heroPic;window.LS=LES.map((l,i)=>({id:lid(i),n:parse(l).length}));home();checkUpd();\n}"""
assert app.count('home();checkUpd();\n}') == 1
class H(http.server.SimpleHTTPRequestHandler):
    down = False
    def do_GET(self):
        if H.down: self.connection.close(); return
        if self.path.split('?')[0] == '/':
            b = app.replace('home();checkUpd();\n}', HOOK).encode(); self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        else: super().do_GET()
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'
fails = []
def check(name, ok, info=''):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f'  ({info})' if not ok else ''), flush=True)
    if not ok: fails.append(name)
def wav(name, keys, *a):
    f = tmp / (name + '.wav'); subprocess.run([sys.executable, str(HERE / 'make_held_wav.py'), str(f), keys, *map(str, a)], check=True); return f
with sync_playwright() as p:
    errs = []
    def browser(w):
        return p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None, args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={w}', '--autoplay-policy=no-user-gesture-required'])
    def page(b, ls=None, mic=False):
        c = b.new_context(viewport={'width': 1180, 'height': 700}, timezone_id='Europe/Ljubljana'); pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script(("if(navigator.mediaDevices){const g=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);window.G=0;navigator.mediaDevices.getUserMedia=async x=>{window.G++;return window.ST=await g(x)}}" if mic else "Object.defineProperty(navigator,'mediaDevices',{value:undefined});"))
        pg.goto(URL)
        if ls: pg.evaluate('o=>{localStorage.clear();for(const k in o)localStorage.setItem(k,o[k])}', ls); pg.reload()
        pg.wait_for_timeout(200); return pg
    T = lambda pg, s: pg.evaluate("s=>{const b=document.body,c=b.classList.contains('caps');b.classList.remove('caps');const t=document.querySelector(s).innerText;b.classList.toggle('caps',c);return t}", s)
    S = lambda pg: pg.evaluate('S()'); LS = lambda pg, k: json.loads(pg.evaluate('k=>localStorage.getItem(k)', k) or 'null')
    IDS = ['c', 'cde', 'pet', 'mary', 'oda', 'sn1', 'sn2', 'sn3', 'sn', 'jb1', 'jb', 'md1', 'md2', 'md']   # lessons as numbered in v18
    def open_(pg, i): pg.evaluate(f"document.querySelector('.les[data-id=\"{IDS[i]}\"]').click()")
    def play(pg, n=999): return pg.evaluate("n=>{while(n--&&S().left)mic(S().want)}", n)
    def until(pg, js):
        try: pg.wait_for_function(js, timeout=12000)
        except Exception: pass   # the check after it reports the failure
    b = browser(wav('quiet', '40', 1, 20, 1))
    pg = page(b)
    # 1 direction after a mistake
    open_(pg, 2); pg.wait_for_timeout(1600); play(pg, 4)   # wants G4
    pg.evaluate('mic(60)'); check('1 heard C4, wants G4: four to the right', 'štiri tipke desno' in T(pg, '#hint'), T(pg, '#hint'))
    pg.click('#back'); open_(pg, 3); pg.wait_for_timeout(1600); pg.evaluate('mic(69)'); check('1 heard A4, wants E4: three to the left', 'tri tipke levo' in T(pg, '#hint'), T(pg, '#hint'))
    pg.evaluate('mic(76);mic(72)'); check('1 playing an octave higher: direction from where the hand is', 'tik' in T(pg, '#hint') or 'eno tipko desno' in T(pg, '#hint'), T(pg, '#hint'))
    pg.evaluate('mic(84)'); check('1 a key outside the picture still gets a direction', 'levo' in T(pg, '#hint'), T(pg, '#hint'))
    # 4 first note, no false hand move
    for i in (3, 4, 9, 10):
        pg.click('#back'); open_(pg, i); pg.evaluate('mic(62)'); check(f'4 lesson {i+1}: early wrong key says thumb on C, no move', T(pg, '#hint') == 'Palec položi na C.' and S(pg)['wrong'] == 0, T(pg, '#hint'))
    # 5 hints per line
    pg.click('#back'); open_(pg, 11); play(pg, 1); h1 = T(pg, '#hint'); play(pg, 20); h3 = T(pg, '#hint')
    check('5 lesson 12: hint follows the line', 'E F E F E' in h1 and 'Palec na D' in h3 and 'A G F E D' in h3, h1 + ' / ' + h3)
    # 7 move mark does not cover the letter; no move sign where the hand stays
    pg.click('#back'); open_(pg, 12); play(pg, 2)
    q = pg.evaluate("(()=>{const a=document.querySelector('#top .ghost').getBoundingClientRect(),t=document.querySelector('#marks .pill text').getBoundingClientRect();return [t.right,a.left]})()")
    check('7 letter F stays visible beside the move mark', q[0] <= q[1], str(q))
    pg.click('#back'); open_(pg, 13)
    bad = pg.evaluate("""()=>{const bad=[];while(S().left>1){mic(S().want);const i=S().idx,hand=[...document.querySelectorAll('#staff text')].some(e=>e.textContent.includes('✋'));
      let real=false;for(let k=i-7;k<i+8;k++)if(MV(k))real=true;if(hand&&!real)bad.push(i)}return bad}""")
    check('7 lesson 14: a hand sign only near a real move', not bad, str(bad))
    # 6 middle C
    pg.click('#back'); open_(pg, 0); pg.evaluate('mic(72)')
    check('6 a high C does not count and is no mistake', S(pg)['idx'] == 0 and S(pg)['wrong'] == 0 and 'previsok' in T(pg, '#fbk') and 'levo' in T(pg, '#hint'), T(pg, '#fbk') + T(pg, '#hint'))
    pg.evaluate('mic(72);mic(72);mic(72)'); check('6 after three it lets the child on', S(pg)['idx'] == 1)
    play(pg); pg.wait_for_timeout(700); check('6 end card does not claim middle C', 'Srednji' not in T(pg, '#ovtx') and 'C je najden' in T(pg, '#ovtx'), T(pg, '#ovtx')); pg.click('#ovhome')
    # 8 free play
    pg.click('#freeb'); pg.evaluate('mic(61);mic(70)'); st = pg.inner_html('#staff'); check('8 black keys have their sign on the staff', '♯' in st and '♭' in st)
    pg.wait_for_timeout(700); pg.evaluate('mic(81)'); check('8 a key outside the picture lights nothing', pg.locator('#kb .ok').count() == 0 and 'zunaj slike' in T(pg, '#hint')); pg.click('#back')
    # 9 start picture
    r = pg.evaluate("LS.map((l,i)=>{const d=document.createElement('div');d.innerHTML=HP(i);const w=+d.firstChild.getAttribute('viewBox').split(' ')[2];return [...d.querySelectorAll('.fnum')].sort((p,q)=>p.dataset.k-q.dataset.k).map(e=>+e.getAttribute('x')).every((x,k,a)=>x>8&&x<w-8&&(!k||x>a[k-1]+20))})")
    check('9 start picture: five fingers in order and inside', all(r), str(r))
    x7 = pg.evaluate("(()=>{const d=document.createElement('div');d.innerHTML=HP(LS.findIndex(l=>l.id==='sn2'));const f=+d.querySelector('.fnum[data-k=\"2\"]').getAttribute('x');return [...d.querySelectorAll('.wl')].sort((a,b)=>Math.abs(a.getAttribute('x')-f)-Math.abs(b.getAttribute('x')-f))[0].textContent})()")
    check('9 lesson 7: finger 2 is on G', x7 == 'G', x7)
    # 10 stars
    pg = page(b); open_(pg, 3); pg.wait_for_timeout(1600); pg.evaluate("(()=>{for(let k=0;k<900&&S().left;k++)mic([60,62,64,65,67][(k*7)%5])})()"); pg.wait_for_timeout(700)
    check('10 random keys earn no star and no cheer', '★' not in T(pg, '#ovst') and 'konca' in T(pg, '#ovtx') and not LS(pg, 'pk-stars'), T(pg, '#ovtx')); pg.click('#ovhome')
    # 11 card and stars after leaving at once
    pg = page(b); open_(pg, 0); play(pg); pg.click('#back'); open_(pg, 8); pg.wait_for_timeout(700)
    check('11 stars go to the finished lesson, no late card', LS(pg, 'pk-stars') == {'c': 3} and not pg.is_visible('#ov'), str(LS(pg, 'pk-stars')))
    # 12 log, 13 undo
    day = lambda pg: list((LS(pg, 'pk-log') or {'-': {'w': None}}).values())[0]['w']
    pg = page(b); open_(pg, 8); pg.wait_for_timeout(1600); pg.evaluate('mic(65);mic(65);mic(65)'); play(pg, 40); pg.click('#again')
    check('13 restart goes to the start and offers undo', S(pg)['idx'] == 0 and 'Razveljavi' in T(pg, '#again'), T(pg, '#again')); check('12 restart keeps the mistakes in the log', day(pg) == 3, str(day(pg)))
    pg.click('#again'); check('13 undo brings back the place and the mistakes', S(pg)['idx'] == 40 and S(pg)['wrong'] == 3 and 'začetka' in T(pg, '#again'), str(S(pg)))
    pg.click('#back'); check('12 mistakes are not counted twice', day(pg) == 3, str(day(pg)))
    pg = page(b); open_(pg, 1); pg.wait_for_timeout(1600); pg.evaluate('mic(65);mic(65)'); pg.reload(); check('12 closing in the middle is logged', day(pg) == 2, str(LS(pg, 'pk-log')))
    # 14 ids
    pg = page(b, {'pk-stars': '{"0":3,"4":2,"13":1}', 'pk-last': '4'}); open_(pg, 1); play(pg); pg.wait_for_timeout(100)
    check('14 old stars move to lesson ids', LS(pg, 'pk-stars') == {'c': 3, 'oda': 2, 'md': 1, 'cde': 3}, str(LS(pg, 'pk-stars')))
    pg = page(b, {'pk-stars': 'null', 'pk-log': '{"2026-12-01":null}', 'pk-last': '99'}); check('damaged data does not stop the app', pg.locator('.les').count() >= 14)
    # 3 sensitivity
    check('3 a loud keyboard keeps sensitivity 5, a weak one gets more', pg.evaluate('[100,20,15,10,5,3].map(cs)') == [5, 5, 5, 6, 7, 8])
    pg = page(b, {'pk-cal': '1', 'pk-sens': '1'}); check('3 old set-up value 1 is put back once', S(pg)['sens'] == 5)
    # offline
    pg.evaluate('navigator.serviceWorker.ready.then(()=>1)'); pg.wait_for_timeout(500); H.down = True; pg.reload(); ok = pg.locator('.les').count() >= 14 and pg.evaluate("document.fonts.load('20px Fredoka').then(f=>f.length>0)"); H.down = False
    check('opens without internet, with its font', ok); b.close()
    # 2 microphone lost, and 3 set-up with sound
    b = browser(wav('c', ' '.join(['60'] * 12), .6, .9, 1, 6)); pg = page(b, mic=True); open_(pg, 0); until(pg, 'S().idx>0')
    check('2 microphone counts notes', S(pg)['idx'] > 0, str(S(pg)))
    pg.evaluate('ST.getTracks().forEach(t=>t.stop())'); pg.wait_for_timeout(2300)
    check('2 lost microphone: button and honest chip', pg.is_visible('#tap') and T(pg, '#chip1') == 'Ne slišim', T(pg, '#chip1'))
    pg.click('#tapb'); pg.wait_for_timeout(1200); check('2 one tap brings it back', pg.evaluate('G') == 2 and T(pg, '#chip1') == 'Posluša' and not pg.is_visible('#tap'), str(pg.evaluate('G')) + T(pg, '#chip1'))
    until(pg, 'S().left==0'); check('2 it hears again and stays on', S(pg)['left'] == 0 and not pg.is_visible('#tap'), str(S(pg))); b.close()
    b = browser(wav('cal', '40*0.0005 60 60 60 60', 3.2, .05, 1)); pg = page(b, mic=True); pg.click('#setb'); pg.wait_for_timeout(9000)
    check('3 set-up with a clear key gives 5', S(pg)['sens'] == 5 and LS(pg, 'pk-cal') == 1, str(S(pg)) + T(pg, '#calt')); b.close()
    check('no page errors', not errs, '; '.join(errs))
print('all passed' if not fails else f'{len(fails)} failed'); sys.exit(1 if fails else 0)
