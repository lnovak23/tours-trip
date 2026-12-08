# Klavirček

Piano practice web app for Luka's child on an iPad. The child plays a real keyboard, the iPad listens through the microphone, shows the next note and moves on when the right key is heard. Main goal: learning Silent Night (Sveta noč) with correct right-hand fingering.

Live: https://lnovak23.github.io/tours-trip/klavircek/ (GitHub Pages of this repo, deploys about 1 minute after a push to main).

## Hardware

- Keyboard: Casio SA-80. 44 mini keys, built-in speakers, headphone/output mini jack. No MIDI and no USB, so input can only be audio (microphone, or a cable from the headphone jack into the iPad).
- iPad with Safari, app added to the Home Screen.

## Files

- `index.html`: the whole app in one file (HTML, CSS, JS). No build step.
- `tools/make_test_wav.py`: makes a synthetic recording of keyboard notes (quiet or loud, with noise).
- `tools/make_hard_wav.py`: harsher synthetic recording (reverb, noise, hum, clicks, AGC, a wrong note, noise only).
- `tools/run_tests.py`: the regression suite; also runs in GitHub Actions (`.github/workflows/klavircek-tests.yml`) on every push touching `klavircek/`.
- `tools/mic_test.py`: runs the app in headless Chromium with that WAV as a fake microphone and prints every note the app accepted.
- `tools/screenshot.py`: screenshots the home screen and a lesson.

## How the app works

- Lessons are in `LES`. Silent Night is `SN`: each phrase is `[notes, durations, lyric, fingering]`. A fingering token `3>E` means: before this note, move the hand so the thumb is on E, then play with finger 3.
- Silent Night lessons (`xm:1`) use a Christmas theme: night sky, snow, a tree whose lights turn on note by note, star and "Vesel božič!" at the end.
- The finger number is shown on the target key, above each note on the staff, and on a drawn right hand (finger 1 to 5) with the current finger in red.
- Slovenian is the default (note names C D E F G A H), English toggle.
- Only the pitch class is checked, not the octave.
- Jingle Bells (`JB`, right hand in C position, lessons 10 and 11). The eighth notes of bar 6 are simplified to quarters, so no same-note repeat is faster than 300 ms.
- Silent Night phrases have an optional 5th field: the Slovenian lyric (Jakob Aljaž, public domain). Only the first two lines are filled in; the rest fall back to "Del a od b".
- Free play "Kaj slišiš?" (`free`), calibration (`calibrate`, runs once on the first tap of the home mic button), practice log (`pk-log`, last 60 days), rhythm hints (`pk-rhy`, never counted as mistakes), grace period after a hand move (2.5 s) and at the first note (1.5 s).
- Parent panel: tap "za starše" in the footer (log, sensitivity, rhythm toggle, help for cable and Guided Access, diagnostics).
- Update check: on start and when the app comes back to the front it fetches index.html and compares `const VER`; a green button reloads with `?v=N`.

## Pitch detection

- `getUserMedia` with echoCancellation and noiseSuppression off, autoGainControl on. The AudioContext is created after the stream is granted (iOS Safari otherwise can deliver silence). If it then stays suspended or silent for 1.5 s, a big "Tapni tukaj" button rebuilds it inside a tap (`wire()`, `#tap`).
- McLeod pitch method (`detect`) on the newest 2048 samples of a 4096-sample buffer. Clarity must be at least 0.55; the note the lesson expects is accepted from 0.45.
- Level threshold follows the room's noise floor (`floor`, `track`, `thr`); the Sensitivity slider (1 to 10) scales it.
- Accept: the expected note needs 2 of the last 3 frames; a wrong note needs 3 of 3 (so noise is rarely punished as a mistake).
- Re-arm after an accept (160 ms refractory): silence, an onset (level over the newest 1024 samples at least 2x its minimum 40 to 130 ms earlier), or a different pitch class. After an onset, pitch frames are ignored for 60 ms (the window still holds the old note); if the level falls back below 40% of the onset peak it was a click.
- Same note again (D D, C C): at least 300 ms after the last accept and at least 60% as loud. The Casio SA-80 has no touch response, so a weaker repeat is the old note's tail.
- Diagnostics: tap the version line on the home screen. Shows audio state, level, noise, threshold, clarity, pitch, and records 15 s of exactly what the app hears as a WAV (Send button uses the iPad share sheet).

## Status (8 Dec 2026)

- v8 confirmed on the real iPad with the Casio (8 Dec 2026): the lesson advances one step per key press. v9 adds the improvements listed above. A real Voice Memos recording of the Casio at the iPad (kept in the project files, not in this public repo) is loud and clean: notes 20 to 100x above the room noise, fundamental present, in tune. Detection was never the reason the app did not advance; v7 double-counted almost every note on it (legato: the next press arrives while the analysis window still holds the previous note). v8 detects the white-key scale and the black keys from that recording once each.
- Likely reason it did not advance on the iPad: audio not flowing in the app (suspended AudioContext, mic permission of the Home Screen app, or an old cached version). v8 makes this visible (tap button, diagnostics) and fixable.
- Test set: `tools/make_test_wav.py` (quiet, loud) and `tools/make_hard_wav.py` (reverb, noise, hum, clicks, AGC, a wrong note, noise only). Expected: each Silent Night note once, the wrong note reported as itself, nothing on noise only. At 0 dB SNR one repeated D can be missed.
- Fallback if the microphone stays unreliable: cable from the Casio PHONES/OUTPUT jack into the iPad (3.5 mm TRS to TRRS, or a USB-C/Lightning adapter with mic input), keyboard volume low.

## Caching on the iPad

A Home Screen web app keeps the old version. To update: delete the icon, open the URL with `?v=N` in Safari, check the version at the bottom, add it to the Home Screen again. Bump `const VER` on every release (the update check depends on it).

## Conventions

- Keep everything in `index.html`, no frameworks.
- Before pushing: `node --check` on the extracted script, then `python3 tools/run_tests.py` must pass.
- The mic_test hook replaces the string `if(armed&&stable){armed=false;`: keep it intact.
- In the cloud container pip's Playwright wants a newer browser than the preinstalled one: run with `CHROMIUM=/opt/pw-browsers/chromium`.
- Commit messages in English; the user writes in Slovenian.
