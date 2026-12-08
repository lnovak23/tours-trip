# Klavirček

Piano practice web app for Luka's child on an iPad. The child plays a real keyboard, the iPad listens through the microphone, shows the next note and moves on when the right key is heard. Main goal: learning Silent Night (Sveta noč) with correct right-hand fingering.

Live: https://lnovak23.github.io/tours-trip/klavircek/ (GitHub Pages of this repo, deploys about 1 minute after a push to main).

## Hardware

- Keyboard: Casio SA-80. 44 mini keys, built-in speakers, headphone/output mini jack. No MIDI and no USB, so input can only be audio (microphone, or a cable from the headphone jack into the iPad).
- iPad with Safari, app added to the Home Screen.

## Files

- `index.html`: the whole app in one file (HTML, CSS, JS). No build step.
- `tools/make_test_wav.py`: makes a synthetic recording of keyboard notes (quiet or loud, with noise).
- `tools/mic_test.py`: runs the app in headless Chromium with that WAV as a fake microphone and prints every note the app accepted.
- `tools/screenshot.py`: screenshots the home screen and a lesson.

## How the app works

- Lessons are in `LES`. Silent Night is `SN`: each phrase is `[notes, durations, lyric, fingering]`. A fingering token `3>E` means: before this note, move the hand so the thumb is on E, then play with finger 3.
- Silent Night lessons (`xm:1`) use a Christmas theme: night sky, snow, a tree whose lights turn on note by note, star and "Vesel božič!" at the end.
- The finger number is shown on the target key, above each note on the staff, and on a drawn right hand (finger 1 to 5) with the current finger in red.
- Slovenian is the default (note names C D E F G A H), English toggle.
- Only the pitch class is checked, not the octave.

## Pitch detection (the open problem)

- `getUserMedia` with echoCancellation and noiseSuppression off, autoGainControl on. The AudioContext is created after the stream is granted (iOS Safari otherwise can deliver silence).
- McLeod pitch method (`detect`) on a 4096-sample window, clarity must be at least 0.55.
- Level threshold follows the room's noise floor (`floor`, `track`, `thr`); the Sensitivity slider (1 to 10) scales it.
- A note is accepted when 2 of the last 3 frames agree on the pitch class. After an accept there is a 160 ms refractory period; re-arming needs silence, a decay then rise, a sudden level jump (new key press) or a different note. Repeated notes (D D, C C) depend on this.

## Status (8 Dec 2026)

- v7 is live (version shown at the bottom of the home screen).
- In the synthetic tests (quiet, noisy, weak fundamental like a mini speaker, and loud) all 14 notes of Silent Night part 1 are accepted once each, in order.
- On the real iPad with the Casio the app did NOT advance up to v5: the green meter moved only slightly. v6/v7 (adaptive threshold, AGC on) were not yet confirmed on the real device.
- Next step: a Voice Memos recording from the iPad at the playing position (2 s silence, then C D E F G, then the first line of Silent Night). Convert it to WAV (`ffmpeg -i rec.m4a -ac 1 -ar 48000 rec.wav`) and run `python3 tools/mic_test.py rec.wav` to tune detection on the real sound.
- Fallback if the microphone stays unreliable: cable from the Casio PHONES/OUTPUT jack into the iPad (3.5 mm TRS to TRRS, or a USB-C/Lightning adapter with mic input), keyboard volume low.

## Caching on the iPad

A Home Screen web app keeps the old version. To update: delete the icon, open the URL with `?v=N` in Safari, check the version at the bottom, add it to the Home Screen again. Bump the version label (`' · vN'` in `home()`) on every release.

## Conventions

- Keep everything in `index.html`, no frameworks.
- Before pushing: `node --check` on the extracted script, then `python3 tools/mic_test.py` must accept every note once.
- Commit messages in English; the user writes in Slovenian.
