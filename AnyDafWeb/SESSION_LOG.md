# iTalmud build session, Sept 23 – Dec 1, 2026: an index

One long Claude Code session built the study outlines and the Illustrated Talmud website. This is a map of what
was discussed when, what was decided, and where each decision is written down, so it can be found without the
transcript. "CLAUDE.md" means the project's CLAUDE.md (root of the AnyDaf repo); its section names are given.

Going forward: one session per feature or topic, named for it.

## Sept 23–24: study outlines are born
- **Idea:** nested study outlines per daf, made in advance by the API (not on the fly), from the Gemara and the
  written shiur. First example by hand: Chagigah 6 (from the last line of 5b). Extended sugya test: Shabbat 36b.
- **Rules set:** the Gemara text wins over the shiur when they conflict, and the outline never says so; charts:
  rows are parties, columns are cases; illustrations for visual learners (plain, sages drawn simply, no tallit).
- **Model choice:** Opus 5 vs Opus 5.5 vs Sonnet 5 on 12 test dafim; Opus 5.5 wins on nesting and logic. Author's
  detailed findings (headings as small summaries, conceptual charts, pictures for complex Mishnayot, left-to-right
  order) became prompt rules.
- **Key terms (glossary)** pilot; **transliteration standard** (kh for kaf, ch for chet, final -ah, apostrophe not dash,
  exceptions list).
- **Effort test:** Medium as good as High, sometimes better; Low too thin.
- Where: CLAUDE.md "Study outline pass (`outline_pass.py`)", "Transliteration standard", "Key conceptual terms";
  `daf-processor/TODO.md`.

## Sept 24–25: the web app begins
- **Decision:** AnyDafWeb lives with AnyDaf (not AskAnyDaf); one shared outline renderer for web and apps.
- Text beside the outline (Gemara / shiur / daf page) scrolling in step; "At a glance" contents; size sliders;
  draggable panes; sages panel with timeline; glossary order (as they appear / A–Z).
- **Live-text daf image** (word boxes on the Vilna scans) begun from the author's proof of concept.
- 30-daf batch (Bekhorot 10–19, BM 2–11, Kiddushin 3–12) at Medium and High; blind A/B site for testers.
- Vercel preview site with reader feedback (Flag buttons -> Supabase).
- Where: CLAUDE.md "AnyDafWeb — design + prototype", "Outline preview site + reader feedback", "Blind A/B test",
  "Live-text daf image"; `AnyDafWeb/DESIGN.md`.

## Sept 28–29: navigation, audio, resources
- Whole-Shas navigation (any daf, not only outlined ones), phone layout, Resources from the YCT library, the shiur
  audio player with the text following it, section pills.
- Where: CLAUDE.md "AnyDafWeb" bullets (Navigation over all of Shas, Resources, Audio, Audio panel and section pills).

## Oct 5–9: simpler screen, Hebrew, the daf image live
- Site too overwhelming: Show switch (Outline / Both / Text), Options folded away, Resources on the main bar.
- **Hebrew version** for Israeli mamlachti-dati high schools: Hebrew outlines (adapted from Medium), Steinsaltz Hebrew
  in place of the English, full Hebrew interface; shiur insights kept in outlines.
- italmud.com set up. Click on a line jumps the outline and audio; scrolling doesn't.
- Daf page word boxes for all of Shas (R2 storage); two text panes.
- Where: CLAUDE.md "Hebrew outlines", "Daf to daf", "Two text panes", "All of Shas (2026-10-09)".

## Oct 15–20: calmer design, outline prompt v2, charts' icons
- YCT logo and "Illustrated Talmud" title; dedications for the site; calmer bar; collapsible outline (default folded);
  daf summary; quizzes (hand-written demo); Resources images.
- **Prompt revision v2** (author's write-up): voice, headings as one statement, summary lines, give the reason,
  illustration rules (speech bubbles, outcomes), chart outcome tags with icons and a key, quizzes. Author's detailed
  review of the Chagigah 6 rewrite and BM 2–5 + Bekhorot 13 V2 run.
- Vercel storage limit: keep only the latest two deployments.
- Where: CLAUDE.md "Prompt revision v2", "Header and dedication", "Calmer screen"; memory note on pruning Vercel.

## Oct 26–30: shoteh, measures, sages chart
- שוטה rendered "a person with psychosis" everywhere (site, apps, Supabase).
- Measures reference (shared kit with Illustrated Mishna); coin labels.
- Sages chart for all of Shas and the relationship/family graph (Wikipedia facts, no folk traditions, top 6 per box).
- Where: CLAUDE.md "שוטה", "Reference: weights, measures, money", "Shas-wide Sages chart"; `AnyDafWeb/SAGES.md`.

## Nov 1–9: margin sources (Ein Mishpat, Mesoret HaShas, verses)
- Cross-references per line; Sefaria's misread numbers found (BM 2a:2); checked against the cited sources and
  Wikisource's Ein Mishpat notes; model judge; author's review; corrections applied. Semag and Tur left out.
- Display: pills, margin column, sources on the daf page, every source opening in a window.
- Where: CLAUDE.md "Vilna cross-references"; `daf-processor/outline/sefaria_corrections.md`.

## Nov 9–12: word lookup
- Right-click a word (daf, Gemara, shiur): Steinsaltz's gloss, Jastrow / Klein / BDB entries; saved word glossary
  (Sonnet over Haiku after the author's accuracy review); Hebrew words to Klein; verses to BDB with the pshat sense.
- Whole-Shas daf/amud pickers in the text pane.
- Where: CLAUDE.md (word glossary and BDB notes in the AnyDafWeb navigation bullet), `daf-processor/word_gloss_*.py`.

## Nov 25–27: demo videos
- 45 s, 90 s, calm cuts (2 min with chapters, 1 min, three 30 s), narrated by the author.
- Where: CLAUDE.md "Demo video"; `AnyDafWeb/demo-video/README.md`.

## Nov 29–30: user's guide and help
- Guide drafted (Claude Doc), help panel with "Show me" buttons, live for everyone.
- Right-click on a word opens the dictionary first, the passage folded under it.
- Where: CLAUDE.md "Help panel / user's guide"; `AnyDafWeb/guide/guide.md`.

## Nov 30 – Dec 1: ideas from talmud.dev, and new features
- talmud.dev reviewed: worth taking speaker colors, a visual for the argument, background terms, place maps,
  practical halakha notes; skip its expanded argument graph.
- **Speaker colors:** rules first, then a model pass reading Davidson's narrator phrases (author: rules can't reach
  95%); logical color families (Mishnah purples, challenge/question reds, answer greens, verse blue, amora amber);
  on the printed daf too. 8 test amudim so far.
- **Margin sources as dots** beside the line (default), opening a small box.
- **All terms on the daf** setting (pilot BM 2–5, Bekhorot 13).
- **Guided tour** (21 steps, opens the boxes it describes).
- **Daf at center** trial layout (tool strip, dockable windows).
- **Settings in tabs.**
- **Argument map:** box map tried through several rounds (fewer arrows, answers as boxes, steps, sugya headings);
  still overwhelming. **Decision:** move to argument *pictures*, one per sugya, from a fixed set of shapes, drawn by
  the site. Mockups: https://claude.ai/artifact/5xDxDhsRKeFykTmAy8DMM8 (BM 3a, Hullin 88a, BK 10b, BK 27b).
- Next: author's answers to the mockup questions, then shape formats, renderer, prompt, pilot.
- Funder case document: to be done in a new session.
- Where: CLAUDE.md "Speaker colors, argument map, all terms (2026-11-30, ideas from talmud.dev)".
