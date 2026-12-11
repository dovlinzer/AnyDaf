<!-- Moved out of CLAUDE.md on 2026-12-07, unchanged. iTalmud website (AnyDafWeb): app.html, renderer, layouts, diagrams, print, read aloud, help, demo video, reference, cross-references, sages chart, games, preview site and deploy. -->

#### AnyDafWeb — design + prototype (2026-09-24)

`AnyDafWeb/DESIGN.md` is the design doc (stack, data tables, routes, sync, pop-outs, renderer
contract, open questions, milestones). Built so far, no Next.js scaffold yet:
- `AnyDafWeb/renderer/outline-renderer.{js,css}` — **the shared renderer** (framework-free,
  scoped under `.ado`): outline, charts, pictures, key-term highlighting, glossary list, and an
  "At a glance" list of section titles, 1–5 levels deep with its own depth control (inline at the top by default, `glance:false` to
  hide; or `AnyDafOutline.glance(el, outline)` for a panel of its own, which is what the web page
  uses on screens ≥1100px wide so the list stays in view while scrolling; highlights and scrolls to
  the entry you're reading). Safe to re-render in place (one click listener per container).
- `AnyDafWeb/prototype/app.html` + `build_prototype.py` — bundles one daf into a single page:
  a text pane (Daf / Gemara / Shiur, default Gemara, right of the outline by default with a
  swap control, language pill א/אA/A) scrolling in step through the `text` anchors; the shiur's
  Gemara quotes map to labels by exact Hebrew match. Pop-out glossary.
  Author decisions 2026-09-24: saved copy of the Bavli text (a `daf_text` table), not live
  Sefaria; link-only access for now.
- Multi-daf version (2026-09-24): `build_prototype.py --out DIR [--source local|supabase]` (`--page-only`: only the page, ~1 s, reusing the dafim of the last
  full build into DIR, saved in `.dafim.json`; for app.html / renderer changes; every build runs `node --check` on each inline script of index.html, reference.html and sages.html (`check_scripts`) and stops without writing index.html if one fails to parse: an unescaped apostrophe in a quoted string once silently hid the whole help script) writes
  `index.html` + `data/<key>.json` (fetched on demand by the picker) + `img/<key>_<amud>.jpg`
  (Vilna pages from AnyTorahWeb's `public/pages.json` Drive ids, resized to 1300px q45, cached in
  `daf-processor/outline/.page_cache/`). Artifacts can't load outside images or call Supabase from
  the viewer's browser, so the images ship as published files and `--source supabase` pulls from
  Supabase at build time (verified identical to the local build).
  The hosted build (`--feedback`, Vercel) no longer bundles the scans (2026-10-20): they load through
  `api/dafImage` like every other daf, since each Vercel deployment keeps a full copy of the site and
  the scans (80 of 119 MB) filled the account's storage. Keep only the latest two deployments.
- `daf-processor/anchor_pass.py` (2026-09-24) added `text` anchors to the 11 test outlines after the
  fact: Sonnet 5, effort medium, batch, $0.26 for 11. Original outlines kept as
  `04_outline_opus55.pre_anchors.json`. The model tended to end a parent on its own first line when
  children followed (4 cases in 2 dafim); `widen_parents()` stretches parents to span their
  children at merge, after which all 11 pass the local checks. Future outlines carry anchors from
  the outline pass itself.
- Contents depth 1–5 (default 2) in the "At a glance" list's own header; it changes only the list,
  never the outline (author: a depth control on the outline itself was confusing). One shared
  setting for both copies of the list (`glanceDepth` / `onGlanceDepth`, `g.setDepth`).
- Reading controls (2026-09-24), all remembered per viewer: AnyTorah-style size sliders at the
  foot of each side (same six steps, Smallest–Largest; the outline's also sizes the contents
  column; the text side's sizes Gemara + shiur, and becomes a Fit–250% zoom for the daf page,
  centered on what is in view; drag the page to pan),
  done with CSS `zoom` on the content, so pane scrolling uses on-screen positions (`posIn`), not
  `offsetTop`; draggable dividers on both edges of the outline column (`--gemw` 22–70% of the
  page, `--railw` 160–420px; double-click resets); Contents button filled when on and placed over
  its column. "At a glance" starts closed (author, 2026-09-29): the Contents column is off and
  the inline list folded until the reader opens them, then remembered (`prefs.rail`,
  `prefs.glanceOpen`; renderer `glanceOpen` / `onGlanceOpen`).
- Phones (≤860px, 2026-09-29): one side at a time. The Daf / Gemara / Shiur switch gains an
  "Outline" button (`.ph`), and `setView()` flips `#main[data-view]`. With "Follow the outline"
  on, `setCurrent` leaves the hidden side alone and each side catches up when shown: to the text,
  the current section's first line; back to the outline, the section of the Gemara/shiur line at
  the top of the text if the reader scrolled it there (`textMoved`), else the current section
  (e.g. after a tap on a line). The bar keeps the daf picker and that switch; the rest folds
  behind an Options button (`#more`, `display:contents` on wide screens). Testing in a collapsed browser pane: animation frames, scroll
  events and smooth scrolls don't run there, so the sync looks broken when it isn't.
- Simpler screen (2026-10-05, author: "too complicated and overwhelming for most people"): a
  Show switch (Outline / Both / Text, remembered as `prefs.layout`) on screens wider than a phone;
  `curView()` gives what's on screen (a daf with no outline shows its text) and `setView()` serves
  both the phone flip and this switch, with the same catch-up sync. With the outline alone the
  audio panel moves to the foot of the page and Daf / Gemara / Shiur hides. Everything else
  (detail level, show toggles, Glossary / Sages, Contents, Swap sides, the outline
  menu, Feedback) folds behind Options on every screen, in labelled groups; Esc closes it.
  Resources stays on the main bar (author: getting the Torah out matters most); on a phone
  Options is a ☰ icon so Resources fits on the second row.
- Resources (2026-09-29): a pop-out listing the YCT Torah Library's items for the daf, the same
  lookup as the apps' `ResourcesManager`/`YCTLibraryClient` (tractate term -> daf terms -> posts,
  for library posts, psak posts and library `audio`), run in the reader's browser (the sites allow
  it by CORS), grouped on this daf / within two dafim / elsewhere in the tractate, deduplicated by
  title. Unlike the apps it pages past the first 100 posts. Items open on the library's site.
  Each card shows the post's featured image as a 72px square beside it, as the apps do (2026-10-16:
  `_embed=wp:featuredmedia`, medium size, else thumbnail, else the original; a play mark on audio;
  lazy-loaded, and dropped if it fails to load).
- Navigation over all of Shas (2026-09-29): masechet + daf pickers (✦ marks dafim with an
  outline), ‹ › and the arrow keys (running across tractates in the apps' order), a link per daf
  (`#Bava_Metzia/11`, plus `/M`, `/H` when a daf has several outline versions; M first), and a
  "Dafim with an outline" menu. The tractate list is read from the apps' `Tractate.swift` at build
  (`tractates()`); spellings differ by source (`TEXT_NAME`, `SHIUR_NAMES`: shiur_content has
  Ta'anit under both spellings; `PAGES_NAME`). A daf with an outline loads its built file; any
  other daf is assembled in the browser (`runtimeDaf`): daf_text and shiur_content through the
  public anon key (`__READ__`), both amudim's shiurim when a daf has one per amud (N and N.5), the
  shiur's quotes tied to lines by exact Hebrew as in `parse_shiur`, and page scans through
  `api/dafImage.js`, a Vercel function that fetches Drive's thumbnail server-side (as AnyTorahWeb
  does: Drive loaded straight into <img> fails often). Such a daf says "No outline for this daf
  yet" and on a phone opens on the text side. The local test server (python http.server) can't
  run the function, so scans of those dafim show only on Vercel.
- Daf to daf (2026-10-05): ‹ › by the daf page's amud pills turn the page an amud at a time and,
  past this daf's own two amudim, load the neighbouring daf and open it on that amud (`amudStep`,
  `crossDaf`, `landing`); the Gemara and shiur end with "Previous daf" / "Next daf" buttons
  (`drawDafSteps`), and going back opens the previous daf at its end. `firstAmud` reads a section's
  amud from its text anchor, since Hebrew outlines label amudim "ו.".
- Two text panes (2026-10-09; **since 2026-12-04 only as the Daf/Text window of the Daf layout**, see "Text layout" below; the description here is the old design): on screens wider than a phone, "⊞ Add a pane" opens a second pane
  (`#gem2`) with its own Daf / Gemara / Shiur switch, starting on one the first pane isn't showing;
  outline + two panes, or the two panes alone (Show: Text); the contents column closes while it's
  open; remembered (`prefs.split`, `prefs.pane2`). The three views are single elements moved between
  the two containers (`layoutPanes`: `mode`, `mode2`, `visibleModes()`); picking the other pane's
  view swaps them. A click on a line in either pane (`fromPane`, or a tap on the daf page) moves
  the other pane straight to that line (`paneToLine`, instant), the audio there (`jumpAudio`) and
  the outline to its section, in that order: Chrome cancels a smooth scroll when another scroll
  starts, and the holds (2–2.5 s) outlast the outline's own glide. Following the outline moves both
  panes (`paneToSection`); the audio moves both (`showLine`), and skimming detaches only that pane
  (`skim.text` / `skim.text2`, its own "Back to the audio"). Hebrew: no shiur, so Daf and Gemara.
  Testing in a hidden browser pane: smooth scrolls never run there, so force instant scrolls first.
- Header and dedication (2026-10-15): the YCT logo (linking to yctorah.org; `prototype/brand/`,
  color and white for dark mode, copied out by the build) and "Illustrated Talmud" (התלמוד המאויר)
  head the bar. The day's dedication, as in the apps and AnyTorahWeb: approved `dedications` rows
  marked `for_anydaf_web` (its own flag, added by `dedication-anydaf-web-migration.sql`, backfilled
  from `for_anydaf`; "Illustrated Talmud" checkbox in `dedication-form.html`) whose
  date..end_date holds the reader's date, read with the page's public key (`READ`); a line under
  the bar while it lasts, and a window once a day per browser (`anydaf:lastDedicationShown`). The
  photo is fetched with the key from the authenticated storage address, since the bucket's plain
  public address doesn't serve it. The message reads "…learning with the Illustrated Talmud…".
- Calmer screen (2026-10-15, readers found it overwhelming): the bar keeps the brand, the daf
  picker with "Daf Yomi" (was "Today"), the language button, the outline version, and a light-blue
  group of the study tools (Resources and "Quizzes & Games", the old Practice window) beside a gear
  that opens Settings, a panel dropping from the bar (`.more`; closes on ×, Esc or a click
  elsewhere) with the detail level, Shiur insights, and Layout (Outline / Both / Text, Contents,
  Swap sides), the outline menu and Feedback. Pictures, charts, sages and key terms always show
  (no toggles); the Glossary and Sages windows open only from a term or a sage's name. The
  Daf / Gemara / Shiur switch sits in the text pane's own header (on a phone, where it also flips
  to the outline, it stays on the bar). The text side has its own quiet warm background
  (`--gem-bg`). A first visit through italmud.com opens on Both, the text side a third of the width.
  Text side, same day: the audio player starts closed behind a "Listen" button (headphones) at
  its foot and opens on that or on any play (× closes it and pauses); while the shiur plays the
  text follows it and the outline doesn't (`follow` is fixed; the Follow switch is gone). "Follow
  the outline" moved into Settings (still on by default). One set of section pills, in the text
  pane's header: a pill moves the text, the outline and the audio (`audioToSeg`: plays on from the
  section, or sets the shiur to start there); the audio panel's own pills are gone. The "Reading …"
  line is gone. On the daf page the highlight is always on, a tap shows no text box, and the amud
  is changed only by the ‹ › arrows (the amud buttons are hidden).
  Later the same day: Quizzes & Games comes before Resources, each its own outlined light-blue
  pill; the key-terms list at the top of the outline is off unless turned on in Settings ("Key
  terms list", `prefs.terms`); "Add a pane" is a Settings switch ("Two text panes", `#splitTog`);
  the daf page's folio is in the interface's language (`amudName`). **While only a few dafim have
  outlines, the bar's daf menu is the "Dafim with an outline" list** (`#outPick`; the masechet and
  daf pickers are hidden, not removed) and ‹ › / ← → step through that list (`stepOut`,
  `OUT_SEQ`); `step()` still walks all of Shas, for when the full pickers return. The section pill
  strip can be dragged with a mouse (and scrolled with the wheel); a drag doesn't click a pill.
  The Daf Yomi button is hidden for now (today's daf usually has no outline). The text pane's header has its own masechet / daf / amud pickers for all of Shas (`#gTrac`, `#gDaf`, `#gAmud`, 2026-11-11, as in the phone app): the amud picker turns the daf page and scrolls the Gemara/shiur to that amud's first line (`toAmud`); a page of the neighbouring daf shows as this daf's nearest amud. A Daf Yomi button beside them (`#gToday`) runs the bar's hidden Daf Yomi lookup. In the passage window, Jastrow's "v. X" is followed up to three hops (`followXref`); when Sefaria links an abbreviated reference to the wrong entry (כְּגוֹן -> גַּוָּן -> "v. גַּוו׳", linked to גַּוָּאָה instead of גַּוָּון), the entries the abbreviation could stand for (Sefaria's words/completion API) are tried and the one naming the word is kept (`xrefTarget`), and the word's place in it is marked. A saved sense is marked on to the end of its English definition. Entries show Klein's part of speech, period (BH/PBH…), etymology (`notes`, as Origin) and derivatives, with their links (`entryHtml`, `refEntry`); a Hebrew word shown in Jastrow also gets Klein's entry for the same word below it (spelling may differ by יי/inner ו), for the etymology; a word the glosser marked Aramaic (a Hebrew term in an Aramaic sentence, נבילה) gets it only when Klein has the same vocalized word and its definition shares a word with the gloss (`kleinFor(..., strict)`), so אמר/אזל get none (author, 2026-11-11: Klein is likely stronger on Hebrew origins). Glossary rule (run 8, 2026-11-11): Hebrew words take Jastrow unless Klein clearly fits better; candidates list Jastrow first; words in verse quotes go to Klein in the fix step. Verse words also get BDB (2026-11-11, `daf-processor/bdb_verses.py`, no API): a quote's verse is one cited (the Torah Or's references, `xrefs/site`, kind v) on its line or the 3 before, else anywhere on the amud; the quote must match at least two distinct verse words of 3+ letters (songs and sayings in ״…״ match none); TAHOT (STEPBible, CC BY 4.0, downloaded to `outline/word_gloss/tahot/`, gitignored) gives the verse word's Strong's number and lemma, and Sefaria's BDB entry carrying that Strong's number is the entry -> `outline/word_gloss/bdb.json`, merged by the exporter as `b`/`v`. BDB's homographs share one headword's letters and Sefaria's coarse Strong's lists (כִּי "branding" / כִּי² "that, for" / a pointer entry), so `bdb_entry` drops pointer entries ("v. sub כפף"), then picks by TAHOT's lemma and lemma gloss (verb glosses "to …" prefer "vb."); bdb.json stores the Strong's number (`s`) and the verse word Sefaria finds it by (`bw`), and the page picks the entry by headword + number. `bdb_senses.py fetch|build|submit|harvest` (Batch, Sonnet, $0.15 for 104 items) gives entries that don't cite their verse a sense pointer `bq` (והמת Ex 21:36 -> מוּת "of animals Lv 11:39"), marked like Jastrow's `q`: the verse's plain meaning (pshat, author 2026-11-12), not the Gemara's derashah, so it is keyed by headword + verse + verse word (once per verse word however often it is quoted; the prompt gets the verse with its English), and "no sense fits" is listed in `bdb_review.json` as a possibly wrong entry (2 of 92, both false alarms). The passage window shows BDB first, then Klein in place of Jastrow (Jastrow only when Klein has no entry; `kleinFor`), marks every citation of the verse in BDB (Sefaria's BDB links carry the verse) and scrolls to the last, usually the sense. 142 of 248 quoted words on the 8 test amudim. The inline "At a
  glance" box is only as wide as it needs (the label when closed, its longest entry when open;
  `width:fit-content` in the renderer). The daf menu is plain sans, regular weight (as AnyTorahWeb's
  pickers, a little larger).
  2026-10-16: the per-heading Flag buttons are hidden unless Settings → "Flags on headings" is on
  (`prefs.flags`, body class `flags`); the Feedback button in Settings still lists and sends notes.
  **Collapsible outline (trial, 2026-10-16), on by default:** the renderer's `collapsible:true`
  shows every heading at full depth, each with an arrow (`.ado-fold`, points down when open) that
  shows or hides that section's own text, charts and pictures (`.ado-body`; subsections' headings
  always show), plus "Open all" / "Collapse all" (`.ado-foldbar`); the inline "At a glance" is
  dropped in this mode. A jump to a section (click on it, a Gemara line, a pill) opens it
  (`view.open`). **To revert:** Settings → uncheck "Collapsible outline" (`prefs.collapse=false`,
  reloads), or change the default in app.html (`collapsible:prefs.collapse!==false`). Each daf opens folded unless Settings → "Start with sections open" (`prefs.foldOpen`, default off). The ▶ play
  buttons on headings are off (`PLAY_BUTTONS=false` in app.html). The text side defaults to 40% of
  the width (`--gemw`, and a first italmud.com visit), i.e. a 60/40 split.
  The outline's per-section note (`flag`, e.g. "Gemara text only") is hidden on the page (`.ado-flag`).
  Same day: the outline opens with the daf's title and a one-sentence summary ("Discussion of: A;
  B; and C.", `#outHead`), from `daf-processor/outline/daf_summaries.json` (keyed by base daf key;
  `build_prototype.py` adds it to each data file as `summary`; not shown for Hebrew outlines).
  **Drafts for the author's review:** all 41 written by hand from the outlines' sections, no API
  (Chagigah 6 and BM 10 rewritten from his examples). Open all / Collapse all sit in that header,
  under the summary (moved out of the renderer's container; `view.setAll`). If kept, the outline pass should generate
  them (a `summary` field). Top-level sections now get a dividing line and more space above;
  second-level headings are blue (`--l2` / `--ado-l2`). The Resources button shows no count
  (author: a "1" discourages a click, and the window always has more), and the "Nothing in the
  library is tagged to…" line is gone. The outline menu runs in daf order within each group, M
  before H (sorted in app.html, so `stepOut` follows it too). **Quizzes (demo, 2026-10-16):** hand-written, no API, 8–9 multiple-choice questions per daf for Kiddushin 2–12 and Bava Metzia 2–11 (173 in all), in `daf-processor/outline/quizzes/<base key>.json` (`q`, `options` with the right one first, `why`, `line` = a Sefaria label); `build_prototype.py` adds them to each data file as `quiz` (not for Hebrew outlines), `app.html` `quizFor()` ties each to the narrowest outline section holding its line (so one quiz serves M and H), and `games.js` shows them as the first game, "Quiz". In production the outline pass would write them. Kiddushin 2 was rerun on the current
  prompt (Opus 5.5 Medium + High, batch, 2026-10-16) and is on the site as Kiddushin 2 (M)/(H), in
  place of the old test-set version.
- Outline scroll sync: `sectionAtLine` takes the section just scrolled past when the reading
  line is in a gap between sections; taking the parent (which contains the gap) sent the text back
  to the parent's first line, often the Mishnah, between every two subsections (Bava Metzia 2).
- Audio (2026-09-29): a bar at the foot of the page plays the daf's shiur (one, or one per amud,
  N and N.5, playing on from the first to the second), with −15/+15, a scrubber, speed, and
  "Follow: Outline / Text" (both on by default, remembered). Data: `sync/<Tractate>_<daf>.json`
  per daf (`write_sync` in build_prototype.py), from episode_audio's links plus
  `daf-processor/build_line_times.py`, which reruns v10 assembly's own line matching
  (best_match_times -> guarded run -> head extension) and saves when each line is read aloud
  (`outline/line_times.json`, gitignored, ~90 s for the corpus: 2,362 dafim, median 27 timed
  lines). Lines named by exact Hebrew against daf_text, since the Sefaria cache numbers per file.
  Lines read in one breath share a time; the page spreads them a few seconds apart. The MP3s run
  on the transcripts' clock (checked: transistor within 1 s; SoundCloud within 3 s on 5 of 7,
  but Berakhot 31 is 61 s longer and Niddah 60 28 s, unverified whether at the start).
  332 shiurim are `soundcloud-track://<id>`: `api/track.js` resolves them as the apps'
  AudioPlayer does and redirects; the page passes SoundCloud's client id from app_config.
  Following: the line being read gets a teal edge in the Gemara, shiur and on the daf page, and
  is kept a third of the way down; the outline moves to its section (and, while "Text" follows
  the audio, the outline->text sync stands aside). Scrolling or dragging a side while listening
  is skimming: that side stops following and shows "Back to the audio"; pressing play resets it.
  Jumping (author, 2026-10-07: scrolling moves without the audio, a click means "go here"): one
  click on a Gemara line, a shiur quote or a line on the daf page moves the outline and the audio
  there (`jumpAudio`): while playing it jumps and plays on; when stopped it sets the shiur to start
  at that line, without playing. ▶ on every outline heading plays from its first line. A line explained in English starts at the last line before it that is read.
  The audio keeps playing when the reader turns to another daf; the bar says so and offers
  "Go to it" / "Play this daf instead". Lock-screen controls via Media Session. Testing in a
  collapsed browser pane: the browser won't play media there (AbortError); fake `aud.paused`
  and dispatch `timeupdate` to test the following.
- Audio panel and section pills (2026-09-29, author): the panel sits under the Gemara window on
  wide screens (`placeAbar()` moves it; full width at the foot on a phone, where the sides take
  turns), light blue (`--audio-bg`), the scrubber a strip across its top. Section pills as in the
  apps, from the segmentation's macro segments (`shiur_sections()` in build_prototype.py, in each
  sync file's `segs`: time, display_title, and the line where the section sits: the first line read
  aloud from 30 s before it starts, since section times are approximate; not `sefaria_index`,
  which carries forward). In the audio panel a pill plays from the section; in the Gemara window
  it moves the Gemara / shiur (to the matching ## heading) / daf page there and the outline with
  it. Lit pills follow the audio and the top of the text.
- `daf-processor/upload_study_aids.py` loads outlines + key terms into `daf_study_aids`
  (`study-aids-migration.sql`); sanitizes SVG and drops the editorial `judgment_calls` /
  `coverage_notes`.
  Chagigah 6 only, since it is the one outline with anchors so far. Run with daf-processor's
  venv. Published: https://claude.ai/artifact/VyEhmmkY9siDtWvA6F2WbH

#### Speaker colors, argument map, all terms (2026-11-30, ideas from talmud.dev)
- **Color the Gemara by speaker** (turned off and its setting hidden, author 2026-12-01: not worth the work for now; `prefs.voices` is forced false): `daf-processor/voice_rules.py` (no API) tags each sentence of a Gemara line mishnah / source (baraita) / verse / question / challenge / answer / statement / story / conclusion -> `outline/voices/<Tractate>_<amud>.json` (`{line: [[from_word, to_word, role]]}`, words by whitespace), copied to the site's `voices/`; `paintVoices()` in app.html. Hebrew rules (punctuation, opening words, Aramaic-vs-Hebrew for where a baraita runs) plus Davidson's own narrator phrases (not bold: "The Gemara answers", "raises an objection"; a baraita's opening may be bold), placed by how far into the line's bold words they fall (`en_cues`): a phrase marks a turn, so a baraita ends there. Only the 8 test amudim so far (`--test`). The key is a fixed strip in the text side's header (`#vkey`, shown only when the daf has colors, not in the shiur). On the printed daf (`paintPageVoices`) each word's box from the compact layout's `w` rows is filled with its role's color under `mix-blend-mode:lighten`, which turns the black ink that color and leaves the paper white; layout word places count Hebrew words (HWRE), voice spans count whitespace tokens, matched token by token.
- **Margin sources, "Dots beside the line"** (the default now; Settings → Margin sources): the Gemara and shiur run unbroken, each line with sources has a stack of colored dots at its side (`.xtick`), and a click opens its sources in a small box (`xrPop`). Under the line / In the margin / Off remain.
- **Text layout = the daf at the centre** (author, 2026-12-01; was the "Daf at center" trial, `prefs.layout='focus'`, now migrated to `'text'`): Settings → Layout → What the page shows → Text. On a wide screen `focusOn()` is `prefs.layout==='text'`: the text side fills the page and a strip at the right (`#frail`) opens windows (`fwOpen`/`fwMake`, `.fwin`; move by the header, resize at the corner, dock left/right, positions in `prefs.fw`; a docked window's inner edge (`.fwgrip`) drags its width, up to the 60% cap in `fwLayoutDocks`, remembered as `prefs.fw[k].dw`, double-click back to a quarter, `dockW()`). Strip order (author, 2026-12-04): Visuals, Outline, Summary, **All tools** (`study`, was "Study tools"), a line, Terms, Sages, Measures, a line, **Daf/Text** (`pane2`). A window with no saved place (or a saved one under 300px) opens a quarter of the width (`dockW(k)`; the visual windows wider, `visW()` = 45% up to 680px, so diagrams, charts and pictures fill it at full size; their old saved widths were dropped once, `prefs.visW2`), full height below the bar, where it overlaps the open windows least (`fwDefault()`: right, left, then further in); undocking gives the same size. A strip button for an open window that is behind another brings it to the front instead of closing it. The strip's clicks stop propagating, so they don't count as a click outside the measures box (which would close it); Measures still opens with `setTimeout`. The strip's Sages opens this daf's Sages box (`#swin`, half the width beside the strip in this layout; the Shas-wide chart only when the daf names no sages). Floating windows always stay above docked ones (`fwLayoutDocks` raises them; a click in a docked window doesn't raise it). The daf summary's key terms are one column when their box is under 520px (container query on `.ado-sumsec`, renderer CSS). The Daf/Text window has its own language (`setLang2`, `prefs.lang2`, English only until the reader picks another); `setLang` now sets only the main pane. **English on the daf page (2026-12-04, Settings → Text, `prefs.flipEn`, on by default: unset counts as on):** a double-click on a Gemara line of the scan, or on touch screens a double-tap (two taps within 350 ms and 30px, detected in `pan()`'s pointerup, since phones don't reliably send dblclick; the dblclick that may follow is ignored, `flipTapAt`) (`flipOpen`; with English on, a single click on a Gemara line waits 380 ms and is dropped if a second click follows, `tapWait`, so a double-click doesn't also move the section) lifts a card (`.flipcard`, inside `#pageWrap`) whose front is the scan cut out at the line's bounding box (the page image as a positioned background) and turns it over (rotateY, 0.6 s) while it grows to at least 380px wide and its English's height (measured on a hidden copy inside the card; up to 70% of the view), kept in view; one card at a time; double-clicking the same line, its ×, Esc, a new amud or a zoom change turns it back (`flipClose`). Sage links in it work like the text's. **Phrase cards (2026-12-04, Settings → Text → A phrase / The whole line, `prefs.flipUnit`, default phrase):** a double-click turns over only the phrase under the pointer (`flipPhrase`: the phrase's Hebrew words, counted with HWRE as the layout's `w` rows count them, give the word boxes, one rect per printed row). Data: `daf-processor/flip_phrases_pass.py` splits each line's Hebrew at Davidson's punctuation (a phrase of 1–2 words joins the one before it if it ends a sentence, `. ? !`, else the next; a clause ending in `;` stands alone) and has Sonnet (Batch) give the English word where each phrase's piece starts; pieces are cut from Davidson's own words, then trimmed after the last bold word unless the tail is short and completes the phrase (`trim`). Checks reject a piece with no bold, under 0.6 bold words per Hebrew word, or missing the answer after a Hebrew `?`; `--retry` re-asks failed lines, `--retry-model opus` sends the hard ones to Opus. Pilot (41 sample dafim): 1,741 of 1,770 lines, $4.02; output `outline/flip_phrases/sonnet/<daf>.json`, review `build_flip_review.py` (https://claude.ai/artifact/4yUxtEUrMufbrU1C8TKqRM). Settings → Text → "The outline’s section on the daf page" (`prefs.secMark`: border / marks / off, default marks since 2026-12-07, set once for every reader by `prefs.secMarkV2`; `markLayout`) frames the section, draws two corner brackets (`.secm`, top right of its first printed row, bottom left of its last; `cornerMarks`), or nothing; there is no hover frame (`drawHover` is a no-op since 2026-12-05): hovering tints what a double-click turns over, the phrase or, in line mode, the whole line (`.phov`, `hoverWord`). The corner marks are amber (#C98A1E), 2.5px, and stay inside their own printed row (`cornerMarks`). A clicked line is no longer shaded (`.lay .sel` has no style). In the Daf layout the current section's border on the scan (`.secp`) hides while no window that follows the outline (outline, visuals, summary, all tools) is open (`secpVis`, body class `nostudy`). Hovering a Gemara line in phrase mode tints the phrase under the pointer (`.phov`, teal, from `hoverWord`) around the word box, so the reader sees what a double-click will turn over. `build_prototype.py` attaches them to items as `ph` (`phrases()`, by tractate + label). Hebrew pages keep whole lines. **Full builds of the site take the daf list `AnyDafWeb/prototype/site_dafim.txt`** (`xargs python build_prototype.py --out ../site --feedback --dafim < site_dafim.txt`); the default list is only the 12 test dafim and would replace the site's menu. The back has an **אA / A** switch (Hebrew above the English, the default, or English only; `prefs.flipLang`); the card has no links (no sages, terms or measures; author, 2026-12-04: too much in a small card). English across the site is styled like the source windows: added words black, the Gemara's own bold words blue (the Gemara pane's `.item .en` was gray and black until 2026-12-04). The tour has steps for the visuals panel (split off, then merged back on leaving) and for English on the daf (`flipDemo()`: turns over the first line of the shown amud; also in the gemara walkthrough and `[[show:flip]]`). The tour (like the walkthroughs) saves the reader's layout, windows (`prefs.fw`) and page zoom (`wtSave`), shows the daf at Fit while it runs, and restores them all on ending (`wtRestore`). **Daf/Text** reads "Daf" when the Gemara or shiur is in the center and "Text" when the daf page is; it opens the other view in a dockable window holding `#gem2` (the old second text pane: `splitOn()` is now `!!mode2&&focusOn()`, `fwClose('pane2')` calls `closePane2()`, the window title names `mode2`); the Settings "Two text panes" switch is gone, so there is no second pane outside this layout. Opening **All tools** closes the Visuals, Outline and Summary windows. **All tools** (`study`) and **Outline** (`outline`) each hold the real `#outPane` (moved, not copied; `fwHost()`), one at a time: Study tools shows the four tool switches as usual, Outline shows the outline alone with its visuals hidden. **Visuals** (`visuals`) is `visuals()` of the kinds switched on in its own row (`prefs.fwKinds`); a kind shown there leaves the outline, which keeps a mark. Summary, Terms, Sages and Measures as before. Marks in the Gemara's left gutter (`.fmk`) open the Visuals window at that section. The old plain Text layout (text alone, no strip) is gone on wide screens. **Labels and default (author, 2026-12-03):** the choices read Daf (`text`) / Outlines and Visuals (`outline`) / Both, in that order; clicking Daf turns Links in the text on and the other two turn it off (the reader can still change it); a first visit with no daf in the address opens on Bava Metzia 3 (Example) (was the menu's first daf, Bava Batra 84), on Daf, showing the daf page (`prefs.pane='page'`), with Links in the text on, on every address; the daf at 250% (zoom steps Fit–350%, `ZOOMS`; `prefs.pageZoom` preset right after prefs load) with two windows open, Outline on the left (22% of the width) and Visuals on the right (27%, beside the strip), both below the text pane's header (`prefs.fw` preset in the first-visit block); a Visuals window stays at its top while the current section is the daf's first (`atFirst()` in `fwFill`/`fwMarkCur`); likewise the daf page shows its very top (header and folio) for the daf's first section, not that section's first line (`scrollPageTo(top0)`) (the older per-domain first-visit defaults below now apply only to readers who had saved prefs without a layout).
- **Settings colours** (author, 2026-12-01): section headers teal (`.more .gl`), setting names blue (`.more label.tog`), explanations grey. Layout choices read Both / Text / Outline. **Links in the text** (Settings → Text, `prefs.textLinks`, off by default): sages' names (the outline's matcher, exported as `AnyDafOutline.sageLinker`; once per line) and measures (`mu()`, the outline's measure rules) in the Gemara's English and the shiur; a name opens the sage's card without moving the outline or audio. In the Hebrew too (`heLinks`), but only for a sage or measure the line's English already links (the English settles ambiguous Hebrew: סלע, אמה, bare רב), compared without vowels; the marks (`HL`) are underlined on the daf scan under their printed words (a thin dashed teal line) (`drawPageLinks`, from the layout's word boxes) and a tap there opens the card or the sizes (`linkAt`, `openLink`). Glossary terms too (2026-12-02): the English translates rather than transliterates them, so the Hebrew is the anchor: a term's own Hebrew (any prefix on its first word) or the forms `daf-processor/term_forms_pass.py` found for it in the daf's text (`outline/term_forms/<daf>.json`, attached by the build as `keyTerms[].forms`; Sonnet 5 batch, thinking off: with thinking on, 36 of 41 replies were empty and the run cost $1.53, the rerun $0.40), once a line, in the Hebrew and on the scan; a tap opens the glossary entry. No English term links (Davidson's wording for a term varies). Bekhorot 14 has no forms (empty reply). Rashi and Tosafot on the scan get no hover or tap highlight for now (`hitAt(x,y,withC)`; only the word lookup uses them); ideas for them are in TODO.md → Later. In the Sages window's timeline a selected sage who moved between Bavel and Eretz Yisrael stays blue (`.tlg button.moved.on`; was white on amber). With the visuals in their own panel, the Charts / Illustrations / Diagrams switches sit at the top of that panel (`#tools2`) and the outline panel has none.
- **Our wording, marked** (author, 2026-12-11): Davidson's "imbecile"/"insane" for שוטה is changed in the saved text (`daf-processor/term_fixes.py`); the CC BY-NC license is honored by saying so. In the Gemara's English and the flip cards, `tf()` in app.html underlines (dotted teal, `.tfix`) every "…with psychosis" phrase, and "fool"/"disoriented" on lines whose Hebrew has the שוטה root; a click opens `.tfixpop` (`tfixOpen`): what we changed and why, Sefaria's own wording for that line (fetched live, up to 3 quotes) and a link to the line on Sefaria. The guide's text-side section says the same. Not on Hebrew pages.
- **Guided tour** (`TOUR` in app.html's help script): 28 steps (the Welcome card rings the ? button, since readers didn't notice it: Help is always there; author 2026-12-02); steps can open a box (the Sages card, a line's sources, the dictionary for a word, Measures, Quizzes, Resources) and close it on leaving (`leave`); the dictionary is reopened non-modal (`.tourshow`) so the card stays usable; each part outlined (`.tourring`) with a Back / Next card; steps whose part isn't on the daf are skipped (each waits at most 2.5 s); starts on BM 3 (Example) when the daf has no outline. Starts by itself on a first visit, English interface (`prefs.tourSeen`; it used to be offered); its last three steps open the ? menu, the guide, and a card with a button for each walkthrough (`walks:true`); started from the ? menu, the guide's front page, `?tour` in a link, `[[show:tour]]` in the guide.
- **Walkthroughs** (`WALKS` in app.html's help script, 2026-12-02): one feature each, run by the same engine as the tour (`tourStart(name)`, current list `T`): `diagrams`, `layouts` (tools on/off, visuals panel, daf at the centre and its windows), `links` (terms, sages, measures; links in the text), `gemara` (word lookup, margin sources), `listen`, `settings` (each setting, tab by tab). `print` (2026-12-07: the Print or export window, shown non-modal by `prOpen()`/`prClose()`). The diagrams walkthrough covers threads, proofs, a box's phrase, Color the sugya (`dgAllBtn`, `dgAllOff`), Source chips and Build the sugya; the guide has chapters on these and on printing, with Show me actions `colorsugya`, `print`, `buildsugya`. `demo-video/capture/walktest.mjs NAME...` runs a walkthrough headless against the local site and lists each step (flags steps whose part wasn't found). A step sets up the page it needs (`stage({layout, tools, visPanel, pane})`), so Back works; `wtSave`/`wtRestore` put the reader's layout, tools, panel, links, margin mode and pane back when it ends. Started from Help (Getting started → Walkthroughs, and "Walk me through it" in each section: `[[show:walk_<name>]]`) or `?tour=<name>` in a link; the card shows the walkthrough's name above the title. Next counts from the step being loaded (`tourBase`), so a click during a slow step moves on; walkthrough steps may take up to 6 s to set up.
- **Argument map — retired from the site 2026-11-30** (the Outline/Map switch, `drawArgMap()` and its CSS were removed from app.html; argument *diagrams*, one per sugya, are being built in a separate session to replace it). The data stays: `daf-processor/map_pass.py` (Batch, Sonnet 5, ~2.5¢ an outline) gives each section a `box`, a `move` and 0–2 `links` -> `outline/results/<daf>/05_map_<tag>.json`, attached by `build_prototype.py` as `outline.map`; see git history (commit 74c2310b) for the drawing code.
- **Argument diagrams** (2026-11-30, replacing the box map; author's decisions; **readers see them as "Sugya diagrams"**, author 2026-12-02: "argument" sounded argumentative, and the name says how they differ from illustrations: they show the shape of the sugya): one picture per *sugya*, not per daf, drawn by the site from a small set of shapes; the model picks the shape and writes the boxes. Shapes (`diagram_pass.py` SYSTEM_PROMPT has the slots): `search` (a question, attempts, one knocked out: BM 3a), `answers` (answers side by side, some challenged and defended: BK 27b), `dispute` (one source read 2–4 ways, with outcome rows for cases: Hullin 88a), `sources` (several sources for one rule + why all are needed: BK 10b), `contradiction` (two sources, the clash, resolutions; no example yet), and `other` = a shape the model proposes (`proposed` {name, description}) and fills as a tree of boxes (`tree`); new shapes get added from those proposals. A box is {kind, text, who, he, ref, line}; kinds take the speaker colors (`--vc-*`). Rules: every diagram opens with a `context` box (the case and the earlier dispute it builds on) unless its first box already does; boxes say what each side holds in plain terms with numbers, never echoing the Gemara's idiom ("All the more…!", "Granted…"; `check()` flags these); a sugya with no clear shape gets none (`shape: "none"` + reason). Home: `lines` may cross dafim; a diagram lives at the outline `section` where its sugya starts (other dafim to link to it: not built). Worked examples: `daf-processor/outline/diagrams/examples/*.json` (the mockups rewritten), drawn at https://claude.ai/artifact/HaciiPKzwxqwTCBR1AKtcK. Drawing: `diagramHTML` in outline-renderer.js (exported `AnyDafOutline.diagram`), rendered for `section.diagrams[]` inside the section body as `.ado-diagram`, so the study-tools panel's `visuals()` picks it up; diagram text scales with the diagram's width (`.ado-dbody` font-size clamp(11px, 2.7cqw, 14px), inner sizes in em) and side-by-side branches stack only under a 380px container query (2026-12-05; was 540px). Pilot run 2026-12-01 (`diagram_pass.py --pilot`: BM 3 Example, BM 11 M, Bekhorot 13 Example, Kiddushin 2 M, Shabbat 38, BM 21a.19–22b.10 yeush from Gemara + shiur alone; Opus 5.5 Medium, batch, **$1.10**, ~4.7–10K output tokens a daf) -> `outline/diagrams/results/pilot/`: 21 diagrams, 21 sugyot left without; the yeush chain came back as a proposed "proof contest" shape (two positions, under each the sources brought against it and their deflections, ending in the refutation and ruling). Review page https://claude.ai/artifact/RQUfaAydJ3GbbKsdkocdZE (`build_diagram_review.py`; verdicts in its `reviews` db collection). In a proposed shape's tree, more than three branches stack as a list. Review changes (author, 2026-12-01): rulings are navy pills (`rule` kind, and every dispute outcome), kept apart from how the argument ended (green ✓ stands, red "Refuted" end, red `refuted` box closing a refuted position); dispute outcomes hang from their positions by dotted lines and carry the charts' outcome `tag` (same closed list, `OUTCOME_TAGS`; the prompt splices outline_pass.py's tag rule), which colours the ruling words as in a chart cell (lettering only, no badges in diagrams; no tag for liable/obligated/pure, so those stay plain); an optional top-level `rule` draws the sugya's halakha below the diagram with no line; context is a borderless tinted band; proofs out of Gemara order in their columns get small order numbers (`dgOrder`). Later the same day (author): sages' names are plain dark text; a position takes the colour of who holds it (`era`: tanna purple, amora amber); a `proof` is green and its `deflection` red (the same pair as answer/challenge: green supports, red pushes away), and a proof names what it is in its label (`source`: "Proof · Mishnah", the word in that source's colour) rather than colouring the box; each source keeps the Gemara's own framing (author's correction): raised as a difficulty for a position, it is a red `challenge` under that position with a green `defense`; brought in support (*leima mesayei lei*), a green `proof` with a red `deflection`; so in a column green is always for its position and red against, and a sugya may mix the two. Challenges from a source name it in the label too ("Challenge · Mishnah"). BM 21 is back in the model's own columns with these labels (sources set by hand). Rejected options shown on outline/diagrams/options.html: neutral grey positions, and boxes coloured by source. BM 3a.3–9 is itself a worked example, so only BM 3's other sugyot test anything. On the live site since 2026-12-01: `build_prototype.py` attaches the diagrams of results/pilot2 by default (`--diagrams RUN` for another run, `--diagrams none` to leave them out) (<key>__<tag>.json, plus examples/<key>.json for a default outline) to the section they name, else the deepest section holding their first line. Rerun on the revised prompt (2026-12-01, `--run pilot2`, $1.09): 20 diagrams, no hand edits; it followed the new fields (eras, outcome tags, proof/challenge sources, refuted, the separate rule) unprompted; BM 21 came back as challenge/defense columns of 22 boxes, and "two positions with challenges" was proposed as a new shape three times (BM 21, Shabbat 38 twice). Made a standard shape `contest` (author): {source?, positions: [{position, steps, outcome: stands|refuted|open}]}, each column ending in "Stands" or its refutation; the rerun's three proposals were converted to it by hand (originals `*.before_contest`). Page https://claude.ai/artifact/Soi34LnWMLGqZqhuQmqaTW. In the site a click on a box with a `line` marks that line in the box's own colour (`--dhl`) in the Gemara, shiur and daf panes (`markDiagramLine` in app.html); a box with `ph: [first, last]` (1-based phrases of its line, the flip cards' split) marks only those words instead (CSS highlight `dph` in the Gemara's Hebrew and English and the shiur quote, `.dhlw` rects on the scan; `dgPhrase`). `daf-processor/diagram_phrase_pass.py` (Batch, Sonnet, sample1's 41 files, 2026-12-05: $0.64, then $0.72 rerun with "give each box its whole step, not only its conclusion" (author), 4 files resent for format) writes `ph` into the result files (originals `*.before_phrases`): 644 of 1,058 boxes tied to part of their line, 371 to the whole line, 8 unusable (whole line). Replies are read leniently: an unquoted line label in the list, numbering that runs on from line to line (decided per file), a run past the line's end (cut at it) without moving the outline or the audio. Columns (search/answers tries, contest positions) are drawn as threads (2026-12-05, `thread()` in the renderer): the head box (answer or position), then indented under it what aims at it, and a reply indented again under the box it answers (a deflection under the nearest proof above it, a defense or answer under the nearest challenge or question; everything else under the head); the elbows are green/red by kind, the ✓ of a try that stands is on its answer. Proof and deflection boxes have a wide colored edge and their own shades (olive `--dg-proof`, brick `--dg-deflect`); "Statement" is not shown as a proof's or challenge's source. A step's `re` (index of the box it answers in its column, 0 = the head) comes from `daf-processor/diagram_target_pass.py` (Batch, Sonnet, $0.19 for sample1, which may also fix a plainly wrong kind, old one kept as `kind_was`; never let it change a "refuted" ending); without `re` the renderer guesses from the kinds. A box's `see` {from,to} (or a "(3b.8–3b.11)" left in its text, which the renderer strips) is a gray "Source · Mishnah/Baraita/Gemara" chip (`.ado-dsee`, typed by `dgSrcType` in app.html from the lines' English); a click marks those lines in gray. A diagram wider than its panel scrolls sideways (columns ≥190px), on phones too (author: changing the layout loses the diagram's explanatory power); Settings → Study tools "Stack diagram columns on narrow screens" (`prefs.dgStack`, body class `ado-stack`, off by default) brings back stacking under 380px, with ‹ › arrows in its header, which sticks under the pane's switches (`dgStick`, `--ado-stick`). A diagram's optional `lead` (2026-12-06, author on Bekhorot 14 D1) is a short chain of boxes drawn between the context and the shape, for an exchange the Gemara has before the sugya's own question (a challenge on the baraita and its answer); the context box only states the case or source. The prompt says so, and `check()` flags a context box that narrates the Gemara's answer ("The Gemara answers…", "the first answer") or a line label like (13b.8) in a box's text, which the renderer turns into a circular source chip. The same packing on BM 5 D3, BM 9 D2 and Bekhorot 10 D1 was fixed by hand (originals `*.before_lead`). **Decided (author, 2026-12-06): separate boxes, not a summary.** Tested by rerunning those four sugyot both ways (`diagram_pass.py --variant lead|summary`, runs `cmp_lead`/`cmp_summary`, $0.61; page `build_diagram_compare.py`, https://claude.ai/artifact/SrakjdPSj5xfgUijVrm3mq): drawn as boxes, every step and speaker came out right; summed up in the context box, the boxes ran 420–540 characters and Bekhorot 14 gave the anonymous Jewish-law answer to Abaye. `lead` is the default; `--variant summary` is kept only for the record. Kind `reasoning` (author, 2026-12-05): a logical argument backing a claim, no source and no challenge before it; green like an answer; "proof" stays for support from a source, "defense" only answers a challenge. "Color the sugya" (a button in each diagram's header, `paintSugya` in app.html) marks every box's words at once in its color; words two boxes share are striped, first box on top. Review round 2 (author, 2026-12-02): a rejected answer reads "Answer · Rejected" (it keeps its role); "Position refuted" is a pill; new kinds `assumption` and `shift` ("New understanding", what the Gemara moves to once the assumption falls), both teal since neither is an answer, the ✓ marking the one that wins ( BM 3 D3 hand-edited to show it); a contradiction draws its two sources joined by a two-way arrow with a line from its middle down to the clash (stacked with ↕ when narrow); dispute rulings carry a line (their own, or their position's) and are clickable; a later case's label gets room above it; clicking a box whose line is on another daf opens that daf with the box and line marked (`pendingDhl`, `dgAfterLoad`). Prompt: contradiction only when the Gemara sets two sources against each other, a source raised against an amora's statement is a challenge; each box's line is where that step is said; a conditional ("works out for X; but for Y…?") puts the question on the Y line. Known: some boxes' highlights on the daf scan land a row off (BM 3a.14; Bekhorot 13a.1 includes the Hadran) because the page's word layout misplaces those lines, not the diagrams. Sample run (2026-12-02, `--run sample1`, $7.72): all 41 sample dafim plus BM 21's span, each against its main outline version (Example for BM 3, Bekhorot 13, Chagigah 6; M where it exists; else the only outline) -> 156 diagrams; on the site since then (`WITH_DIAGRAMS = "sample1"`), and every English version of a daf shows them, each in the section holding its first line (the section a run named is used only in the version it read; Hebrew outlines get none). The model used the new kinds unprompted (assumption 16, shift 21, deflection 29, proof 56). Still proposing new shapes on ~25 sugyot, most of them one statement tested by a series of challenges and defenses ("ruling under fire", "challenged statement", "defended ruling"), i.e. a contest with one position: now standard (author): a `contest` may have one position, the tested statement or answer keeping its own label ("Rabba · Answer") and era colour, with the question it answers as its `source`; 13 of the run's proposals converted by script (originals `*.json.before_single`); the rest (question chains, principle and applications, "why each is needed") stay proposals. The visuals view (panel, windows, outline off) draws the outline's "Daf 11a" amud lines too, before the first shown section after each. Dafim with diagrams but no outline (2026-12-01): `write_runtime_diagrams` writes `diagrams/<Tractate>_<daf>.json` for every daf a diagram's lines cover (BM 21 and 22 for the yeush sugya); the page's `runtimeDaf` loads it and builds a visuals-only outline (`visOutline`, `outline.visOnly`: one "Sugya" section per diagram, its lines clamped to the daf) so the visuals view, sync and click-to-line work, while the Outline tool shows as having nothing ("No outline for this daf yet"), there's no title, summary, games or separate visuals panel, and nothing calls it an outline. Empty-state wording treats the outline as one tool among several: the Visuals window says "No charts, illustrations or diagrams for this daf yet". Not yet: folding into the outline pass, removing map_pass.py / `outline.map`.
- **Build the sugya** (game, 2026-12-07): the sugya diagram beside its Gemara cut into pieces (from the boxes' `line` + `ph`); drag each piece into its box; shared pieces go into each of their boxes; a harder level blanks about half the boxes. See GAMES.md. Play buttons ("Build it" on each diagram, "Fill it in" on each chart, "Match terms" on the key-term lists) open that game (`decoratePlay` in app.html). All games animate despite the device's reduce motion unless Settings → Study tools → "Follow my device’s reduce motion setting" (`prefs.gameCalm`) is on.
- **Bar and Settings, trimmed (author, 2026-12-04):** the outline-version pills (`#verSeg`) are never shown (the daf menu lists M/H/Example/V2); one book button (`#refMenuBtn` -> `#refMenu`, an `.hmenu`) opens Key terms (`openGloss`), Sages (the daf's `#swin`, else the Shas chart), Measures (`openRef('volume')`) and Resources, replacing the ruler (`#refBtn`) and bearded-face (`#sagesBtn`) buttons, which stay hidden for the code paths that click them. Settings → Layout: the three page choices are separate pills; Contents (`#railBtn`, `prefs.rail`) is gone (forced off); **Section pills** (`prefs.secPills`, body class `secpills`, default off) shows `#gPills` off the shiur (with the shiur they always show). Phone = `(max-width:860px),(max-height:500px) and (pointer:coarse)` (a phone in landscape gets the phone layout too; `narrow` and every phone media query). Phone: no עברית button (`?lang=he` still works), no Resources button (it's in the book menu), "Quizzes" (the " & Games" is `.lg`, hidden), `#outPick` 11.5rem with "(Example)" shortened to "(E)", Settings `position:fixed` below the gear (`setMore`). The phone bar is now the title plus two rows. The Study / Daf / Gemara / Shiur switch (`#paneSeg`) sits at the top of the panel on screen on every screen size (`placePaneSeg`: the text pane's `.gemhead`, or on a phone with the outline showing, the top of `#outCol`), and the daf page's own title (`#folio`) is hidden in the main pane, since the pickers name the daf (it still shows in the Daf/Text window). "English on the daf page" is no longer marked trial in Settings. Later the same day: Quizzes & Games left the bar (`#practiceBtn` is `display:none`, still clicked by code) and is the first item of the book menu when the daf has games; the text pane's daf-yomi button reads "Yomi". Phone: one row under the title (‹, the outline daf menu "Bava Metzia 3 (E)", ›, book, ?, gear); the masechet picker `#gTrac` stays in the pane row right after Study / Daf / Gemara / Shiur (author; it was briefly on the top row), and the daf-yomi button `#gToday` moves to the top row after the daf menu's › (`placePaneSeg`); `.nav` takes `flex:1 1 0` with the daf menu shrinking (min 5.5rem) and the spacer hidden, and `.gemhead` doesn't wrap (the masechet picker shrinks), so both rows stay one line from 360px up; On wider screens the English / עברית button (`#uiBtn`) is hidden too (only `?lang=he` reaches the Hebrew interface), the amud ‹ › sit in the pane row after the amud picker, and the button reads "Daf Yomi" ("Yomi" on a phone). The feature-tour offer (`.touroffer`) is a full-width card on phones (a wrapped pill had become a circle). the bar's ‹ › stay (narrower), the daf menu is a fixed 5.4rem, and the daf page's amud ‹ › (`.amudnav`, `AMUDNAV`) move from their own bar (`#gem .pagebar`, hidden) to the start of the zoom slider's row (`#gemFoot`, in `setupGemSlider`), so the pane's top line is Study / Daf / Gemara / Shiur + daf + amud + Yomi (tighter under 380px). The bar's study-tool pills (`.bar>.tools`: Resources, Quizzes & Games) are hidden on every screen; both are in the book menu.
- **Settings** are in tabs (Layout, Study tools (tab id still `outline`), Text, Reference, Feedback; `setSTab`, `prefs.stab`), with a one-line `.sh` explanation under choices that need one. Controls keep their ids. Pilot: BM 3 (Example, V2), BM 11 M, Bekhorot 13 Example, Kiddushin 2 M, Shabbat 38.
- **Study tools** (2026-11-30, author: the site is not "an outline plus extras"): the outline, charts, illustrations and diagrams are four separate tools. Switches at the top of the outline side (`#tools`, class `toolrow`, sticky; `prefs.tools[k]===false` = off, default all on; a tool with nothing on the daf is drawn dashed, title "No … on this daf"; diagrams count `.ado-diagram`, so the diagrams session must render each diagram as an element with that class inside its section's own body). `applyTools()` in app.html does everything: outline on = as before, with a kind switched off hidden in place (`#outline[data-hide-charts|ills|diagrams]`); outline off = the renderer's new `AnyDafOutline.visuals(container, outlineEl, {kinds, onSection, ...})` (`#vis`, `visView`): each section owning a chosen visual, under the path of sections above it, its heading and its summary line, copies of the outline's own charts/pictures (same numbers); sections with nothing are skipped; a click = `setCurrent(id,true)` (text and audio follow); scrolling it drives `current` (`sectionAtLine` reads `visView.els`); everything off = `#toolsNone` with buttons to turn one on. **Visuals in their own panel** (`prefs.visPanel`; since 2026-12-04 not a setting: the Charts / Illustrations / Sugya diagrams switches sit in one `.vgroup` with an arrow `.vsplit` that breaks them off, and `#tools2`'s group has the arrow that merges them back; the arrow shows only where `canVisSplit()`): `#visPane` beside `#outPane` inside `#outRow` (toward the text side; `.main.vispanel`), only when wide (≥1200px), not phone, not Daf at center, not Text, outline on and a visual on; it follows `current` (`vis2View.mark(id,true)`), the outline hides those visuals and shows a ▦/◩/⤳ mark in each heading (`visMarks`, `.ado-vmk`); widths: the text side has its own `prefs.gemvw` (default 30%), the visuals `prefs.visw` (25–65% of the outline side, divider `#gVis`). **Daf at center**: the switches hide; the strip's Outline / Charts / Illustrations / Diagrams buttons are the tools, each its own window (window keys `outline`, `charts`, `pictures`, `diagrams`; filled by `visuals()` with one kind, `FWV`), and a visual whose window is open hides from the outline window, leaving a mark. Phone: the "Outline" button is now "Study"; the switches scroll sideways. `outScrollTo(id)` scrolls whichever view is showing. Tour step "Study tools", guide section "The study tools" (`[[show:tools]]`, `[[show:vispanel]]`).
- **All terms on the daf** (Settings → Outline, "Key terms / All terms on the daf", `prefs.allTerms`): `daf-processor/more_terms_pass.py` (Batch, Sonnet 5, ~7¢ a daf) lists the daf's other terms in groups legal / background / realia (hermeneutics, measures, people, places, idioms left out) -> `05_more_terms_<tag>.json`; built into `keyTerms` marked `more`, shown in the glossary with a group label and linked in the outline; never in the top list or the games. Pilot: BM 2–5 and Bekhorot 13, V2.

#### Print and download (2026-12-06)
Our own PDF, not the browser's print dialog. The printer button on the bar (`#printBtn`, window `#prDlg` in
app.html) chooses this amud / this daf / up to three dafim in a row (each daf's outline in the version being
read, else its first), what to include (Outline, Charts, Illustrations, Sugya diagrams; Daf summary, Key terms,
Gemara text with the Sefaria credit, Quiz with answers at the end), Letter or A4, portrait or landscape
(remembered as `prefs.print`); the detail level and shiur insights follow Settings. `api/pdf.js` (Vercel
function, `@sparticuz/chromium` + `puppeteer-core`, loaded with `import()` since both are ES modules; packages in
`prototype/site-package.json`, which the build writes as the site's package.json; 2 GB, 60 s in vercel.json)
opens `print.html` (`prototype/print.html`, built with the renderer and sprite; query k, amud, inc, level, shiur,
only) in headless Chromium and returns the PDF with the logo and "Illustrated Talmud" in a running header and
page numbers in the footer. Outline off = the renderer's `visuals()` view; one amud = sections whose lines touch
it (`forAmud`); a diagram or chart wider than the page is shrunk (`fitWide`). About 6 s for the first request on a
cold instance, 2–4 s after. One chart, illustration or diagram is downloaded from the print window (author, 2026-12-06: not a button in each
box; the per-visual Download pill was removed): "What to print" → "One visual" has one menu (`#prOne`), grouped Illustrations, Charts, Sugya diagrams (optgroups;
three separate menus took too much room, author), number and title, an illustration's caption when it has no title; the one in the section being read, or the next, is
chosen; a kind the daf lacks is left out), with its own format switch: Image (PNG, 2x), PDF (one page, from `api/pdf?only=charts:2`), and for
illustrations Drawing (SVG, made in the browser with the sprite symbols it uses, `downloadSvg`). `stampVisuals` still
marks each visual `data-vi="charts:2"` + `data-vk`. The quiz is no longer offered in the print window (author: quizzes
need their own handling); print.html still supports `inc=quiz`. Test locally: `CHROME_PATH=<Chrome> PRINT_BASE=http://localhost:7830
PRINT_PATH=/print.html` and call the handler from node (python's server has no clean URLs or functions).
**Word and PowerPoint (same day):** the print window's Format switch (PDF / Word / PowerPoint, remembered in
`prefs.print.fmt`) sends `fmt=docx|pptx`. The function loads the same print page, reads its content in order with
`window.__model()` (print.html: blocks of text runs with bold, italic and color as shown, skipping whatever is
hidden; charts as table cells; pictures and diagrams marked `data-shot` on the drawing / diagram body), photographs
each picture and diagram at 2x, and builds the file with `prototype/lib/export-docx.js` (`docx`: real headings,
bullets, charts as Word tables (each cell's drawings, `.ado-pics`, and outcome icons, `.ado-badges`, photographed
too and set in a line above the cell's text, at most 0.85 of their screen size; 2026-12-07. PowerPoint tables can't
hold pictures, so there they stay text), Gemara as a two-column table, Hebrew paragraphs and tables right to left, logo in
the header, page numbers) or `prototype/lib/export-pptx.js` (`pptxgenjs`, required as CommonJS: its ES build fails
on Vercel; 16:9, a master with the logo, a slide per daf, outline sections split at ~1,000 characters a slide,
charts as PowerPoint tables (autoPage), each picture and diagram on its own slide, a question to a slide, answers at
the end; no Gemara text on slides). The build copies `prototype/lib/` to the site. Measured live: Word for one daf
with everything 12 s; PowerPoint for three dafim (143 slides) 27 s; the function's limit is 60 s. Checked with
Quick Look previews (`qlmanage -p -o DIR file`), not in PowerPoint itself.
Not yet: diagrams as editable PowerPoint shapes (they're images); Hebrew wording in the print window.
**Written shiur (same day):** "Written shiur" in the print window's Include list (checked by itself when the reader
is on the Shiur pane; hidden for Hebrew outlines, which show no shiur) prints the daf's shiur (`d.shiur` blocks) in PDF
and Word, as the apps' print does: its own headings, and each Gemara passage it quotes set off with the Hebrew and
English. For one amud, the blocks from that amud's marker to the next. Not on slides, like the Gemara text.
While a file is made, a window of its own (`#busyDlg`, `busy()` / `busy.done()` / `busy.fail()`) stays front and center over the print window with a spinner, then says it's ready (closing itself) or shows the error with Close.
**Page fitting and layout (same day, after the author's Bava Metzia 3 PDF, whose diagram split across pages 10–11):**
`fitVisuals()` in print.html tries every chart, illustration and diagram on a page of the reader's orientation and
on one turned the other way (the turned one wins if it needs fewer pages, or the same number at a scale over 0.12
larger), then shrinks it to fit one page (CSS `zoom`, laid out at `width = W/scale` so it ends exactly page-wide),
down to a floor (`MIN`: charts .75, illustrations .3, diagrams .65; 15% lower when it is under 1.2 pages at the
floor, so a sliver isn't carried over). A turned visual gets class `pg-flip` (`@page flip` in the other orientation;
api/pdf.js passes `preferCSSPageSize`). Past the floor a diagram is cut by `sliceDiagram()` in the gaps between its
boxes ("Sugya diagram N, continued"; slices are overflow-hidden boxes with 40px side room, and the diagram's
sticky header is static in print), and a chart breaks between rows. The Gemara, the shiur and visuals placed after
the outline each start a new page (`h2.part.np`). Print window: "Charts, pictures and diagrams" In the outline / All
after the outline (`vis=after`: a pointer "Chart 2 (after the outline)" where each was), and Order As they come /
Grouped by type (`grp=type`, a titled part per kind), shown only when they apply; saved in `prefs.print.vis/grp`.
Word gets a section of the other orientation for each turned visual and page breaks for `np` parts; PowerPoint
ignores both. Seen on the sample: Bava Metzia 8's wide diagram 3 and Bekhorot 14's chart 2 and 17's diagrams turn;
Bava Metzia 3 and 6's long diagrams now fit one page (at .57/.60).

#### Read aloud for charts and diagrams (2026-12-07)
For readers who learn better by hearing. The renderer puts what each chart cell, row label, caption, diagram box, dispute
outcome and diagram title says on it as `data-say` (`sayText`/`sayJoin` in outline-renderer.js: a cell reads its row,
its column and itself, "The garment (our Mishnah). Ruling: Each swears and they divide it"; a box its speaker and kind,
then its text). `AnyDafWeb/demo-video/capture/say_collect.mjs OUT.json key...` (served site on :7830) gathers the strings
per daf; `daf-processor/say_audio.py OUT.json --keys k1,k2 [--dry-run]` speaks each unique string with the YCT read-aloud
voices (ElevenLabs `eleven_v4_turbo`, `mp3_44100_64`, Female eve / Male adam, as on the YCT site), cleaned for speech
first (R. -> Rabbi or Rav, b. -> ben, ! -> .), saves `outline/say_audio/<voice>/<sha1>.mp3` (gitignored), uploads to R2
`italmud-say/v1/<voice>/<sha1>.mp3` (public r2.dev), and records which dafim have audio in `outline/say_audio/dafim.json`
(inlined by the build as `SAY`). The hash is SHA-1 of the displayed string, which the page computes too, so **changing
what a cell says (renderer wording, outline text) silently drops its audio until say_audio.py runs again**; cleanup
changes need a new version folder (`V`). Page: on dafim with audio, each chart caption and diagram header gets a speaker
button (Listen: a click on a cell or box reads it, and resting the mouse 0.7 s on one reads it, Settings → Study tools →
"Read a cell or box when I point at it") and a play button (Read all, in order; becomes stop). The part being read is
ringed amber. Voice in Settings (`prefs.sayVoice`, `prefs.sayOn`, `prefs.sayHover`). English interface only.
**Read all skips the repeated row heading (author, 2026-12-07):** a clicked or hovered cell says row, column, cell (`data-say`); in Read all each cell says only its column and itself (`data-say-seq`; `sayPlay` uses it while `sayAllBtn` is set), the row heading cell having said the row once. `say_collect.mjs` gathers both strings, so a daf's audio must be made after this change or Read all skips cells (a missing mp3 is skipped). **Plain words in charts:** the outline prompt now says legalese ("bailee", "bailment", "tortfeasor") is written as the Talmudic term (*shomer*, *shomer chinam*/*sachar*, *shemirah*) or plain English; the existing outlines still say "bailee" about 470 times across 61 dafim (repair like `fix_key_term_english.py` is pending the author's OK, and must precede the audio run since text changes the hashes).
Cost measured: 0.22 credits a character. All 87 English outlines on the site: 4,496 unique strings, 784,770 characters for both voices (~173,000 credits; before the Read-all strings were added).
**Audio made (2026-12-07, author's scope: the Bava Metzia dafim, default version = M, Example for BM 3, half in each voice):** female (eve) BM 2–6 (6,929 credits), male (adam) BM 7–11 (11,192 credits), BM 3 Example both; 18,121 credits for the run, plus about 3,330 for BM 3 earlier. Other versions (H, V2) and other masekhtot have none; the page falls back silently where a daf has no audio, and a daf with one voice offers that voice. Not done: the author's check of rare terms (mu'ad, tzerorot, yehei munach) before a bigger run; listen to a few on BM before spending more. **Fixes after the author listened (2026-12-07):** `data-say` stopped at the first double quote (the attribute was not quote-escaped: `escA` in the renderer); a leading number read as a list item ("Two. Holding a garment"), so numbers now always carry their noun ("Two people holding a garment"; rule in the outline and diagram prompts, existing BM text repaired), and a participial phrase before a verb gets a comma ("two people holding a garment, swear and split it"); while a cell or box is being read, pointing at another does nothing (`sayBusy`), a click still moves on; the player's default voice is female, as Settings shows. Re-voiced the changed strings (3,513 credits), then the other voice for BM 2-11 (19,387), so BM 2-11 (M; Example for BM 3) have both voices; the run total is about 21,600 plus BM 3's earlier 3,330. Choice not built: on-the-fly voicing (a small server holding the ElevenLabs key, cached per string) as a fallback for strings with no audio.
**"Bailee" fixed (2026-12-07):** `fix_bailee.py`-style replacement (bailee -> *shomer*, unpaid/paid -> *shomer chinam*/*sachar*, bailment -> *shemirah*; no asterisks inside SVG) applied to every English sample outline and diagram that had it (BM 2, 3, 5, 6; originals in `outline/bailee_backup/`, kept out of the globbed `diagrams/*` folders, which the build reads); no other sample daf had it. The Gemara's own English translation still says "bailee" (source text). The 61-daf corpus outside the sample still has ~470.

#### About page and oversight line (2026-12-07)
Under the bar's "Illustrated Talmud" a line reads "Under the Torah and educational oversight of Rabbi Dov Linzer, Rosh HaYeshiva" (`.btw`/`.ov` in app.html; Hebrew in `HEW`), linking to the site's own About page. `about.html` (`/about`) is written by `build_prototype.py` (`ABOUT_BODY`, `about_page()`): the site's approach, Rabbi Linzer (photo hotlinked from yctorah.org), sources and thanks, then YCT. The help menu's About item opens it (the YCT page it used to open is password-protected).

#### Session history
`AnyDafWeb/SESSION_LOG.md` is a dated index of the long Sept–Dec 2026 build session ("iTalmud web build"): topics, decisions, and which CLAUDE.md section records each. New features go in their own sessions, named for the topic.

#### Help panel / user's guide (`AnyDafWeb/guide/`, 2026-11-29; chapters and the ? menu 2026-12-02)
The user's guide is drafted in a Claude Doc ("Illustrated Talmud: User's Guide (draft)", https://claude.ai/artifact/KLFUcaXkAgkHTysDF8EDwp, which also holds the Appendix on sources and methods, for the author only). The site's copy is `guide/guide.md` (no Appendix; keep it in step with the doc by hand; the doc stays one flat document). `[[show:x|label]]` there is a "Show me" button running `HELP_SHOW.x` in app.html, which rings the part of the page (`ring()`, following it while it scrolls) and opens or does what the text describes. `guide/build_help.py` turns it into the panel's HTML (`__HELP__`) and JPEG screenshots (`help/img/`), both run by build_prototype.py. Screenshots: `node ../guide/shots.mjs [names]` from `demo-video` (full screen, the feature ringed; the recording browser's prefs set `tourSeen` so the tour doesn't cover the shots).
**The guide is chapters, not one flat page** (author, 2026-12-02: a flat document reads as "read all of this"). guide.md conventions: `## Chapter`, then `> one-line description` (shown on the front page), then optional `@walk <name>` (that walkthrough offered at the chapter's end); a paragraph opening in bold is a part of the chapter (`id="h-<chapter>--<part>"`, listed under "In this chapter"); `@group Name: chapter, chapter` and `@howto Words -> chapter--part` at the top build the front page (build_help.py asserts every chapter is in one group and every target exists, and puts them in `#helpMeta`). The panel (`#helpPanel`, docked left by default, ⇄ moves it right (`prefs.helpSide`), resizable; full screen on a phone; a side panel, not a popup, because Show me needs the page visible) shows one view at a time (`helpGo(view, anchor)`, `prefs.helpView`): the front page (`#helpHome`: "How do I…?" pills, the chapters in groups Start here / Studying the daf / More, then "Learn by doing": the tour and the walkthroughs), or one chapter (its parts at the top, its walkthrough and the chapters either side at the end; "‹ Contents" goes back). Search lists the matching parts with a line of context (`#helpResults`); a result opens its chapter at that part, lit briefly. The study tools chapter was split into "Outline, charts and illustrations", "Diagrams" and "Arranging the page".
**The ? button opens a menu** (`#helpMenu`, `setMenu`): User's guide (opens the panel), Take the tour, What's new (`WHATSNEW` in app.html: dated items, each with its walkthrough; opening it marks them seen, `prefs.newSeen`), and the six walkthroughs. An amber dot on ? while What's new has unseen items; "New" tags on the Diagrams switch, Settings' Layout tab and "Links in the text" until the reader opens What's new or takes that walkthrough (`updNew`, `prefs.walked`). A first visit (`FIRST_VISIT`: nothing in localStorage yet) marks What's new seen. The first time a returning reader opens a daf with diagrams (not on a visit that had a tour), a bar offers the diagrams walkthrough once (`prefs.hintDiag`). Hidden in the Hebrew interface (the guide is English only). `?help` opens the panel; `?show=<action>` runs one Show me on load (the doc's "Show me ↗" links use it); `?tour` / `?tour=<walkthrough>` start one.

#### Demo video (`AnyDafWeb/demo-video/`, 2026-11-25)
A 45-second demo of the site (Bava Metzia 3 example), 16:9 and 9:16: Playwright takes from the live site, edited in Remotion. See its README. Re-record the takes (`node capture/scenes.mjs`) if the site's look changes. A 90-second version (2026-11-25): takes `capture/scenes90.mjs` (adds Open all, the daf summary's links, chart/illustration tours, the relationships graph re-centring and the family tree, the coin scale, Fill in the chart, Term match, the language switch, a Shas source, and Hullin 88a's word lookups), edit `src/cut90.ts`, compositions `Demo90-16x9` / `Demo90-9x16`. The recorder logs each click and scroll to `public/clips/<take>.marks.json`; cut to those times. Found while recording and fixed on the site: the games' markdown showed raw asterisks for italics inside bold, and dragging a card selected text behind the window. The glossary, Sages and measures windows now open over the outline (`toOutlineSide` in app.html; the measures popup is moved by a MutationObserver so the shared kit is untouched); a window the reader dragged stays put. Calm cuts (2026-11-26, after the author found the first cuts too fast): one slow take per feature (`capture/beats.mjs`, camera targets logged with `L.focus`), played at about 1x with one caption each; `src/calm.ts` lists the cuts (calm90, calm60, and three 30 s cuts: study, reference, practice); narration script for calm90 in `voice/calm90/`. The 2-minute cut `calm120` (2026-11-26) has a Features card before each feature (the list grows by one line each time, then shows whole at the end; `src/pieces.ts`) and one chapter per feature (`tools/chapters.mjs`, embedded in the MP4s, plus a YouTube list); narration script `voice/calm120/`.

#### Overview charts (2026-12-07)
Reference charts for topics across a masechet (shomrim, avot nezikin, korbanot, tumah, 39 melakhot). Data in
`daf-processor/outline/overview_charts/*.json`; only `"status": "approved"` ships. The build writes
`data/overview_charts.json` and `charts.html` (/charts) on every build; the book menu shows "Overview charts" when
the masechet has any (`chartsHere`/`openCharts`, window `#cwin`); Settings → Study tools "Pictures in charts"
(`prefs.chartPics`, body class `ado-nopics`). The window: the masechet's charts as buttons, "All charts" (all of Shas by
seder, tick to download several), Print and Download through `api/pdf.js?ov=id,id` (print.html overview mode). Format, wording rules and the review page: `AnyDafWeb/RESOURCES.md`
("Overview charts").

#### Reference: weights, measures, money (from Illustrated Mishna, 2026-10-28)
The popup and Reference box of imishna.com/reference, in iTalmud. **Single source: the reference kit,
`AnyMishnahWeb/reference-kit/`, shared with Illustrated Mishna (it must stay at that path).**
`build_prototype.py` reads `measures.json`, `measures.js` and `measures.css` from it on every
build and uses them unchanged, and copies its `img/` folder to the site's `img/measures/` (as
`build_site.py` does). There is no copy in iTalmud; never edit measure code, data or images here:
edit the kit, then rebuild and redeploy both sites. iTalmud adds only its own page styles in
`app.html` (theme variables for the popup, `box-sizing`, the button's place in the bar). Page side (`app.html`): a ruler button beside the gear, Settings "Measures:
U.S. / Metric" (`prefs.units` -> `<html data-units>`; the kit refills the open popup), the
Settings panel carries class `opts` so changing units doesn't close the popup, and a tap on a
measure doesn't move the outline, the other pane or the audio. `reference.html` (`/reference`) is
the box on its own page. English only: hidden in the Hebrew interface, no markers there.
**Markers** (`renderer/measure-tags.js`, at display time): units become
`<span class="mu" data-m=key>` (dotted underline, author's choice). **They are marked in the
outline only** (author, 2026-10-28: the tools live with the outline, and the Gemara is long and
dense): the renderer's `measures` option (`muOut` in app.html) runs on gists and bullets, each
unit once per section (hideable Detailed/shiur bullets don't use up the mention). The Gemara
marking is built but off: `MEASURES_IN_TEXT=false` in app.html (it covers the Gemara's English and
the shiur's Gemara quotes). Rules: a number right before the unit ("four cubits", "two hundred
dinars"); "a"/"an" counts except for finger, bath, span and the transliterated *amah*/*amot* (an
*amah* is usually an *amah ivriyah*); English words that are ambiguous (sea, log, bath, finger,
span, hin, dried fig, shekel, ris, mil) need the unit's Hebrew word in the same line, so in the
outline (no Hebrew) they are never marked; a shekel is skipped in a line quoting a verse (the
sacred shekel is a sela); "a/one hundred dinars" is a maneh only when the Hebrew says מנה.
Davidson's forms and the outlines' transliterations (*tefachim*, *kezayit*, *se'ah*, *perutah*,
*zuz*...) are both listed. Corpus check of the Gemara rules (node over `daf_text/`): 5,616 of
82,001 lines would get a marker. Davidson bolds and italicizes inside units ("a
**quarter**-*log*"); `tail()` wraps the part whose tags nest. Back burner (TODO.md): whether
terms, sages and measures should link from the Gemara when the outline is closed. Later (TODO.md): the ruler
button becomes a "Reference Tools" button with this tool, the global glossary (in sections, per
GLOSSARY.md) and a Shas-wide Sages chart.

#### Vilna cross-references (data built 2026-10-31; not yet in any interface)
Ein Mishpat, Mesoret HaShas (other Gemarot, Tosefta, Mishnah, Midrash) and quoted verses, per Gemara line.
`daf-processor/build_xrefs.py fetch|build` (no API) streams Sefaria's link export (`gs://sefaria-export/links/`,
links0..16) into `xrefs/cache/` and writes `xrefs/<Tractate>.json` (gitignored, line numbers as in daf_text;
line "0" = linked to the whole amud) and `outline/xrefs_coverage.md`. Verses are read from the text, not from
Sefaria's unlabeled Tanakh links: Wikisource's "(דברים כב, ג)" and Davidson's "(Deuteronomy 22:3)", combined
(they differ often and both are real). Sukkah's Ein Mishpat rows are labeled `ein mishpat`, everywhere else
`ein mishpat / ner mitsvah`. Shekalim, Kinnim and Middot have no Bavli links. Clicking a line already moves the
outline and audio, so the interface needs its own marker on the line. `build_xref_review.py` makes the review
page beside the scans (https://claude.ai/artifact/CFczhahr35ZV6qyaioQtda; answers in its `reviews` collection).
**The numbers are not reliable as they stand**: Sefaria (and Wikisource, which shares its errors) misread
Rashi-script numerals (author's catch, BM 2a:2: Rambam טוען ונטען 9:1 for 9:8, ח read as א).
`check_xrefs.py fetch|check` (no API) downloads the cited books to `xrefs/sources/` and compares each line with
the passage it cites and with the passages a misread letter, a number ±1/±2, the other amud or daf ±1 would
name -> `outline/xref_check/flags.json` (2,548 flags), `weak.json` (overlap too low to tell), `report.md`.
Alternatives on the line's own amud are skipped (they always match). `judge_xrefs.py build|submit|harvest`
(**Batch API**, Sonnet 5.5, effort low) has a model judge each flag and a 200-reference sample of the weak ones
-> `judged.json`, `report_judged.md`. Run 2026-11-02: 2,674 requests, $7.36, plus a rerun of the 219 Semag/Tur
requests ($0.83, `--works smag,tur --tag long`), because a long unit cut at 1,800 characters hid the matching part;
now a long unit is shown at its best-matching 2,400 characters (`best_window`). Result: 1,083 flags judged wrong
(the suggested passage is right), 1,372 kept, 16 neither/unsure. Weak-match sample: 13% judged wrong, mostly
links on the wrong line or Semag numbering rather than misread letters. `build_judge_review.py` makes a sample page
for the author to measure the judge (https://claude.ai/artifact/LW5S9iu64iBBcEjtGbgxnX, answers in its `judgments`
collection); corrections are accepted only after that. **That judge run was flawed** (author's catch, Shabbat
104b:4): it compared a reference with its whole line, so on a line with two notes (ט on ואפצא -> Gerushin 4:2,
י on כתבו באבר -> 4:1) one note's reference "lost" to the other's, and many "corrections" were just the line's
other note. Sefaria's links carry no note letter or word. `em_notes.py fetch|build` (no API) reads Hebrew
Wikisource: its "עין משפט ונר מצוה/<tractate>/פרק X" pages give each note's letter and contents, and its Gemara
pages mark each letter on its word (`{{שוליים|ט}}ואפצא`; aligned to Sefaria's line numbers by word matching)
-> `xrefs/em_notes/<Tractate>.json` (per line: each Rambam/SA reference's note letter, word, the Gemara it
covers, and status on_line / other_line / no_note / no_marker). Only 24 tractates (Moed, Nashim, BM, BB,
Sanhedrin, Makkot, Shevuot) have Wikisource Ein Mishpat; Nedarim's Gemara pages have no letter markers. Notes
come as templates, wiki links and plain text (מיי' פ"ז מהל' נדרים הלי"ז, מיי' שם, טוש"ע שם סעיף לו, הלכה ו-י);
`note_refs()` reads all of them. 91% of Sefaria's Rambam/SA references there match a note on their own line.
Agreement proves nothing (Wikisource shares BM 2a:2's 9:1), but disagreement is evidence.
`recheck_xrefs.py` (no API) sorts the judged Rambam/SA flags: same note cites both numbers, or the suggested
number is its own note (both dropped: 256 of 694 proposed corrections), Wikisource has the suggested number,
or scored against the note's own words -> `rechecked.json`; `recheck_xrefs.py disagreements` lists the 336
references where Sefaria's number differs from Wikisource's by a possible misreading -> `disagreements.json`.
`rejudge_xrefs.py build|submit|harvest` (**Batch API**, Sonnet 5.5, effort low) asks again about the Rambam/SA
numbers still in doubt plus the disagreements, showing the note's letter, its marked words and the full note
(618 requests, $2.44, 2026-11-02) -> `rejudged.json`: 447 change to the other number, 137 keep Sefaria's, 34
neither/unsure. `build_rejudge_review.py` makes the sample page (https://claude.ai/artifact/8tmKdHXQKDU9KWPtR9sYP6,
answers in its `rejudged` collection); the earlier judge page is superseded for Rambam/SA.
**Author's review (2026-11-08):** "Change to B" 47 of 50 right, "Keep Sefaria's" 13 of 15; the "neither"
group showed a new error class, a wrong Rambam *book* (Sefaria "Ownerless Property 10:13" for *Bikkurim* 10:13).
That exposed two faults in `em_notes.py`, both fixed: Rambam matching compared chapter:halakha but never the book
(now `rambam_book()` maps Wikisource's Hebrew names and abbreviations to Sefaria's titles, `xrefs/meta/rambam_books.json`,
and `BOOK_ALIASES`), and wiki-link targets with multi-word books ("זכייה ומתנה יא" read "ומתנה" as chapter 501),
whole-chapter links ("ופ\"ו כל הפרק", stored as `nums: [ch]`) and words inside a Semag link ("תשעה באב" = 775)
were misread. Several review cards had shown a note from another line because of this. After the fix 31,806 Sefaria
Rambam/SA links match a note on their own line. `recheck_xrefs.py wrong_book` lists links whose book differs from
the note's (40). **Corrections are set changes per line** (remove / add, ranges added halakha by halakha; a ref the
note also lists is never removed): `build_corrections.py` writes `xref_check/corrections.json` (model's verdicts +
`author_overrides.json`, the author's notes from the review page, which win on their line) and `to_review.json`.
`build_final_review.py` makes the page for to_review (https://claude.ai/artifact/H4pX3MnYF563M4biZ1KvzC, answers in
its `final_review` collection; each card shows the notes whose letters sit on that line). `rejudge_xrefs.py --delta`
judges only what the note fixes newly put in question and merges into rejudged.json.
**In the site (2026-11-08):** `build_xrefs_site.py` writes `xrefs/site/<Tractate>.json` (Sefaria's links with
corrections.json applied; to_review items and any other reference the model judged wrong or undecided held back;
Ein Mishpat refs carry their note letter and marked words; ~6.5 MB), which `build_prototype.py` copies to the
site's `xrefs/`. app.html (`decorateXrefs`, on Gemara lines and on shiur quotes by their line label): Settings "Margin
sources" = Under the line (default: one pill per kind, "Halakha · N" / "Shas · N" / "Verse · N", each opening its
list; Ein Mishpat grouped by note, led by the words it marks) / In the margin (a dedicated, narrow (6rem), ruled column
down the right of the Gemara and shiur panes, mostly empty, with a line's sources at its top: no headings, one kind
per block, each link on its own line in the kind's color; an arrow at each pane's top right folds it away
(`xrShut`, `prefs.xrShut`), leaving small colored dots on lines with sources that reopen it; `xrFit()` gives a line room when its
sources run longer than its text; falls back to pills when the pane is under 540px, a container query on
#textPane / #shiurPane) / Off
(`prefs.xrMode`). Colors by kind: blue halakha ("Rambam"/"SA" in --blue, their links in --l2), --amber Shas (Mesoret HaShas incl. Mishnah, Tosefta, Midrash),
--link verse. **Every source opens in a window on the page** (`xrOpen`, ported from the YCT site's
`sefaria-popup.js`: Sefaria's /api/texts, א / אA / A, "Open on Sefaria"). The window shows the whole section the
source is in (`xrLoad`: `context=1` gives the chapter of Rambam / SA / Mishnah / Tosefta / Tanakh and the requested
range; a Gemara source loads both amudim of its daf), with the source marked (`.hit`) and scrolled to. The Ein
Mishpat letter is not shown, the Semag and Tur are left out of the site's data (`SKIP_WORKS` in build_xrefs_site.py),
and within a ruling each work is one row naming it once ("Rambam Robbery and Lost Property 17:10; Ownerless Property
and Gifts 4:9", "SA CM 268:5, 243:23", `xrWorks`) with a hairline between Rambam and SA (author, 2026-11-08). Settings "Rambam references: English / Hebrew"
(`prefs.rmNames`, `RAMBAM_TR` in app.html, spelled by transliteration.md: *Chovel u'Mazik*, *Zekhiyah u'Matanah*). The letter only groups a ruling's sources; the list leads with the words it
marks, the margin separates rulings with space. A Bavli source's window also has "Go to
this daf", which opens it in the site at the line (`xrLand`); ctrl/cmd-click opens Sefaria. Clicks in the lists
don't move the outline or audio (`xrClick`). Rebuild `xrefs/site/` and the site after any new corrections. On the daf page
(`drawPageXr`, `pgFit`, `pgShut`): as in the text's margin, a panel of the sources beside their lines, inside the page
wrap so it moves with the page when scrolled or zoomed. It covers only the page's outer margin, from a little past the
layout's rightmost Rashi/Tosafot box to the page's right edge, so at every zoom it starts close to the commentary
(at least 4.5rem; dots scale with `--pz`). A right-click, or on a touch screen a half-second long press (our own timer in `pan()`, since Safari on
iPhone/iPad sends no contextmenu; Android's follow-up contextmenu is swallowed via `longAt`), on the Gemara, Rashi or Tosafot on the
daf page opens that one passage from Sefaria in the source window, and moves nothing else (a plain tap still moves the
outline and audio) (`pageHelp`; א / אA / A, no surrounding section: a comment is found among its line's comments by its
dibbur ha'matchil). When the click lands on a printed word, the window opens with that word already looked up (`wordAt` reads the compact layout's `w`: per Gemara label and per comment, one row per printed line, `[y,h, x,w,i, ...]` in ten-thousandths of the page, `i` = the word's place in Sefaria's line (page_layout numbers words by Wikisource's text, where ת"ש / דא"ר are one word; `compact.renumber` maps them to Sefaria's words from daf_text, 2026-12-05, ~40% of lines shift; the R2 copies for dafim without an outline keep the old numbering until the next `upload_r2.py`); `pickWord` finds it among the window's `.hw` spans). The same right-click / long press on a Hebrew word in the Gemara or shiur pane does it too (`textWord`; a shiur quote starting mid-line is offset to its place in the line); plain clicks there still move the outline and audio (author, 2026-11-30). The looked-up word is marked in amber where it was clicked while its window is open (2026-12-02; `markWord`, `xrMarkCtx`): in the Gemara and shiur panes by the CSS Highlight API (`::highlight(wsel)`, no change to the text), on the scan by a box from the layout's word boxes (`.wsel`); a click on another word in the window moves the mark. Pointing at a Hebrew word marks it faintly (`whov`, `hoverWord` on the scan) as a hint that it can be looked up. The window's `close` event fires late, so it clears the mark only if the window hasn't been reopened. **References in Rashi and Tosafot** (2026-12-02): `crParse(text, tractate)` reads the Vilna's bracketed references, (זבחים דף פט.), (דף כו:), (יז:), (ב"ק דף עד. ושם), (שמות ט״ו:ב׳), (פ"ב משנה ה), (במס' כלאים פ"ט משנה ד'), into Sefaria refs: a daf with no tractate is the current one, "שם" the last tractate named in the comment, a ב prefix is dropped, the daf must be within the tractate; `(שם)`, bare numbers and prose stay plain. Done in the browser, no data build. In the passage window (`crLink`, comments only) they are amber links (`.cref`) that open the source in the same window with ‹ Back (`xrBack`, `crGo`); on the scan (`drawPageCrefs`, from the compact layout's comment text and word places, which count `dh.split()` then `text.split()`) a dashed amber underline whose tap opens it (`PLK` kind `r`); hidden when Margin sources is Off. On the dafim checked, about 85% of brackets link; the misses are mostly "(שם)", verse fragments and typos. Unbracketed mentions (לקמן, בפרק המפקיד, ירושלמי) are not linked. **Gemara sources as the daf page** (2026-12-03): a source window for a Bavli ref opened with no `opt` (margin sources, Rashi/Tosafot references) has a Daf / Text switch (`.xsrc-view`, `xrOpen(ref,href,opt,keep,view)`); Daf (`pagemode`, `xrDafView`) shows the cited amud's scan with its lines outlined (`.xhl`, from the layout's `g` boxes), ‹ › for the neighboring amud, − + zoom (`prefs.xpgZoom`, 100–300%). The scan and layout are this daf's own when it is the daf on screen, else `api/dafImage` (via pages.json) and `api/layout`. Settings → Text → "Gemara references open as" (`prefs.xrRefView`, default text) picks the first view; Back keeps each step's view. (`xrPage` is an existing variable, the page's margin sources: hence the name `xrDafView`.) Sefaria's English for Rashi and Tosafot is sparse (none on Bava Metzia 11a, for one); then the
Hebrew shows with a note. each Hebrew word there looks itself up in Sefaria's dictionaries (where an amud has a saved word glossary, `glossary/<Tractate>_<amud>.json` from `daf-processor/word_gloss_export.py` after `word_gloss_run.py fix` (a targeted run lays its senses over a base run, saved in the run's `base.txt`: run8's is run7m; fix() refuses a targeted run with no base, since it would drop the other senses; `word_gloss_recheck.py forms|choose` gives words left with no entry a second choice from candidates widened by the dictionary forms the model names, 9 of 14 on run8, $0.06), a Gemara word first shows its saved gloss, the chosen Jastrow/Klein entry opened at its sense, a Sages-chart link for a sage's name and "Report a mistake" (`outline_feedback`, kind `word`); "More from the dictionaries" runs the live lookup below; 8 test amudim so far)
(`/api/words`, Jastrow and Klein only: BDB is Biblical, Ben Yehuda Hebrew-only; author 2026-11-09). A Gemara word first shows
Steinsaltz's gloss of it in that line, from the saved `hx`: his bold run with the word and what follows, usually a bracketed
translation (`steinFor`); the bracket's word for the clicked word (only if it shares ≥2 letters and about half, in order,
near the same position, or is a one-word bracket after the run's last word) is looked up in Klein for an English line
(`kleinGloss`; a Klein root that Jastrow's entries for the Gemara word name wins, so ושישנה under וליתני is שנה "to repeat" via
Jastrow's "v. שָׁנָה", not שׂישׂ), and steers the entries (`guided`: headword is one of its forms, or the entry's opening names one, as
Jastrow's אֲמָא II "v. אמר" for תימא [תאמר]). A hand-written list of ~90 common Aramaic words (`COMMON`, for the author's
review) shows for Gemara words. Entry order: guide, an entry for the whole word, then Jastrow first everywhere (author, 2026-12-01; it was Klein first for Mishnah / Rashi / Tosafot, and for an exact PBH word in Klein), an entry spelled with the vocalised word's own vowels first (כֵּיוָן over כִּיּוּן; marks normalised); with the window open, a right-click or long press on the dimmed page closes it and looks up the word underneath, then the longest form (≥5 letters) the entry quotes; a causative verb of a hollow or doubled root (להעיז, הֵעִיז, מֵעִיז) tries its roots first (עוז, עזז: `hifRoots`), so it isn't read as the look-alike noun (עיז, a goat); a lookup's answer is shown only while its word is still in the open window (`sp.isConnected`), so a slow live lookup can't overwrite the next one;
hitpael/itpe'el of sibilant roots handled (מִשְׁתְּבַע → שבע, `META`); a Jastrow entry that says "as preced." / "v. next w." shows that neighbouring entry
(`prev_hw`/`next_hw`) at its top, and a bare "(preced.)" gets a button to it; `wordForms` tries the word, then prefixes, suffixes and verb prefixes off, a final ה/א
restored, matres dropped; up to 3 forms with entries, the rest offered as "Other possible forms"; a Jastrow entry that
is only "v. X" is replaced by X's entry). Tested on 20 words from BM 11a: the right root first or among the others for
about 17 and each line's block starts level with the line, or just below
the block above when that runs long. Each line with sources has a stack of dots in the gutter between the Gemara and the
Rashi/Tosafot on its right, at its first printed row (`#pageDots`); pointing at a block lights its dot, a dot opens the
panel and lights its block. The arrow (›, sticky at the top of the view) folds the panel; the strip's ‹ (`#pageXr`)
or a dot reopens it. Open or shut is
remembered apart from the text's (`prefs.pgShut`); hidden with Settings "Off". The panel and arrows don't start a
pan, so their clicks work. The overlay and `hitAt` measure the scan (`#pageEl`), not the wrap, which is wider by the
strip (`--xrw`). Not yet (TODO.md): links to the whole amud (line 0), the letter marks on the Gemara's words, Hebrew book
names in the Hebrew interface.
Errors found in Sefaria's
data, for reporting to Sefaria, are collected in `daf-processor/outline/sefaria_corrections.md`.

#### Global glossary — see `AnyDafWeb/GLOSSARY.md` (plan, 2026-10-18; author wants one glossary for Shas)

#### Shas-wide Sages chart + relationship graph — see `AnyDafWeb/SAGES.md` (draft plan, 2026-10-29)
Data so far (no API): `build_sages.py census` / `census-mishnah` count the lines (Bavli) and
mishnayot naming each sage -> `outline/sages/census_{bavli,mishnah}.json` (the Mishnah text is
fetched once into `cache/mishnah/`; amora picks are dropped there). The matcher now counts bare
"רבי" before a verb as Rebbi, and gives bare "רבי יצחק" the amora Nappacha as a candidate.
`sages_wiki.py fetch|build` reads Hebrew Wikipedia's אישיות רבנית infobox (teachers, students,
colleagues, family, dates) -> `outline/sages/wiki_facts.json`; facts only, no wording (CC BY-SA).
Sefaria's heWikiLink swaps Rabban Gamliel of Yavneh and Gamliel III (`WIKI_TITLES` fixes it).
Tier list for the author: `outline/sages/tiers_review.md`.
`sages_kit.py` writes the shared kit's `sages.json` + `quoted.json` into
`AnyMishnahWeb/reference-kit/sages/` (from the files above plus `kit_overrides.json` and
`stories.json`); `sages.js`/`sages.css` there are the relationship box. iTalmud's build inlines
them (`SAGES_KIT`) and copies the data to `sages/`; a "Relationships" button on each Sages card
calls `AnySages.open(slug)`; "All sages" in the Sages window and the page `sages.html`
(`sages_page()`) show the Shas-wide chart (`AnySages.openChart()` / `chart(el)`), also opened by the bearded-face button beside the ruler; Settings "Sages chart: show every sage" (`prefs.sagesAll`, kit option `chartAllOpen`). Settings "Illustrated sages" (`prefs.sagesClay`, kit option `clay`, `AnySages.setClay`) gives the relationship box Illustrated Mishna's look: clay figures and Pirkei Avot sayings; the build copies the kit's `fig/`. The kit's Mishna-only chart filtering now needs `clay` *and* `corpus: 'mishnah'`, so iTalmud keeps the full Shas chart. Tier 1 = the
250 most quoted (author). Never edit the kit's JSON by hand.
Wikipedia's family fields are read line by line (`family_entries` in `sages_wiki.py`): several
names in a one-person field are alternatives for one person, "his daughter, wife of X" is an
unnamed daughter, footnotes are matched by braces and kept as notes (shown behind an ⓘ marker),
and folk traditions are dropped (author, 2026-10-29). A page is refused when its generation is two
or more from the sage's, or when two sages were given it and it fits neither better (namesakes).
`sages_kit.py` drops links impossible by generation (`auto_dropped_links.json`); `sages_audit.py`
writes `outline/sages/audit.md`, the flags left for the author.
Pages found by hand go in `WIKI_TITLES` (sages_wiki.py); after changing one, delete that slug's file in
`outline/sages/cache/hewiki_pages/` or `fetch` keeps the old page. 2026-10-29: 27 amoraim added there
(names that are ambiguous or shared). In the box, teachers / students / colleagues are tinted purple /
green / blue (border = era); the chart scrolls by mouse drag and the arrow keys.

#### Study games — see `AnyDafWeb/GAMES.md` (the design brief; read it first)

#### Outline preview site + reader feedback (2026-09-25) — https://anydaf-outlines.vercel.app

**Committing, pushing and deploying (author's standing instruction, 2026-12-02): once a change is done and tested, commit it, push the branch to GitHub, and deploy the site to production (`vercel deploy --prod` from AnyDafWeb/site), all without asking.** Prune the oldest deployment by its explicit URL afterwards, and check the site loads.

For readers outside YCT (the claude.ai prototype can't take their notes: a page's own store is
org-only, and pages can't call Supabase). `build_prototype.py` takes `key@tag=MARK` entries
(`kiddushin_3@opus55_medium=M` -> menu "Kiddushin 3 (M)", data file `kiddushin_3_M`; M and H
share one set of page images) and `--feedback`, which writes the public anon key (read from the
gitignored `AnyDaf/Secrets.swift`; the build checks it is the anon role, never the service key)
and the Supabase URL into the page, adds noindex, and writes `vercel.json`. The page puts a Flag
button on every section heading (plus "Note on the whole daf") and POSTs to `outline_feedback`
(`outline-feedback-migration.sql`: RLS insert-only for anon, status forced to 'open', size
limits). Without `--feedback` the same page keeps notes in the browser with "Copy my notes".
`daf-processor/fetch_feedback.py` reads the notes with the service key and, with `--write`, turns
them into files for `fixup_pass.py --from-flags` (M/H -> `opus55_medium`/`opus55_high`). Output
`AnyDafWeb/site/` and `outline/feedback/` are gitignored (the latter holds reader names).
Pages written for claude.ai lean on the base rules its page wrapper adds (`[hidden]{display:none!important}`, `body{margin:0}`, `img{max-width:100%}`); `app.html` now states them itself, since on Vercel the Glossary and Sages windows wouldn't close without them (their `display:flex` beat the `hidden` attribute). Found while building it: `_drop_extra_closers` also has to add closers (Bekhorot 10 and
Kiddushin 8 Medium had one too few, which hid their key terms inside the last section) and allow
whitespace before `"key_terms"`.

- **Pronunciation and clarity (2026-12-08):** `say_audio.py` `RESPELL` lists words the voice misreads, sent to it respelled ("modeh" -> "moh-deh"; the voice read it "modech"). No general rule (*Mishnah*, *halakhah* read fine): add a word when heard wrong; the hash stays that of the displayed string. Pointed Hebrew was tried and dropped: it switches the voice to an Israeli accent and reads a leading "1." as *Rishon*; transliteration reads well. Audio already made is not re-voiced while we are testing (Eve's 39 strings with the nine former Hebrew terms still carry the Hebrew versions until re-made). Chart prompt rule: cells terse but never telegraphic (no semicolon chains) and name the noun wherever a pronoun could point to two things ("can impose a *kenas*", not "can impose one"). Applied to all BM 2-11 charts (M outlines, BM 3 Example) on 2026-12-08: 34 Sonnet calls (~$0.76) changed 209 cells (backups `outline/bailee_backup/*.before_chartwords.json`), 18,532 credits to voice both voices (+1,338 for BM 3 chart 2). Audio moved to R2 `italmud-say/v3/` (v2 was incomplete: a version bump must upload every local mp3, which `say_audio.py` now does; before, strings with a local file were skipped) (`V` in say_audio.py and SAY_BASE in app.html) because v1 clips are cached a year; old v1 stays orphaned. Eve's 29 strings with Hebrew-mapped terms were re-made; Adam's keep transliteration.

