"""Scenario recordings for the speech test: a parent talking next to the iPad, with or without a key press.
Usage: python3 make_speech_wav.py out.wav scenario speech.wav [note.wav|synth:MIDI] [seed]
  scenario: speech (talking only), note (one key press only), during (key press in the middle of talking),
            after (key press 0.3 s after talking stops)
speech.wav: any mono/stereo 16-bit WAV of speech (e.g. from espeak-ng); it is resampled to 48 kHz.
The note is either a WAV clip of one real key press or a synthetic Casio-like tone (synth:60 = middle C)."""
import sys, wave, numpy as np
SR = 48000
out, scen, sp = sys.argv[1], sys.argv[2], sys.argv[3]
src = sys.argv[4] if len(sys.argv) > 4 else 'synth:60'
rng = np.random.default_rng(int(sys.argv[5]) if len(sys.argv) > 5 else 1)

def readwav(fn):
    with wave.open(fn) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    if sr != SR: x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    return x

def synth(m, dur=0.9):
    f = 440 * 2 ** ((m - 69) / 12); t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / 0.004) * (0.6 * np.exp(-t * 6) + 0.4 * np.exp(-t * 1.5))
    harm = [(1, .6), (2, 1), (3, .6), (4, .35), (5, .25), (6, .12)]
    return sum(a * np.sin(2 * np.pi * f * h * t + h) for h, a in harm) * env

def rms(x): return np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2))
import os
speech = readwav(sp); speech = speech / rms(speech) * float(os.environ.get('SPEECH_RMS', 0.04))  # 0.04: talking as loud as the keys
note = synth(int(src[6:])) if src.startswith('synth:') else readwav(src)
note = note / np.abs(note).max() * 0.12                                # peak of a real Casio press at the iPad
lead = 2.0
total = lead + len(speech) / SR + 3.0
y = np.zeros(int(total * SR))
def put(x, t):
    i = int(t * SR); y[i:i + len(x)] += x[:len(y) - i]
if scen != 'note': put(speech, lead)
nt = {'note': lead + 2.0, 'during': lead + len(speech) / SR * 0.5, 'after': lead + len(speech) / SR + 0.3, 'speech': None}[scen]
if nt is not None: put(note, nt)
y += rng.normal(0, 0.0006, len(y))                                     # room noise like the real recording
with wave.open(out, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
print(f'{out} {total:.1f} s note_at={nt}')
