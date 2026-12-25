"""A concert heard through the (fake) microphone: a synthetic recording of the first part of Silent Night must be recognised as the song.
Usage: python3 concert_mic_test.py   (CHROMIUM=/path/to/chrome). Exit code 1 on a failure."""
import os, sys, json, pathlib, subprocess, tempfile
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent; tmp = pathlib.Path(tempfile.mkdtemp()); f = tmp / 'sn.wav'
subprocess.run([sys.executable, str(HERE / 'make_test_wav.py'), str(f), 'quiet'], check=True, capture_output=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None, args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={f}', '--autoplay-policy=no-user-gesture-required'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto((HERE.parent / 'index.html').as_uri())
    pg.evaluate("localStorage.setItem('pk-stars','{\"sn1\":3}')"); pg.reload(); pg.click('#concb'); pg.click('#picks button')
    try: pg.wait_for_function("document.querySelector('#ov').style.display==='grid'", timeout=40000)
    except Exception: pass
    log = [x for x in pg.evaluate('klLog().LG') if 'concert' in x or 'counted' in x and 'NOT' not in x]; ok = pg.evaluate("localStorage.getItem('pk-heart')") == '{"sn1":1}' and not errs
    print('PASS' if ok else 'FAIL', ' concert through the microphone', '' if ok else '\n'.join(log[-25:] + errs)); b.close()
sys.exit(0 if ok else 1)
