"""Play a scenario WAV into the app as the microphone and report what the lesson did.
Usage: python3 speech_test.py app.html file.wav [lesson=0] [seconds]
Prints every note the app reacted to, the lesson step and the number of wrong notes."""
import os, sys, wave, pathlib, json
from playwright.sync_api import sync_playwright
app, wav = pathlib.Path(sys.argv[1]).resolve(), str(pathlib.Path(sys.argv[2]).resolve())
lesson = sys.argv[3] if len(sys.argv) > 3 else '0'
with wave.open(wav) as w: dur = w.getnframes() / w.getframerate()
secs = float(sys.argv[4]) if len(sys.argv) > 4 else dur - 0.2
html = app.read_text(encoding='utf-8')
import re
html = re.sub(r'function onNote\((\w+)([^)]*)\)\{', lambda g: g.group(0)+f'(window.N=window.N||[]).push([Math.round(performance.now()-window.T0),nn({g.group(1)})]);', html, count=1)
html = html.replace('await wire();micOn=true;', 'await wire();micOn=true;window.M0=Math.round(performance.now()-window.T0);', 1)
html = html.replace('home();checkUpd();', 'home();checkUpd();window.S=()=>({idx,wrong,total:notes.length});', 1)
dbg = pathlib.Path(f'/tmp/klav_speech_{os.getpid()}.html'); dbg.write_text(html, encoding='utf-8')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None, args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={wav}', '--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script('window.T0=performance.now();try{localStorage.setItem("pk-cal","1");localStorage.setItem("pk-seen","1")}catch(e){}')
    pg.goto(dbg.as_uri()); pg.wait_for_timeout(200)
    pg.evaluate(f'document.querySelector(\'.les[data-i="{lesson}"]\').click()')
    pg.wait_for_timeout(int(secs * 1000) - 200)
    print(json.dumps({'heard': pg.evaluate('window.N||[]'), 'state': pg.evaluate('window.S()'), 'mic_start': pg.evaluate('window.M0'), 'errors': errs}))
    b.close()
dbg.unlink()
