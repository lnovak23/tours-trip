"""Regression tests for note detection. Makes synthetic recordings, plays each into the app
as a fake microphone (tools/mic_test.py) and checks the accepted notes.
Usage: python3 run_tests.py [extra.wav ...]   (extra files are only printed, not checked)
Set CHROMIUM=/path/to/chrome to use an installed browser. Exit code 1 if a check fails."""
import os, sys, wave, subprocess, tempfile, pathlib, re
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
SN = "G A G E G A G E D D H C C G".split()
WRONG = "G A F G E G A G E D D H C C G".split()
CASES = [  # name, generator args, expected notes
    ("quiet", ["make_test_wav.py", "{f}", "quiet"], SN),
    ("loud", ["make_test_wav.py", "{f}", "loud"], SN),
    ("hard 10 dB, AGC", ["make_hard_wav.py", "{f}", "10", "1", "sn"], SN),
    ("hard 3 dB, AGC", ["make_hard_wav.py", "{f}", "3", "1", "sn"], SN),
    ("wrong note F", ["make_hard_wav.py", "{f}", "6", "1", "wrong"], WRONG),
    # v16: this case once counted the ringing tail of D D as a third D in CI (timing dependent), so it runs three times
    ("wrong note F, 2nd", ["make_hard_wav.py", "{f}", "6", "1", "wrong"], WRONG),
    ("wrong note F, 3rd", ["make_hard_wav.py", "{f}", "6", "1", "wrong"], WRONG),
    ("noise only", ["make_hard_wav.py", "{f}", "0", "1", "silence"], []),
]


def duration(f):
    with wave.open(str(f)) as w:
        return w.getnframes() / w.getframerate()


def play(f):
    # stop before the fake microphone loops the file again
    out = subprocess.run([sys.executable, str(HERE / "mic_test.py"), str(f), "sn1", f"{duration(f) - 0.2:.1f}"],
                         capture_output=True, text=True, timeout=180).stdout
    return re.findall(r"^\[\d+, '([A-Za-z#]+)'", out, re.M), ("errors: []" in out), re.findall(r"^LOG (.*)$", out, re.M)


def run(case, tmp):
    name, gen, want = case
    f = pathlib.Path(tmp) / (re.sub(r"\W+", "_", name) + ".wav")
    subprocess.run([sys.executable, str(HERE / gen[0])] + [a.format(f=f) for a in gen[1:]], check=True, capture_output=True)
    got, clean, log = play(f)
    return name, want, got, clean, log


with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as ex:
    fails = 0
    for name, want, got, clean, log in ex.map(lambda c: run(c, tmp), CASES):
        ok = got == want and clean
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name:18} {' '.join(got) or '(nothing)'}" + ("" if ok else f"\n      expected {' '.join(want) or '(nothing)'}" + ("" if clean else "  [page errors]")))
        if not ok: print("      listening log:\n" + "\n".join("      " + x for x in log))
    for x in sys.argv[1:]:
        got, _, _ = play(pathlib.Path(x).resolve())
        print(f"INFO  {pathlib.Path(x).name:18} {' '.join(got)}")
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
