"""Held and ringing keys must not move the lesson by themselves (v12 fix for "the app skips notes").
v16: quick, fast-fading presses of the same key must each count, also on a slow iPad (analysis 30 times a second instead of 60).
Each case plays a WAV made by make_held_wav.py into a test lesson and checks the notes the app counted.
Usage: python3 run_held_tests.py   (CHROMIUM=/path/to/chrome). Exit code 1 if a case fails."""
import os, sys, wave, subprocess, tempfile, pathlib, json
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path(os.environ.get('APP') or HERE.parent / 'index.html')
L2 = "C4 D4 E4 E4 D4 C4 C4 D4 E4 D4 C4"
CASES = [  # name, keys played, hold, gap, beat Hz, lesson, notes the app must count[, decay, analysis step ms]
    ("C held, lesson wants G next", "60", 2.5, .05, 2.5, "C4 G4 G4", "C"),
    ("D with E resting on it", "60 62+64*0.3", 2, .05, 1.0, "C4 D4 E4 E4", "C D"),
    ("D with E half pressed", "60 62+64*0.5", 2, .05, 1.0, "C4 D4 E4 E4", "C D"),
    ("lesson 2 legato, strong beats", " ".join(str(x) for x in [60,62,64,64,62,60,60,62,64,62,60]), 1.5, 0, 3.0, L2, "C D E E D C C D E D C"),
    ("lesson 2 held long", " ".join(str(x) for x in [60,62,64,64,62,60,60,62,64,62,60]), 2.0, .1, 2.5, L2, "C D E E D C C D E D C"),
    ("E once, lesson wants E E", "60 62 64", 3.0, .05, 2.5, "C4 D4 E4 E4 D4", "C D E"),
    ("short taps of one key", "60 60 60 60 60 60", .18, .25, 1.0, "C4 C4 C4 C4 C4 C4", "C C C C C C", 6),
    ("lesson 2, fast-fading notes", " ".join(str(x) for x in [60,62,64,64,62,60,60,62,64,62,60]), .35, .05, 1.0, L2, "C D E E D C C D E D C", 6),
    ("lesson 2 on a slow iPad", " ".join(str(x) for x in [60,62,64,64,62,60,60,62,64,62,60]), .5, .05, 1.0, L2, "C D E E D C C D E D C", 4, 33),
]

def run(case):
    name, keys, hold, gap, beat, lesson, want, *opt = case
    decay, step = (list(opt) + [1.5, 0])[:2] if opt else (1.5, 0)
    tmp = pathlib.Path(tempfile.mkdtemp())
    wav = tmp / 'h.wav'
    subprocess.run([sys.executable, str(HERE / 'make_held_wav.py'), str(wav), keys, str(hold), str(gap), str(beat), str(decay)], check=True)
    with wave.open(str(wav)) as w: dur = w.getnframes() / w.getframerate()
    app = APP.read_text(encoding='utf-8')
    n = len(lesson.split())
    if step: app = app.replace('const LOOP_MS=15;', 'const LOOP_MS=%d;' % step, 1)
    app = app.replace("const LES=[", "const LES=[{sl:'test',en:'test',ph:[['%s','%s','']]}," % (lesson, ' '.join(['2'] * n)), 1)
    app = app.replace("function onNote(m", "function onNote(m,fm){(window.N=window.N||[]).push(nn(m));return onNote2(m,fm)}\nfunction onNote2(m", 1)
    page = tmp / 'app.html'; page.write_text(app, encoding='utf-8')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None, args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={wav}', '--autoplay-policy=no-user-gesture-required'])
        pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(page.as_uri()); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('.les[data-i=\"0\"]').click()")
        pg.wait_for_timeout(int(dur * 1000) - 400)   # stop before the fake microphone loops the file
        got = ' '.join(pg.evaluate('window.N||[]')); b.close()
    return name, got, want, errs

def sub(i):  # one browser per process: the sync Playwright API does not run in threads
    out = subprocess.run([sys.executable, __file__, str(i)], capture_output=True, text=True, timeout=300).stdout
    try: return json.loads(out.strip().splitlines()[-1])
    except Exception: return CASES[i][0], '', CASES[i][6], ['no result']

if __name__ == '__main__':
    if len(sys.argv) > 1:
        print(json.dumps(run(CASES[int(sys.argv[1])]))); sys.exit(0)
    fails = 0
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 3))) as ex:
        for name, got, want, errs in ex.map(sub, range(len(CASES))):
            ok = got == want and not errs
            fails += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {name:32s} heard {got or '-'}" + ('' if ok else f"   want {want} {errs}"))
    print('all passed' if not fails else f'{fails} failed'); sys.exit(1 if fails else 0)
