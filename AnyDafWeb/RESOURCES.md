# Daf resources: future enhancements (author's list, 2026-12-07)

Resources *for the daf itself*: material that explains the Gemara's world, not the YCT Torah Library's
posts (those are the Resources window, already built). Nothing here is built yet; this is the wish list with a
first estimate of effort and sources. "Draftable" means Claude can produce a first draft from public sources
for the author to review. "From scratch" means the author or a specialist has to supply the substance.

## The list

1. **Overview charts for a masechet or perek.** Topics that run across many dafim:
   - the 4 shomrim;
   - the 4 avot nezikin (defining traits, level of shemirah, level of liability);
   - the korbanot (when each is brought, from which animals);
   - levels of tumah (av, toladah: what is in each category, how it passes on);
   - the 39 melakhot (definition of an av, its toladot, practical applications);
   - and so on.
2. **Realia of the Talmud's time:**
   - pottery vessels, as in Brand's *כלי החרס בספרות התלמוד*;
   - furniture, tools, clothing, buildings.
3. **Flora and fauna**, as in Felix's work on the plants and animals of the Mishnah and Talmud.
4. **Economic and social realities**: trades, markets, prices, agriculture, family, slavery, courts.
5. **Historical context**: Roman Eretz Yisrael and Sasanian Bavel, events behind a sugya.
6. **Summaries of scholarly articles on a sugya.**
7. **Halakha le'ma'aseh** where relevant.

## Effort and sources, item by item

| # | Raw material on the web | Copyright | Effort | Mostly |
|---|---|---|---|---|
| 1 Overview charts | Mishnah, Rambam, Tosefta on Sefaria; Hebrew Wikipedia lists (39 melakhot, avot nezikin, avot ha'tumah); our own outlines' charts | Primary texts free; commercial chart sets (Kollel Iyun Hadaf, etc.) are copyrighted and can't be copied | Medium. About 50–100 charts cover most of Shas; each one is a day's careful review, not a day's writing | Draftable |
| 2 Realia | Krauss, *Talmudische Archäologie* (1910–12, public domain, archive.org); Wikimedia Commons photos of finds (many CC); museum catalogs (look, don't copy) | Brand and modern archaeology are copyrighted; photos vary by license | High. Matching Talmudic terms to objects is scholarship, and pictures need drawing or licensing | Draftable text; pictures need work |
| 3 Flora and fauna | Löw, *Die Flora der Juden* (public domain); Lewysohn, *Zoologie des Talmuds* (1858, public domain); Hebrew Wikipedia's plant/animal entries (often citing Felix/Amar); Wikimedia species photos | Felix and Amar copyrighted (cite, don't copy) | Medium. A few hundred entries; uncertain identifications must say so | Draftable |
| 4 Economic and social | Krauss; Jewish Encyclopedia 1906 (public domain, dated); our measures-and-money reference | Sperber, Hezser, Safrai copyrighted | High per topic, but each essay serves many dafim | Draftable, needs expert review |
| 5 Historical context | Wikipedia; Jewish Encyclopedia; our Sages chart (generations, places) | Gafni, Herman, etc. copyrighted | Medium | Draftable, needs citations checked |
| 6 Scholarship summaries | RAMBI (the National Library's free index of Jewish studies articles) can list articles by tractate and daf; open-access journals; JSTOR (paywalled) | Articles copyrighted; short original summaries are fine | Highest. Finding articles is automatable; reading them needs the PDFs, which the author would supply | Bibliography automatable; summaries need the articles |
| 7 Halakha le'ma'aseh | Our Ein Mishpat links (Rambam, Shulchan Arukh per line); Mishnah Berurah, Arukh HaShulchan on Sefaria; psak.yctorah.org | Classic codes free; modern poskim copyrighted | Medium to draft, but every line is psak | Draftable; author must approve each one |

## Notes

- **Item 7 is psak, so it follows the AskYCTorah rule.** Show where the halakha is codified and what the codes
  say. A practical bottom line appears only when the author has written or approved it, word for word.
- **Items 1, 3 and 4 fit structures we already have.** Overview charts can use the outline's chart format
  (tags, icons). Flora, fauna and realia are already a group ("realia") in the "all terms" pass
  (`more_terms_pass.py`), so they can become glossary entries with a picture. The Shas-wide reference box
  (measures) is the model for a per-masechet reference.
- **Order, by value against effort:** 1, then 7 (links already exist), then 3, then 5, then 2 and 4, then 6.

## Overview charts: pilot (2026-12-07)

Five drafts, written by hand from the Mishnah, Gemara and Rambam (no API): the four *shomrim*, the *avot nezikin*,
the animal *korbanot*, levels of *tumah*, the 39 *melakhot*. Data in `daf-processor/outline/overview_charts/<id>.json`:
`title`, `intro`, `scope` (tractates and perakim it serves), `chart` (the outlines' own chart format, so the shared
renderer draws it, tags included), `sources`, `review` (questions for the author), `status`. Review page:
`build_overview_review.py` -> `review.html`, https://claude.ai/artifact/45X7SyDrfTDFkgyguk9wa2. Not on the site yet;
the plan is to show a masechet's charts from the reference (book) menu when reading that masechet, once approved.
Tags only where a cell states one outcome (a cell covering a *tam* and a *mu'ad* gets none).

**Pictures and colored groups (2026-12-07, author: accessibility and differentiated learning).** Charts may carry
`pics` (the rows' shape; sprite ids per cell, the row label included; "a+b" draws two as one) and `groups`
([{label, color, from, to}], rows from 0: a colored band names each group above its first row, its rows keep the
color at the edge). Colors distinguish kinds (ox vs. no life of its own; kodshei kodashim vs. kodashim kalim; the
melakhot's processes), not right and wrong. The renderer draws them for any chart (`picsHTML` in
outline-renderer.js); class `ado-nopics` on the outline hides the pictures, for a Settings switch when the charts
reach the site. 37 new drawings were added to `outline/sprite.svg` (bull-gore, flame, pit, corpse, metzora,
sheretz, dove, altar, bread, jug, tools for the melakhot...). Male and female symbols (`sex-m`, `sex-f`) attach to a figure with "+" ("goat+sex-f", "lamb+sex-m+sex-f" for male or female) and sit small beside it, two stacked; used in the korbanot chart for the animals and the male kohanim. Charts without `tags` carry empty `tones`, so the
renderer doesn't color cells by reading their words.

**Sub-rows (2026-12-07, author).** A cell given as `null` in `rows` continues the cell above it (rowspan), so one
category can head two sub-rows that start in a later column: avot nezikin's *keren* is one row label and description
over a *tam* row and a *mu'ad* row. `tags` and `pics` keep the rows' shape (null there for the merged cells);
`groups` count the sub-rows as rows. In the korbanot chart, *olah*, *chatat* and *shelamim* split this way: the upper
line individual, the lower communal (author). Overview charts set `"plain": true`: no word in a cell is colored by
reading it (the outlines' `rulings` turned "betrothed" green in the *asham* row); only the chart's own tags color.

**Chart names (author, 2026-12-07).** Short, in title case, no "The", no parentheses: "39 Melakhot", "Ladder of
Tumah", "4 Avot Nezikin", "4 Shomrim", "Types of Korbanot". A number is a numeral. `title` and `chart.title` carry the
same name; the overview views (window, /charts, print, review page) hide the chart's caption so it shows once. Still
open (author): a consistent rule for when to translate a term and which of the two comes first.

**Wording in the cells (author, 2026-12-07).** The marked words (`**…**`) are the halakhic category itself, enough to
stand without context: "**Exempt for people** (killed) **and vessels** (damaged)", "**exempt for *tamun*** (things
hidden in the stack)", never a bare "**Exempt**"; glosses in parentheses stay unmarked. Technical terms come first,
italic, with the translation in parentheses (*tamun* (things hidden in the stack), *tzerorot* (pebbles kicked up));
words that are clear and short in English (public domain, people, vessels) stay English. Column headers are the
exception: English first, the term in parentheses ("Negligence (*peshi'ah*)", "Guarding (*shemirah*)"), so a header
row of Hebrew terms doesn't put readers off. Every term in a cell gets its translation, not only some. A cell
whose lines all start "- " draws as a bulleted list (`ul.ado-cl`): use it for a long list of unlike items, such as
the *avot ha'tumah*. A tagged cell with no marked
words takes its outcome's color whole, so every tagged cell marks its ruling words.

**Badges from iMishna (2026-12-07).** Several shares ("divides:1/2,1/2") are drawn as iMishna's pill: the icon and the
fractions stacked side by side (`sharesHTML` in outline-renderer.js). One share ("pays:1/2") sits as a small tag on the
icon's upper corner and the icon keeps its usual size (`.ado-sh1`): the author found the wider pill made a half look
more than a whole. A cell with the half pays icon doesn't also carry the full one (the cell's text gives the rest).
Exempt is the pays scale faded and crossed out with a red X (the empty scale was too close to pays).
iMishna's other badges (keeps, no claim, returns, holds, follows, pays what it benefited) already have flat equivalents
in our sprite, in the same frame. Not used here: iMishna's clay badges and clay scenes (the avot nezikin scenes bk1-1a..d,
the melakhot pictures): they are photographic in style and would clash with the flat sprite drawings. The author
chose to keep the charts flat (2026-12-07), and approved the one-share tag and the crossed-out exempt icon.

The list of charts for all of Shas (82, in two tiers): `OVERVIEW_CHARTS.md`.

## Overview charts on the site (built 2026-12-07, author's plan)

All five pilot charts are reviewed and approved (author, 2026-12-07). As built:

1. **Data.** A chart ships only once its JSON says `"status": "approved"`. A full build writes them to
   `site/data/overview_charts.json` (every build, page-only too: `write_overview_charts` in build_prototype.py),
   each scope with its perakim's daf ranges from `outline/overview_charts/perakim.json` (made from Sefaria's index
   by `daf-processor/overview_perakim.py`; rerun when a chart names a new masechet). Sefaria's "Eruvin" is mapped
   to the site's "Eiruvin" (`OV_NAMES`).
2. **Where a reader finds them.** The book menu (`#refMenu`) gets "Overview charts" when the masechet being read has
   any, matched by `scope.tractate`. It lists that masechet's charts, with the ones for the current perek first and
   marked "this perek" (`chartsHere`, `openCharts`, window `#cwin` in app.html). A chart opens in a window like Sages or Measures (movable, resizable, closes on Esc), drawn
   by the shared renderer: title, intro, chart, key, and the sources folded.
3. **A page of its own.** `/charts` (`charts_page`), like `/reference`: every approved chart, grouped by masechet, linkable
   (`/charts#avot-nezikin`) and printable. It also covers masechtot the site doesn't carry yet (Bava Kamma's avot
   nezikin).
4. **Settings → Study tools: "Pictures in charts"** (`prefs.chartPics`, `#chartPicsTog`, on by default; /charts has
   its own switch on the same pref). Off adds `ado-nopics`, which
   hides the drawings in the overview charts and in the outlines' charts. The colored groups stay.
4b. **The chart window (author, 2026-12-07).** Above a chart: a button for each of the masechet's charts, "All
   charts" (the list for all of Shas, by seder and masechet, each with a box to tick), Print (a PDF laid out for paper,
   opened in a new tab) and Download (PDF, Word with real tables a teacher can edit, PowerPoint, or one chart as an
   image). Files come from `api/pdf.js` with `ov=id,id` (print.html's overview mode: each chart on its own page with
   its intro and sources). In Word, a merged cell leaves an empty cell below it and a group band spans the table.
   The author expects to want our own PDF layout for charts later.
5. **Not in the first step:** read aloud for the charts (the chart window is left out of read aloud's buttons,
   `.adg,#pwin,#cwin`) (ElevenLabs; character count first), Hebrew (English only,
   hidden in the Hebrew interface, as with Measures), the phone apps, and a line in the help and tour.

On today's site this shows the shomrim in Bava Metzia, korbanot and tumah in Bekhorot, the melakhot in Shabbat, and
tumah in Chagigah, Niddah and Hullin. None of the site's dafim are in the charts' own perakim yet, so all show under
the masechet.
