"""Speech next to the keyboard must not move the lesson. Builds recordings of a parent talking (espeak-ng, Slovenian,
four voices from low male to high female), with and without one key press, plays each into lesson 1 ("Find middle C")
and checks the step and the wrong-note count.
  speech only            -> step stays 0, no wrong notes, nothing reacted to
  note only              -> step 1
  note during speech     -> step 1, no wrong notes
  note 0.3 s after speech-> step 1, no wrong notes
Set SPEECH_RMS=0.02 for talking 6 dB quieter than the keys (default 0.04: as loud as the keys).
Usage: python3 run_speech_tests.py [note.wav]   (default: synthetic Casio-like middle C; pass a clip of a real C press)
Needs espeak-ng (apt install espeak-ng). Exit code 1 if a check fails."""
import os, sys, json, shutil, subprocess, tempfile, pathlib
from concurrent.futures import ThreadPoolExecutor
HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path(os.environ.get('APP') or HERE.parent / 'index.html')  # APP=old.html compares an older version
TEXT = ('Poglej, tukaj sta dve črni tipki. Levo od njiju je bela tipka, to je ce. '
        'Daj palec nanjo in pritisni. Bravo, zdaj pa še enkrat, malo močneje.')
VOICES = {'male low': ['-v', 'sl+m3', '-p', '30', '-s', '160'], 'male': ['-v', 'sl', '-s', '150'],
          'female': ['-v', 'sl+f3', '-p', '70', '-s', '150'], 'female high': ['-v', 'sl+f4', '-p', '95', '-s', '140']}
note = sys.argv[1] if len(sys.argv) > 1 else 'synth:60'
if not shutil.which('espeak-ng'):
    print('espeak-ng not installed: speech tests skipped'); sys.exit(0)

def case(tmp, voice, scen):
    sp = pathlib.Path(tmp) / f"{voice.replace(' ', '_')}.wav"
    if not sp.exists(): subprocess.run(['espeak-ng', *VOICES[voice], '-w', str(sp), TEXT], check=True)
    f = pathlib.Path(tmp) / f"{voice.replace(' ', '_')}_{scen}.wav"
    subprocess.run([sys.executable, str(HERE / 'make_speech_wav.py'), str(f), scen, str(sp), note], check=True, capture_output=True)
    out = subprocess.run([sys.executable, str(HERE / 'speech_test.py'), str(APP), str(f), '0'], capture_output=True, text=True, timeout=240).stdout
    r = json.loads(out.strip().splitlines()[-1]); st = r['state']
    want = (0, 0) if scen == 'speech' else (1, 0)
    ok = (st['idx'], st['wrong']) == want and not r['errors'] and (scen != 'speech' or not r['heard'])
    return ok, f"{'PASS' if ok else 'FAIL'}  {voice:12} {scen:7} step {st['idx']} wrong {st['wrong']}  heard {' '.join(h[1] + '@' + str(h[0]) for h in r['heard']) or '-'}"

with tempfile.TemporaryDirectory() as tmp:
    for v in VOICES: subprocess.run(['espeak-ng', *VOICES[v], '-w', str(pathlib.Path(tmp) / f"{v.replace(' ', '_')}.wav"), TEXT], check=True)
    jobs = [(v, s) for s in ('speech', 'during', 'after') for v in VOICES] + [('female', 'note')]
    with ThreadPoolExecutor(int(os.environ.get('JOBS', 4))) as ex:
        res = list(ex.map(lambda j: case(tmp, *j), jobs))
for ok, line in res: print(line)
fails = sum(not ok for ok, _ in res)
print('all passed' if not fails else f'{fails} failed'); sys.exit(1 if fails else 0)
