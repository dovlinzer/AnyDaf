# iTalmud demo video

A 45-second demo of the Illustrated Talmud website (Bava Metzia 3, the example outline), in 16:9 and 9:16.

1. `node capture/scenes.mjs [1 2 3 4 5]` records the takes from the live site with Playwright (system Chrome,
   1600x900 at 2x, DevTools screencast -> `public/clips/s*.mp4`). A cursor is drawn into the page.
2. `src/cut.ts` is the edit: which stretches of each take play and how fast, the camera keyframes for each
   format (in the page's CSS pixels), and the captions. `src/Demo.tsx` draws it (title card, scenes, end card).
3. `npm run render:wide` / `npm run render:tall` -> `out/`. `npm run studio` to preview.

The 9:16 version is reframed from the same web takes (no phone recording). `capture/phone.mjs` records the
phone layout, unused. Takes, renders and stills are gitignored; re-record if the site changes.

## 90-second version
`node capture/scenes90.mjs [1-6]` records takes L1-L6 (L6 is Hullin 88a's word lookups); each take's click and scroll times go to `public/clips/<take>.marks.json`. The edit is `src/cut90.ts` (captions per segment); render with `npm run render90:wide` / `npm run render90:tall`.

## Narration
Script: `voice/SCRIPT.md` (from `voice/script.json`). The draft track is the Mac's voice; `python3 voice/import.py <folder>` brings in recordings named title, s1..s6, end (trims silence, evens loudness). `npm run render90v:wide` / `render90v:tall`; a scene too short for its line slows to fit (`fitToVoice` in src/cut.ts).

## Calm cuts (2 min, 90 s, 60 s, three 30 s)

The first cuts played the takes at up to 3.6x. The calm cuts use one short take per feature, recorded slowly
(`capture/beats.mjs`: outline, summary, chart, illustration, reference, sages, quiz, fillchart, textsync,
linesync, dafpage, words) and played at 1.05x–1.25x, with one caption per feature.

    npm run beats          # record the takes, then gather their timings into src/beats.gen.json
    npm run rendercalm     # silent: calm120, calm60, calm30study, calm30reference, calm30practice, each 16:9 and 9:16
    npm run rendercalmv    # the same, narrated
    npm run rendercalmv -- calm30study calm60      # just these (or --skip calm120; --only 16x9 for one format)
    npm run chapters calm120 [videos...]   # chapter list (out/calm120.chapters.txt), embedded in any videos given

The 2-minute cut (`calm120`, `features: true` in `CALM`) puts a Features card before each feature: the list so
far, with the new line fading in, and the whole list once more at the end (`src/pieces.ts` lays out the pieces;
`FeaturesCard` in `src/Demo.tsx`). Each feature is a chapter, starting at its card: `rendercalm` embeds them in the
2-minute videos, and `out/calm120.chapters.txt` is the list for a YouTube description. Narration for it:
`voice/calm120/SCRIPT.md` (the `f` lines go over the Features cards, which stretch to fit), then
`python3 voice/import.py <folder> --edit calm120` and `npm run rendercalmv`.

Each take logs where the camera should look (`L.focus(...)`, saved as `<clip>.cam.json`); `src/calm.ts` turns
that into the camera (16:9 zooms in only on a small target; 9:16 stays at most 620 px wide so the text is
readable on a phone). The cuts are lists of beat names in `CALM` (`name@from-to` plays part of a take), so a
new cut is one line.

Narration for calm90: `voice/calm90/SCRIPT.md`. Record title, s1 … s10, end, then
`python3 voice/import.py <folder> --edit calm90` and `npm run rendercalmv`.

## Round 2 (December 2026)

The site changed (sugya diagrams, links in the text, layouts, Settings tabs, help), so the takes were redone.
`SHOTLIST.md` is the plan: feature clips (30–60 s), a ~90 s overview with voiceover, and a 4–5 min tour in
chapters, all ending on *Illustrated. Interactive. In reach.*

    node capture/round2.mjs                 # all takes -> public/clips/R_*.mp4 (+ .marks.json, .cam.json)
    node capture/round2.mjs diagrams links  # just these

Takes: opening, chart, illustration, diagrams, links, words (Hullin 88a), sources, listen, layouts, quiz,
resources, help. All on Bava Metzia 3 (Example) except words.

Feature clips (silent, one caption per beat, ending on *Illustrated. Interactive. In reach.*): `FEATURE_CLIPS` in
`src/calm.ts` (f1study, f2diagrams, f3links, f4words, f5listen, f6layouts, f7practice). After re-recording, run
`node capture/collect.mjs`, then `node tools/render.mjs --silent f1study f2diagrams ...` -> `out/italmud-<clip>-<fmt>.mp4`.

The 90-second overview (`overview` in `src/calm.ts`) is narrated: script `voice/overview/SCRIPT.md` (lines in
`voice/overview/lines.json`). The current track is a draft in the Mac's voice (Samantha). Record the real lines, then
`python3 voice/import.py <folder> --edit overview` and `node tools/render.mjs overview`. The end card's word timing is
set by hand in `public/voice/overview/durations.json` (`end_beats`); recheck it after a new recording.

The daf at the center (`dafcenter`, ~2:15, silent with captions): takes `capture/dafalone.mjs` (A_*: the classic
page, Ein Mishpat, Torah Or on Bava Metzia 2a, Mesoret HaShas, a Tosafot reference, a sage, a term and a coin on the
printed page, then the Outline and Visuals windows with a sugya diagram clicked down its columns). Render:
`node tools/render.mjs --silent dafcenter`. The recorder now deletes each take's raw frames after encoding (they ran
to ~1 GB a take and filled the disk).

The daf-at-the-center video uses the B_ takes (the daf at 250%, chosen 2026-12-03): record them with
`DA_ZOOM=2.5 DA_PREFIX=B node capture/dafalone.mjs print ein verse shas tosafot links`; outline and visuals stay A_.
Narration script: `voice/dafcenter/SCRIPT.md`.
