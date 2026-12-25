"""Play a WAV into the app as a fake microphone and list the accepted notes.
Usage: python3 mic_test.py file.wav [lesson id=sn1] [seconds=16]
Needs: pip install playwright && playwright install chromium
(or set CHROMIUM=/path/to/chrome to use an installed browser)"""
import os, sys, pathlib
from playwright.sync_api import sync_playwright

wav = str(pathlib.Path(sys.argv[1]).resolve())
lesson = sys.argv[2] if len(sys.argv) > 2 else "sn1"
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 16
app = pathlib.Path(__file__).resolve().parent.parent / "index.html"
html = app.read_text(encoding="utf-8").replace(
    "if(armed&&stable){armed=false;",
    "if(armed&&stable){(window.L=window.L||[]).push([Math.round(performance.now()),nn(m),+rms.toFixed(5),+floor.toFixed(5)]);armed=false;")
dbg = pathlib.Path("/tmp/klavircek_debug.html"); dbg.write_text(html, encoding="utf-8")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None, args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                                f"--use-file-for-fake-audio-capture={wav}"])
    pg = b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(dbg.as_uri()); pg.wait_for_timeout(300)
    pg.click(f'.les[data-id="{lesson}"]'); pg.wait_for_timeout(int(secs * 1000))
    print("ms, note, rms, noise floor")
    for e in pg.evaluate("window.L||[]"): print(e)
    # v16 listening log, shown by run_tests.py when a case fails
    for x in pg.evaluate("window.klLog?klLog().LG:[]"): print("LOG", x)
    print("progress:", pg.evaluate("document.querySelector('#pg').style.width"), "errors:", errs)
    b.close()
