"""Screenshot the home screen and a lesson. Usage: python3 screenshot.py [lesson id=sn3]"""
import sys, pathlib
from playwright.sync_api import sync_playwright

app = pathlib.Path(__file__).resolve().parent.parent / "index.html"
lesson = sys.argv[1] if len(sys.argv) > 1 else "sn3"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1024, "height": 768})
    pg.goto(app.as_uri()); pg.wait_for_timeout(400); pg.screenshot(path="home.png", full_page=True)
    pg.click(f'.les[data-id="{lesson}"]'); pg.wait_for_timeout(300); pg.screenshot(path="lesson.png")
    b.close()
print("home.png, lesson.png")
