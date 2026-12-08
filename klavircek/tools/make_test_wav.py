"""Make a synthetic keyboard recording to test pitch detection.
Usage: python3 make_test_wav.py out.wav [quiet|loud]"""
import sys, wave
import numpy as np

SR = 48000
SEQ = [67, 69, 67, 64, 67, 69, 67, 64, 74, 74, 71, 72, 72, 67]  # Silent Night, part 1


def note(m, quiet, dur=0.6):
    f = 440 * 2 ** ((m - 69) / 12)
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 4) * np.minimum(1, t / 0.005)
    # mini speaker: weak fundamental, strong harmonics
    harm = [(1, .35), (2, 1), (3, .7), (4, .4), (5, .3), (6, .15)] if quiet else [(1, 1), (2, .6), (3, .35), (4, .2)]
    y = sum(a * np.sin(2 * np.pi * f * h * t + h) for h, a in harm) * env
    return np.concatenate([y, np.zeros(int(SR * 0.08))])


out = sys.argv[1] if len(sys.argv) > 1 else "test.wav"
quiet = (sys.argv[2] if len(sys.argv) > 2 else "quiet") == "quiet"
y = np.concatenate([np.zeros(SR)] + [note(m, quiet) for m in SEQ] + [np.zeros(SR * 3)])
y = y / np.abs(y).max() * (0.0025 if quiet else 0.5)
if quiet:
    y += np.random.default_rng(2).normal(0, 0.0004, len(y))
with wave.open(out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((y * 32767).astype(np.int16).tobytes())
print("wrote", out)
