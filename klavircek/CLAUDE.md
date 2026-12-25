# Klavirček

Piano practice web app for Luka's child on an iPad. The child plays a real keyboard, the iPad listens through the microphone, shows the next note and moves on when the right key is heard. Main goal: learning Silent Night (Sveta noč) with correct right-hand fingering.

Live: https://lnovak23.github.io/tours-trip/klavircek/ (GitHub Pages of this repo, deploys about 1 minute after a push to main).

## Hardware

- Keyboard: Casio SA-80. 44 mini keys, built-in speakers, headphone/output mini jack. No MIDI and no USB, so input can only be audio (microphone, or a cable from the headphone jack into the iPad).
- iPad with Safari, app added to the Home Screen.

## Files

- `index.html`: the whole app in one file (HTML, CSS, JS). No build step.
- `sw.js`: offline copy (v19). Network first (4 s), then the stored copy; requests with `?chk=` (update check) are never intercepted. `fonts/`: Fredoka (OFL), served locally.
- `tools/faults_test.py`: the faults found in the review of v18 must stay fixed (direction, lost microphone, stars, log, undo, set-up, offline).
- `tools/make_test_wav.py`: makes a synthetic recording of keyboard notes (quiet or loud, with noise).
- `tools/make_hard_wav.py`: harsher synthetic recording (reverb, noise, hum, clicks, AGC, a wrong note, noise only).
- `tools/run_tests.py`: the regression suite; also runs in GitHub Actions (`.github/workflows/klavircek-tests.yml`) on every push touching `klavircek/`.
- `tools/mic_test.py`: runs the app in headless Chromium with that WAV as a fake microphone and prints every note the app accepted.
- `tools/screenshot.py`: screenshots the home screen and a lesson.
- `tools/make_speech_wav.py`, `tools/speech_test.py`, `tools/run_speech_tests.py`: a parent talking next to the iPad (espeak-ng, Slovenian, four voices), with and without one key press, played into "Find middle C". Speech alone must not move the lesson or add a mistake; a press during or 0.3 s after speech must move it by exactly one. Pass a WAV clip of a real key press to test with a real Casio sound.
- `tools/ui_test.py`: plays the app by touch (lesson 1 start to end, wrong key, hand move, repeated note, example phrase, free play, reload, English, data saved by older versions, listening log).
- `tools/run_held_tests.py` also has v16 cases: quick taps of one key and fast-fading notes (`make_held_wav.py` decay 6, close to the real Casio), and lesson 2 with analysis 30 times a second (`LOOP_MS` 33).

## How the app works

- v11 redesign (Dec 2026), for a 7 to 8 year old who has never played: the start screen has one big "Start here / Next lesson" card with a picture of the keys and hand, a one-time parent card for the microphone, and the lessons as small tiles in three groups. The next lesson is the first without stars (`pk-last` remembers the last opened one).
- Lesson screen, top to bottom, fixed layout: progress, lyric, staff, coach row (note card with finger badge, feedback line, action line "Play C with your thumb (1)", hint line, "I hear" circle), keyboard SVG E3 to G5 with the right hand drawn from above (thumb left, fingertips on the keys, current finger red), example and restart buttons.
- Every coloured mark also has a shape or text: target key = thick ring + pill with the letter + finger number on the fingertip; right = ✓, wrong = ✕, example = ♪. Landmark: the black-key group that finds the note gets an amber outline (2 black keys for C D E, 3 for F G A H).
- Support by lesson (`level`): 1 (lessons 1 to 3) landmarks and all key names; 2 (lessons 4, 5) landmarks at the first note, after a hand move and after a mistake; 3 (Christmas) key names only on the target and on C. A wrong note always brings the landmark back and says which way: "C is one key to the left".
- Hand positions per note come from the fingering (`buildHands`); a hand move is announced one note early (dashed thumb "✋1" above the key it goes to), then the hand slides there (no slide with reduced motion).
- Microphone off or denied: chip says "Play on the screen", the target ring pulses, the first hint says to tap the key with the arrow.
- Lessons are in `LES`. Silent Night is `SN`: each phrase is `[notes, durations, lyric, fingering]`. A fingering token `3>E` means: before this note, move the hand so the thumb is on E, then play with finger 3.
- Silent Night lessons (`xm:1`) use a Christmas theme: night sky, snow, a tree whose lights turn on note by note, star and "Vesel božič!" at the end.
- The finger number is shown on the target key, above each note on the staff, and on a drawn right hand (finger 1 to 5) with the current finger in red.
- Slovenian is the default (note names C D E F G A H), English toggle.
- Only the pitch class is checked, not the octave. Exception (v19): lesson 1 asks for middle C, so another C is not counted there (and is no mistake); after three of them the child is let on and the end card says only "C je najden". The octave comes from the global `micM` (null when only the note name is certain, then nothing is refused).
- Lessons have a stable `id` (v19). Stars, `pk-last` and the listening log use it, never the position in `LES`. A new lesson needs its own `id` and a group `g`; old numeric stars are moved by `OLD`.
- Jingle Bells (`JB`, right hand in C position, ids `jb1`, `jb`). The eighth notes of bar 6 are simplified to quarters, so no same-note repeat is faster than 300 ms.
- Silent Night phrases have an optional 5th field: the Slovenian lyric (Jakob Aljaž, public domain). First stanza filled in (source: svobodnaslovenija.com.ar).
- Free play "Kaj slišiš?" (`free`), calibration (`calibrate`, runs once on the first tap of the home mic button), practice log (`pk-log`, last 60 days), rhythm hints (`pk-rhy`, never counted as mistakes), grace period after a hand move (2.5 s) and at the first note (1.5 s).
- Parent panel: tap "za starše" in the footer (log, sensitivity, rhythm toggle, help for cable and Guided Access, diagnostics).
- Update check: on start and when the app comes back to the front it fetches index.html and compares `const VER`; a green button reloads with `?v=N`.

## Pitch detection

- `getUserMedia` with echoCancellation and noiseSuppression off, autoGainControl on. The AudioContext is created after the stream is granted (iOS Safari otherwise can deliver silence). If it then stays suspended or silent for 1.5 s, a big "Tapni tukaj" button rebuilds it inside a tap (`wire()`, `#tap`).
- The analysis runs on its own timer (`setTimeout(loop,LOOP_MS)`, 15 ms), not on screen frames: Safari in Low Power Mode draws 30 frames a second, and at that rate v15 counted only half of the real Casio scale (the 5-frame steady rule never filled). The harmonics path needs 3 frames, the pitch path still 5 (3 let synthetic speech through at 30/s).
- McLeod pitch method (`detect`) on the newest 2048 samples of a 4096-sample buffer. Clarity must be at least 0.55; the note the lesson expects is accepted from 0.45.
- Level threshold follows the room's noise floor (`floor`, `track`, `thr`); the Sensitivity slider (1 to 10) scales it.
- Speech (v11): a voice was accepted as notes because any pitch with clarity 0.45 to 0.55 that matched the expected pitch class (any octave) counted after 2 frames; a talking parent finished "Find middle C" alone and added up to 37 wrong notes in the simulation. Now a note counts only when it is steady and in tune: pitch range within 15 cents, mean within 25 cents of a key, spectrum unchanged (correlation 0.9) for 110 ms (wrong notes 200 ms), at least 5 frames. Pitches below A3 (adult speech) are ignored.
- Second path for the expected note only (`harmFrame`, `harmSteady`): its harmonics in the analyser spectrum (Blackman, 4096) must sit still (within 20 cents of each other, within 15 cents of the tuned pitch, not getting louder) for 110 ms, including the 1st or 2nd harmonic. This finds a key while someone talks over it. It is skipped when another note is clearly being played.
- After a new press of the same key the measurement restarts 50 ms after the onset; a new, different note keeps its measurement (legato stays fast). When the lesson wants the same note again, an onset only counts if that note's own harmonics jump up 1.6x within 200 ms (`needH`), so a syllable over a held note is not a second press.
- Re-arm after an accept (160 ms refractory): silence, an onset (level over the newest 1024 samples at least 2x its minimum 40 to 130 ms earlier), or a different pitch class that started after the last counted note (`newer`: its harmonics 2 to 5 at least 2.5x what they were in the spectrum saved at that accept, `accDb`). v12 fix: in v11 a held key that kept ringing (beating strings) or a neighbouring key held with it re-armed the lesson, so the app played C D E D E by itself, and a ringing C counted as G (G's 2nd and 4th harmonics are C's 3rd and 6th). After an onset, pitch frames are ignored for 60 ms (the window still holds the old note); if the level falls back below 40% of the onset peak it was a click.
- Same note again (D D, C C): at least 300 ms after the last accept and at least 60% as loud as the previous press's attack peak (v12: the peak is taken from the onset, not from the already decaying level at accept). An onset of the same key must also be fast: level at least 1.8x its minimum 20 to 50 ms earlier, so beating of a held key is not a new press. A 70% rule instead of this made the 3 dB noise test flaky. When the lesson wants a different note, a repeat of the last one needs 80% (it would be marked wrong, so a swelling held key must not pass). The Casio SA-80 has no touch response, so a weaker repeat is the old note's tail.
- Diagnostics: tap the version line on the home screen. Shows audio state, level, noise, threshold, clarity, pitch, and records 15 s of exactly what the app hears as a WAV (Send button uses the iPad share sheet).

## Listening log (v16)

- Parent panel, "Dnevnik poslušanja": Send shares a text log plus a WAV of the last 25 s of the last lesson through the iPad share sheet (Mail, AirDrop); without share support it downloads. Clear empties it.
- Log lines (`lg`, kept in localStorage `pk-lglog`, last 4000 lines over sessions): lesson start with its notes, mic start/errors, app hidden/visible, every 10 s `stat` (analysis steps and screen frames per second, audio state, noise, threshold, step, expected note), each press (`press`), each counted note (✓/✗, expected, path pitch/harmonics, what armed it: silence, onset, newnote), and one `sound` line per sound with the notes heard, peak, longest steady run and the reasons it did not count (codes listed in the file header).
- Frame trace: every analysis step with sound in the last 25 s (level, note and cents, clarity, armed/steady, reason). Frozen with the audio when a lesson is left (`lgFreeze`).
- During a lesson the parent taps the "Slišim" circle to write `PARENT MARK n` at the moment a right note was not counted.
- Read a log: find the PARENT MARK lines and the `sound ... NOT COUNTED` lines before them; the WAV can be played into the app with mic_test.py.

## Teaching features (v20)

- Help fades with success (`stageOf`, `hideLv`): `pk-good` counts 3-star finishes per lesson (under 2 stars takes one off). From 2: no frame, tint or letter above the key. From 4: also no letter, finger or note colour, only the note. Full help stays at the first note, at a hand move and after a mistake, and returns after 4 s (`armHelp`). Not in lesson 1. Switch in the parent panel (`pk-fade`).
- Day's practice (`day`, `pk-day`): warm-up (cde or pet), known song with the fewest stars, next new lesson, something for fun. On the first days two new lessons and fun. After about 10 minutes only the fun step is left. "Next" on the end card follows the plan. `pk-when` keeps the date and stars of the last play per lesson.
- Bridging lessons `most1` (before Silent Night part 1) and `most2` (before part 3); `ex:1` = exercise, not a song; `lv` overrides the help level of the group.
- Staff: `page()` cuts a phrase into even pages of up to 7 notes; the page stands still and the ring moves.
- Less text: after the first right note the feedback row shows only ✓ (the circle names the key), the tip of a line stands only at its first two notes. The finger to play is blue, red means wrong.
- Voice button: the parent's recording (IndexedDB `klavircek`, store `v`, key `id-lang`, only on that iPad) at the start of a lesson, otherwise the iPad's voice. Hidden if there is neither. The microphone pauses meanwhile (`quietUntil`).
- No key for 10 s: calm words; 20 s: "is the keyboard on?" or "one key at a time" when there was sound (`soundT`).
- Echo game (`game`, `echo*`) and concert (`conc`, `conc*`) run with `free=true`; `tgtM()` tells the detection which key to expect. A concert never shows mistakes: `concNote` skips over notes the microphone missed, the end compares what was heard with the song (`alike`, 0.75) and gives a heart (`pk-heart`).
- The language button is in the parent panel, with "Kako pomagam".
- Tests: `tools/learn_test.py` (add a folder name to save screenshots), `tools/concert_mic_test.py`.

## Status

- 25 Dec 2026, v20: the ten teaching proposals from the review (section above; Luka: "Implementiraj vse"). Headless Chromium only, not yet on the iPad. Open: Slovenian folk songs (melodies need a checked source).

- 25 Dec 2026, v19: Luka had 50 agents review v18 and asked for every fix. Fixed: direction after a mistake uses the key really heard (`micM`, `octD`), not the nearest octave; a microphone ended by the iPad (`live`) is asked for again and the chip says "Ne slišim"; set-up uses the median room level and never goes below sensitivity 5 (v18 gave 1 for a loud, healthy keyboard; saved values up to 3 are put back to 5 once, `pk-sens19`); "first move your hand" only at a real move; hints per phrase (6th field of a phrase); the next-move mark no longer covers the letter; free play draws sharps and flats and marks no wrong key; start picture uses the lesson's hand; stars in proportion to the number of notes (`starsFor`, none for random keys); the end card timer is cancelled on leaving; log in local days, mistakes kept on restart and when the app is closed; 5 s undo for "Od začetka"; offline copy and local font. Tested in headless Chromium (touch, simulated microphone, real Casio C4 and C5 clips), not yet on the iPad.

- 23 Dec 2026, v18: Luka: in use it was not clear when the hand has to move. Now the moment itself is loud (`moveDir`): the text block turns yellow with "Premakni roko desno!" (which way, then thumb key and note), a yellow shadow stays where the hand was, an arrow points the way and the hand shows the move three times (`mvAnim`; no motion with reduced motion). One note early the hint is yellow; on the staff a dotted line stands before every note with a move. All of it goes away with the right note. Headless Chromium only, not yet on the iPad.
- v18 drawing cost: listening and drawing share one thread, so drawing must stay light. The hand is its own SVG layer (`#handv`, moved with a pixel transform) and labels/effects are in `#topv`, so moving the hand does not redraw the keyboard. Text sizes are measured once per lesson (`warm()`, cache `fitC`); per-note texts are set in `coach()`.
- v18 detection fix (CI: "wrong note F" counted D D D; v17 does it too, 1 of 9 local runs at CI's rate of about 50 analyses a second): the tail of the first D dipped below the threshold, which re-armed the lesson, and the same tail was then accepted as the repeat (65% of the press, limit 60%). The real second press became a third D. Now, after re-arming by silence (`armSil`), the current level counts only if the note rose at least 1.5x since then (`nowLv`). Measured: real repeats 2.1x or more, the false one 1.2x.
- Known weak spot, open: when the analysis runs only about 40 times a second or less, the "hard 3 dB" clip sometimes loses a repeated key. Same load, same run: v17 15/18, v18 16/18. Two fixes were tried and dropped: evaluating onsets between steps broke short taps and playing while someone talks (0/5); a denser level history helped the noisy clip (25/28 against 15/28) but let a false note through during speech in 2 of 12 runs (v18 0 of 8 in the runs beside it).
- 23 Dec 2026, v17: visual review of all 14 lessons (Luka: fix everything, make the hand look premium). New hand (`handSvg`): closed finger outlines around their own axis, skin gradient, nails, creases, shadow; no SVG filters (slow on the iPad). A finger on a black key now reaches it (`handB`, `blk`). Fixes: Christmas end card text was white on white (`.ov` resets the theme colours); "Tap the key" stayed after the microphone turned on (`micHint`); the key for the next hand move shows its letter (`.wl.mv`); coach text rows have a fixed height and the text shrinks to fit (`fit`), so the keyboard never moves; 7 bigger notes on the staff instead of 10; white pill arrow on the Christmas background; black keys as a target are pink (were grey); one microphone state on the start screen; portrait phone layout. Tested in headless Chromium only, not yet on the iPad.
- 10 Dec 2026, v16: Luka: Gala plays the right note and the app often does not count it. Found with the real Casio recording: (1) analysis tied to screen frames, at 30 frames a second half the notes were lost; now on its own timer, harmonics path needs 3 frames; (2) a repeated note after silence was compared with the previous press's attack using the already decayed level (`repeatQuiet`): now the loudest level since re-arming (`armPk`), if it is at least twice the level at re-arming (a real new attack, not a swell after a dip in a ringing tail); (3) a real Casio note falls below 40% of its attack within about 170 ms, so the knock rule dropped repeated presses (`clickDrop`): now only when no steady pitch has been heard for 40 ms. Added the listening log. Not yet checked on the iPad.
- 10 Dec 2026, v15: Luka asked for print letters so Gala can read more easily. In Slovenian first grade "tiskane črke" means capital print letters, so the child's text is shown in capitals (`body.caps`: CSS `text-transform:uppercase`, buttons inherit it). The parent card on the start screen and the parent panel stay in normal case. Switch in the parent panel: "Velike tiskane črke za otroka" (`pk-caps`, on by default). Font stays Fredoka (wide, rounded, covers Č Š Ž). Lesson titles keep "1. del" together (no-break space). ui_test reads text with `caps` removed, so checks compare the text as written. Before/after: docs/v15.
- 9 Dec 2026, v14: lesson screen resized for a 7-year-old after Luka's iPad photo (keyboard used about half the width). Landscape: big note card, instruction and staff share one row, Listen/Again sit in the title bar, the keyboard takes all remaining height. Each lesson shows only its own range (`lessonKeys`: 2 white keys around the notes, at least 14 white keys lying, 12 standing; free play keeps E3 to G5), so keys are about 70 px wide instead of 49. Black keys 32 wide (were 38); the target outline (`ringSvg`) follows the visible part of a white key; stronger target tint; bigger finger numbers and note names on the staff (10 notes shown).
- 9 Dec 2026, v13: song "Majhen deček" (Czech carol, Slovenian words A. Pesek, from Luka's printed sheet, verse 1) as lessons 11 to 13, moved from D major to C so only one black key (B flat, finger 4) is left. Notes may now carry a flat or sharp after the letter (`Bb4`); the staff draws the sign. English name of pitch class 10 is B♭.
- 9 Dec 2026, v12: Luka saw the app skip notes on the real iPad in lesson 2. Reproduced with held, ringing keys (tools/run_held_tests.py: v11 fails 4 of 6, v12 passes 6 of 6); fixed with `newer` and the attack-peak rule. Landmark frames on the black keys are dashed now, so they do not look like the target key. Simulation only, not yet on the iPad.
- 9 Dec 2026, v11: redesign and speech fix, tested by touch and simulation only (headless Chromium, real Casio clips from the Voice Memos recording, synthetic speech). Not yet tried on the real iPad.

### 8 Dec 2026

- v8 confirmed on the real iPad with the Casio (8 Dec 2026): the lesson advances one step per key press. v9 adds the improvements listed above. A real Voice Memos recording of the Casio at the iPad (kept in the project files, not in this public repo) is loud and clean: notes 20 to 100x above the room noise, fundamental present, in tune. Detection was never the reason the app did not advance; v7 double-counted almost every note on it (legato: the next press arrives while the analysis window still holds the previous note). v8 detects the white-key scale and the black keys from that recording once each.
- Likely reason it did not advance on the iPad: audio not flowing in the app (suspended AudioContext, mic permission of the Home Screen app, or an old cached version). v8 makes this visible (tap button, diagnostics) and fixable.
- Test set: `tools/make_test_wav.py` (quiet, loud) and `tools/make_hard_wav.py` (reverb, noise, hum, clicks, AGC, a wrong note, noise only). Expected: each Silent Night note once, the wrong note reported as itself, nothing on noise only. At 0 dB SNR one repeated D can be missed.
- Fallback if the microphone stays unreliable: cable from the Casio PHONES/OUTPUT jack into the iPad (3.5 mm TRS to TRRS, or a USB-C/Lightning adapter with mic input), keyboard volume low.

## Caching on the iPad

A Home Screen web app keeps the old version. To update: delete the icon, open the URL with `?v=N` in Safari, check the version at the bottom, add it to the Home Screen again. Bump `const VER` on every release (the update check depends on it).

## Conventions

- Keep everything in `index.html` (except `sw.js` and `fonts/`), no frameworks.
- Before pushing: `node --check` on the extracted script, then the suites in `tools/` must pass.
- The mic_test hook replaces the string `if(armed&&stable){armed=false;`: keep it intact.
- In the cloud container pip's Playwright wants a newer browser than the preinstalled one: run with `CHROMIUM=/opt/pw-browsers/chromium`.
- Commit messages in English; the user writes in Slovenian.
