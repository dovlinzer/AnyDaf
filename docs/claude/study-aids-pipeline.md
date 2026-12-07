<!-- Moved out of CLAUDE.md on 2026-12-07, unchanged. Study outline pass and its data: outlines, transliteration, key terms, saved Bavli text, page layout, Hebrew outlines, A/B test, sages pilot, delivery plan. -->

### Study outline pass (`outline_pass.py`) — prototype, 2026-09-23/24

**Running checklist: `TODO.md` (repo root).** Keep it current: tick items off and add new ones
as this work moves, in the same session.

**Status (2026-09-27): prompt essentially final, model chosen (Opus 5.5), effort level awaiting the
testers' blind A/B votes; 71 outlines exist (12 test dafim + a continuous 30-daf batch at Medium and
High); nothing in the apps yet. The plan to the full run, and every open decision, is at the top of
`TODO.md` ("Where we are, and the plan to the full run") — read that first.** Decided 2026-09-27:
the outline pass names its sages (done, see "Sages panel pilot") and will also generate the section
summaries and quizzes the app now makes on demand (not built; design questions in TODO.md).
A nested per-daf study outline (sections → subsections → sub-subsections, bullets at two detail
levels, optional charts, 4–5 SVG illustrations, `returns_to` links when the Gemara circles back).

| File | Role |
|---|---|
| `outline_pass.py` | Batch API pass (one batch per model). `--dafim x y:textonly`; `--dry-run`. Writes `outline/results/<key>/04_outline_<model>.json` |
| `outline/example_bekhorot_13.json`, `outline/example_bava_metzia_3.json` | The worked examples in the prompt since 2026-10-19 (V2 outlines finished by hand, with daf summaries; on the site as "(Example)"). **Never include Bekhorot 13 or BM 3 in a test set** |
| `outline/example_chagigah_6.json` | The earlier example (2026-09-23); now only `hebrew_pass.py`'s English/Hebrew model pair |
| `outline/sprite.svg` | Shared SVG symbols (sage, man, woman, child, lamb, ram, goat, bull, gradients) the illustrations reference by id |
| `outline/textonly/<daf>/` | Hand-assembled `sefaria*.md` for dafim with no output dir (e.g. `shabbat_38`) |
| `build_outline_review.py` | Bundles results into one side-by-side review page; sanitizes model-written SVG |

Author's rules baked into the prompt (don't loosen without asking): hierarchy from the sugya's
logic, not the segmentation; Gemara order, never reorder; text beats essay on facts, and the
discrepancy log (`coverage_notes`) is editorial only, never shown to learners; chart rows =
parties/positions, columns = cases; sages drawn plainly (no waving, no tallit/tzitzit).

**Cost, measured (batch pricing, with illustrations, effort `high`):** Sonnet 5 $0.28/daf,
Opus 5 $0.59, Opus 5.5 $0.59 — about double the pre-run estimate, because adaptive thinking was
65–78% of billed output tokens. One Sonnet 5 request (bava_metzia_11) hit `max_tokens=64000`
and truncated. Try lower effort before any corpus run. *(Superseded by the revised prompt's
effort test below: Medium $0.64–0.72/daf, High $0.75–0.97/daf; in the 30-daf batch a Medium daf
used a median 44.5K output tokens, ~17K of them the outline itself, and the ~34K-token system
prompt was cache-read on only 13 of 60 requests — see TODO.md on a 1-hour cache.)*

**Test-run verdict (author, 2026-09-24, preliminary):** Opus 5.5 is the clear winner on nesting,
logical organization, detail and illustrations; Opus 5 is close on illustrations. Full review
report pending. Review page: https://claude.ai/artifact/Er6eCeed7H8dEUTef61RPH

**Author's review findings, in progress (2026-09-24) — apply to the prompt together when the review ends:**
- *Bava Batra 84:* Opus 5 distilled the 83b Mishnah (four scenarios) and the 84b Mishnah into
  one picture each; Opus 5.5 has nothing comparable.
- *Bava Metzia 11:* Opus 5.5 wins with Shmuel's condition / the unsecured courtyard (one of the
  sugya's central distinctions; missing in Opus 5) and, subtly, field vs. town. Opus 5 wins with
  Rav Pappa's distinction (absent in 5.5 — likely because 5.5 made it a subsection, 5.0 a
  top-level section).
- *Charts, Bava Metzia 11:* Opus 5 **broke the row/column rule** in its first chart ("chatzer as
  hand") even though the rule was in the prompt for this run. Author prefers Opus 5's R. Abba
  chart: more conceptual, less a replay of the Gemara's back-and-forth (Opus 5.5's). On R.
  Yaakov's contrary report both distill the back-and-forth, but 5.5 picks the better information.
  Opus 5.5 has an important Abaye/Rava chart at the end, missing in 5.0, even though it sits
  three levels deep: 5.5 recognized chart-worthy material regardless of nesting.
- *Charts, Bava Batra 84:* Opus 5 again wins by charting the Mishnah.
- *More cases where Opus 5 chose better (author, 2026-09-24), all already covered by the
  revised rules below:* Niddah 60, Opus 5's last chart on Bar Padda's time periods (an important
  debate with several scenarios; missing in 5.5); Shabbat 38, Opus 5's last chart "Ketzad Tolot"
  (missing in 5.5); Shabbat 38, Opus 5's first chart "Two Readings of Ve-lo Shanah" is conceptual,
  where 5.5's "Reconciling R. Meir" replays the back-and-forth.
- *Niddah 60, nesting depth (author, open question):* Opus 5 makes "Unequal Loss", "Two Paths" and
  "Attributing a Stain to a Woman Who Has a Stain" top-level sections; Opus 5.5 nests them under
  "To Whom May She Attribute the Stain?" — logically right, but major Gemara discussions then read
  as sub-discussions, and that one section holds about half the daf. Measured across the 12 dafim
  (share of all bullets in the largest top-level section): Opus 5.5 has fewer top-level sections
  on 8 of 12 dafim, and its largest section passes half the daf on 5 (BM 11 75%, Yevamot 33 59%,
  Sanhedrin 6b 59%, Hullin 88 51%, Niddah 60 49%) against 2 for Opus 5. So it is a consistent
  5.5 tendency, not a one-off. **Decided (author):** keep the logic-first rule and fix visibility:
  (1) a two-level "at a glance" contents list at the top of the outline (in the shared renderer),
  and (2) prompt rule: a large parent's gist names its main sub-discussions. Revisit a structural
  rule only if the 50-daf run shows one section swallowing most of the daf often.
- *Sanhedrin 6b, headings (author: "quite important"):* Opus 5's headings are better: concrete,
  laying out the items or issues, and using the key terms ("Bitzua: Sin, Mitzva, or a Window That
  Closes"; "'Lo Taguru': Fear, Recusal and Speech in Court") where 5.5 has "Compromise in Court:
  The Tosefta's Four Positions" and "No Fear and Full Accountability in Court". The author wants
  headings that are small summaries in themselves and carry key terms. Measured over the top two
  levels of all 12 dafim: Opus 5 median 8 words, 40% name the options/issues, 25% contain a key
  term; Opus 5.5: 7 words, 36%, 23%. So a small model gap, and both well short of the goal.
  **Proposed heading rule:** a heading names the options, positions or issues its section lays
  out, not only its topic; uses the section's key term when it turns on one; up to ~12 words, at
  most three or four items ("Term: A, B or C", or a question the section answers). **Also
  proposed: revise the Chagigah 6 example's topic-only headings** (the model imitates the example
  more than the rules) — **applied 2026-09-24 with the
  author's edits** (and s5 split into s5 + s5a); record in `outline/example_heading_proposals.md`.
- *Count check (2026-09-24):* both models drew **exactly 5 pictures on every one of the 12
  dafim**, and made about as many charts (Opus 5: 32, Opus 5.5: 30). So the gap is in *which*
  material gets the slots, not how many: the "4–5" target is acting as a hard ceiling. The
  priority order and the scaled 4–7 range below address both; check after the rerun that the
  number now varies with the daf.
- *Chart count (author, end of review 2026-09-24):* sometimes Opus 5 has a helpful chart 5.5
  lacks, and sometimes the reverse — a judgment call, no rule. The prompt says "Most dafim have
  zero to two charts", yet both models averaged ~2.5 (distribution 1–4 per daf), so the stated
  norm acts as a brake on exactly the borderline charts. **Proposed:** "Most dafim have two to four
  charts; fewer is right when the daf has little grid-shaped material", keeping "Never force one"
  and the 2×2 real-content minimum as noise guards; plus chart runners-up (considered, not drawn,
  one-line reason) in the editorial notes, to calibrate after the rerun.
- **Revised chart rules to add:** (a) when a chart could go either way, lean conceptual (the
  principles and distinctions at stake) over replaying the Gemara's back-and-forth, without
  becoming abstract; (b) a Mishnah with some complexity gets a chart or an illustration, but not a
  simple one; this is a judgment, not an iron rule; (c) the row/column rule needs more weight
  (say it again at the output step), and a cheap local check could flag charts whose column
  headers look like rabbis' names.
- *Shabbat 38:* Opus 5 drew the Mishnah's oven, kupach and stove left to right in the Mishnah's
  order; Opus 5.5 drew them reversed. Opus 5 also had a very helpful chart under "Unresolved
  Cases: Stick, Bed…" summarizing all four scenarios, which 5.5 lacks. The author notes it matters
  partly because it is practical Shabbat halakha.
- **Left-to-right rule to add:** pictures read left to right (the page is in English): a sequence,
  list or set of compared items runs left to right in the order the text gives it. Exception: a
  picture of a real physical layout (the Temple, a courtyard with directions) follows the real
  arrangement and labels the directions. Hebrew labels still read right to left within themselves.
- *Berakhot 31b (Opus 5):* Hebrew labels ending in "?" showed it at the right end (כל סעודה…,
  שלש בדקי מיתה); Opus 5's Hullin 88 verse citations in parentheses had the same problem. Cause:
  SVG lays text out left to right unless told otherwise. **Fixed locally, 2026-09-24:**
  `fix_hebrew_direction()` in `build_outline_review.py`, called by `clean_svg()` (so the review
  page, `upload_study_aids.py` and the web prototype all get it), marks mostly-Hebrew `<text>`
  labels `direction="rtl"` and swaps `text-anchor` start/end so each label stays where it was
  drawn (verified visually; label positions unchanged). No prompt change needed, though the prompt
  may also ask for `direction="rtl"` on Hebrew labels.
- **Practical-halakha weighting — dropped (author, 2026-09-24):** not added to the prompt. The
  author expects the wider 4–7 picture range to make room for such cases on its own, and doesn't
  want a rule that could skew the distribution. The related outcome-chart rule (cases × ruling)
  is dropped too.
- **Revised illustration-selection rules to add** (currently the prompt leaves selection mostly to
  judgment): (1) a Mishnah with some complexity gets a picture distilling its cases (not a simple
  one: judgment, not an iron rule); (2) the pivotal
  distinctions/debates that become running themes get one wherever they sit — importance
  decides, not nesting depth; (3) then any main discussion still unillustrated, then the steps
  hardest to picture from the text; (4) revisiting a scene is good when it shows something new
  (another opinion's layout, a changed arrangement, a later case) — only a repeat that adds
  nothing is ruled out; (5) 4–7 per daf, scaled to the daf; list the runners-up (considered but
  not drawn, with a reason) in the editorial notes.

**שוטה = "a person with psychosis" (author's rule, 2026-10-28), everywhere we show English.** Davidson
says "imbecile" (~250 times), Kulp "an insane person" / "an idiot". `daf-processor/term_fixes.py`
(`fix_terms(en, he)`) and its twin `fixTerms` in `outline-renderer.js` (run by `md()`, so the site
fixes even text loaded from Supabase) do it: plural "people with psychosis", "developed psychosis",
an animal "a *shoteh* (disoriented)", the Gemara's insults "Fool"; Davidson's "insane" changes only
on lines whose Hebrew has שוטה (Sotah 27a's "insane person" is שעמום). Applied to daf_text, the
sefaria caches, essays and segmentations (`apply_term_fixes.py`); `sefaria.py` and
`build_daf_text.py` apply it on fetch; the outline prompt has the rule and `check_output()` flags
"imbecile"/"insane". The apps do the same for Sefaria's live HTML: `TermFixes` at the bottom of
`SefariaClient.swift` and `TermFixes.kt` (Android), run in `fetchText` and, with the Hebrew, at the
top of `parseSections`. Keep all four copies in step (Python, JS, Swift, Kotlin). Supabase
`daf_text` and the 90 affected `shiur_content` rows were re-uploaded 2026-10-28 (plus a PATCH to the
stale `Bekhorot 45.5` row, an orphan of the bekhorot_45b -> bekhorot_46 rename).

**"Dilemma" rule (author's pet peeve, 2026-09-24):** Sefaria's translation says "dilemma" loosely;
the prompt's Bullets section now asks for challenge/objection (*kushya*, *meitivei*) or question
(*ba'ya*), keeping "dilemma" for a real choice between two equal options, and `check_output()` flags
every "dilemma". The old outlines use it 5 times (Shabbat 38, Shabbat 21's "Abaye's Dilemma"), all
for a *ba'ya*.

**Prompt revised 2026-09-24 with all the review findings** (see TODO.md for the list; old version
`outline_pass.before_review.py`). New: `key_terms` and editorial `runners_up` in the output schema
(example merged at load time from `example_chagigah_6.json` + `key_terms_example_chagigah_6.json` +
`EXAMPLE_RUNNERS_UP`); `{EXCEPTIONS}` filled from `transliteration_exceptions.json`; the key-term
rules are spliced from `key_terms_pass.py` so the two never drift; `--efforts` runs tag results
`opus55_<effort>`; `check_output()` flags sages as chart column headers (verified: catches Opus 5's
transposed BM 11 chart; 2 flags across all 36 old outlines), picture count outside 4–7, key-term
problems, and exception-list spellings. `upload_study_aids.py` must also drop `runners_up`.
**Effort test, 2026-09-24** (revised prompt, Opus 5.5, batch; comparison page
https://claude.ai/artifact/1gpH815jJnVCTTFnDFQM6K): total $3.13.

| Effort | Cost, 2 dafim | Bava Metzia 11 | Shabbat 38 (no shiur) |
|---|---|---|---|
| high | $1.45 | **hit max_tokens 64,000** — cut off before key terms/notes | 24 sections, 56 bullets, 4 charts, 6 pictures |
| medium | $1.28 | 16 sections, 53 bullets, 3 charts, 5 pictures, 8 terms | 21 sections, 55 bullets, 4 charts, 6 pictures |
| low | $0.40 | 15 sections, 48 bullets, 2 charts, 3 pictures | 12 sections, 38 bullets, 4 charts, 3 pictures |

Medium costs nearly as much as high here (~$0.64/daf; both used ~56K output tokens), because the
revised prompt asks for more (4–7 pictures, key terms, runners-up). Low is a third of the cost but
under-delivers (3 pictures on both, Shabbat 38 half the sections). **Second round, 2026-09-24** (author: Medium as good as High, sometimes better, notably its
green/red use in pictures; prompt then gained the ruling colors, `#mark-ok`/`#mark-no` in the
sprite, "forbidden" not "prohibited", and the "dilemma" rule): Shabbat 21, Niddah 60, Bava Batra 84
at Medium and High, $4.71 in all. Medium $0.64–0.72/daf, High $0.75–0.97/daf; none hit the cap.
All six use the marks, none says "prohibited" or "dilemma". Niddah 60 Medium puts the whole daf
under 2 top-level sections (High: 4). Two Medium charts flagged for readings/rulings as columns. `max_tokens` raised to 128,000
(Opus 5.5's ceiling) after the truncation. Author's verdict pending.

**Round 3 rules (author, 2026-09-24; previous prompt kept as `outline_pass.before_round3.py`):**
(1) Hebrew/Aramaic only for terms of art; ordinary things in English ("one kind", not *min echad*;
"wax", not *sha'avah*), and never both for one thing in a heading. (2) A section opening a new
Mishnah has a heading starting "Mishnah:"; `check_output()` flags any Sefaria line starting
"MISHNA" whose opening section lacks it (catches BB 84 Medium). (3) No label may run over a
drawing or another label. (4) **Daf boundaries are computed, not left to the model:**
`daf_scope()` uses each shiur's verbatim Gemara quotes (03_final.md): a daf ends at its own last
quote or just before the next shiur's first quote, whichever is later, the next starts on the
following line, and a daf always keeps its own amud's opening lines (Chagigah 6's first quote is
6a.15). The prompt then says "Outline from [X] through [Y]" and `check_anchors()` checks the
outline starts and ends there. Consecutive test pairs meet with no gap or overlap; 100 of 2,363
dafim fall back to page boundaries (half are "Xb" half-daf folders or their pairs; several are
known wrong-audio dafim). (5) **Fix-ups:** the effort comparison page has a Flag button on every
section, chart and picture (kind + note, stored in the page's `flags` collection); save them with
ArtifactData (`list`, `out_dir`), `fixup_pass.py --from-flags DIR --tag T` writes
`outline/fixups/<daf>__<tag>.json`, and `fixup_pass.py --dafim ... --tag T` (Batch, Opus 5.5
medium, ~$0.10–0.15/daf) returns edit operations only (set / insert / move / delete), applied
locally with the original kept as `04_outline_<tag>.before_fixups.json` and every check re-run.
Mark applied flags `status: "applied"` in the page's store afterwards.

**Effort round 3: a continuous 30-daf batch (2026-09-24, Opus 5.5, batch, Medium + High = 60
requests, all succeeded; log `outline/effort_run3.log`).** Bekhorot 10–19, Bava Metzia 2–11,
Kiddushin 3–12, chosen by the author so daf yomi testers can read straight through and so gaps,
overlaps and running concepts across dafim show. Blind A/B page for the testers: `build_ab_review.py`
(https://claude.ai/artifact/PouYt4zKeJaESnUXUKrap2). A/B is shuffled per daf (seeded), editorial
fields are dropped, and the build asserts no tag name reaches the page; the key is only in
`outline/ab_key_round3.json`. Votes (overall / structure / charts / pictures + notes) stay in each
tester's browser, and "Copy my results" gives text to send back. The page declares no runtime
capabilities, so it can be shared with testers outside YCT (a `db` store would make it org-only). BM 11's first-round results are kept
as `04_outline_opus55_{medium,high}.round1.json`. Found and fixed while running it:
- **Dafim with no shiur** (Bekhorot 12 and 19) are text-only folders under `outline/textonly/`,
  assembled from the neighbours' cached `sefaria*.md`. `textonly_scope()` gives such a daf the gap
  between its neighbours' outlines (the line after the previous daf's end to the line before the
  next daf's start), instead of its own two amudim, which would overlap. `prev_dir`/`next_dir` now
  also look in `outline/textonly/`.
- **The prompt showed only 4 lines of the next daf, but a scope can end further in.** On BM 3
  (10 lines), Kiddushin 7 (5), Kiddushin 10 and Bekhorot 17 (1 each) the model was told to outline
  through lines it never saw. `edge_items()` now widens the next-daf lines to the scope end (plus
  two lines of context) for both the prompt and `label_pool()`; the neighbours' earlier lines were
  already widened. BM 3 and Kiddushin 7 are worth rerunning (4 requests, ~$3; not yet authorized).
- **An extra closing bracket** at the end of `sections` (BM 2 Medium) ended the JSON root before
  `key_terms`; `parse_outline()` now drops the fewest closers that make it one object
  (`_drop_extra_closers`).
- **Parents narrower than their children** (Bekhorot 10, Kiddushin 8 Medium): the harvest step now
  runs `anchor_pass.widen_parents()` on every outline and prints what it widened.
- **The "prohibited" check matched "prohibition"**; it now counts only the word "prohibited". None
  of the 60 outlines uses it.

**Prompt revision v2 (2026-10-18, author's write-up "AnyDaf Outline Prompt Revisions", from comparing Medium and High; not yet run).** `outline_pass.py` now has: an overall test and a Voice section; Headers (one statement or question, at most one colon, "Why" for principle sections, sages named only when their position is at issue) replacing the old heading rule; Summary lines (top level: stakes and principle first, never "Three steps:"; lower: narrate) replacing the gist rule; bullets in the teacher's voice; "Give the reason"; illustration rules (concrete scenarios side by side, ruling on the object, relationships as labeled lines, case and ruling in separate bands, outcomes under figures, speech in `#bubble`/`#thought`) and which figure to use for whom; `title` on every chart and picture (the site numbers them); chart `tags` from a closed outcome list (`OUTCOME_TAGS`, with a share after a colon, `pays:1/2`) replacing `tones`, with untaggable cells listed in editorial `tag_questions`; and `quiz` (8 questions: q, options right one first, why, line). `check_output()` flags label-and-list summaries, headers with 2+ colons or a dash, quoted speech with no bubble, missing titles, tags off the list, quiz problems. `--suffix v2` writes `04_outline_opus55_medium_v2.json` beside the current results. Previous prompt: `outline_pass.before_voice.py`. The Chagigah 6 example was rewritten to the new rules, with a quiz and a speech bubble in its first picture (old: `example_chagigah_6.before_voice.json`, which `hebrew_pass.py` still pairs with the Hebrew model). `outline/sprite.svg` (old: `sprite.before_figures.svg`): the sage now has a mantle and scroll, the man in the case a belted tunic and no head-cloth, plus `#girl`, `#kohen`, `#court`, `#counter`, `#bubble(-r)`, `#thought(-r)`, `#coins`, `#coin`, `#document`, `#garment`, and flat badges `#badge-*` in iMishna's frame. The renderer numbers charts and pictures, shows their titles, and draws the icon alone in tagged cells (word as tooltip; shares after it, `divides:3/4,1/4` -> ¾, ¼) plus a key pairing each icon with its word (tags sharing an icon share an entry, "✓ Permitted / Keeps it"; in its own box below the chart, author's choice); Settings "Icons in charts" (`prefs.badges`). **Tag list policy (author, 2026-10-18): stay broad; no fixed cap (roughly 20–30 pairs was discussed as a sense of scale, not a rule).** New tags come after a batch: gather the batch's `tag_questions`, the author maps each group to an existing tag or approves a new one (word, color, icon), then the untagged cells are filled in without regenerating the outline; a tag with no icon yet shows its word. **Existing outlines tagged 2026-10-18** by `daf-processor/tag_pass.py --site` (Sonnet 5 batch, one request per outline, reuses the prompt's own tag rule; $0.94 for 72 outlines, 246 charts; originals `*.before_tags.json`; Hebrew outlines copy Medium's tags by section id). It left 111 cells in `tag_questions` (main gaps: liable/punishment, obligated, pure/impure, doubtful). **2026-12-01 (author):** two-sided rulings that are neither good nor bad take a blue/amber pair, as pays/exempt do; green/red stays for permitted/forbidden, valid/invalid, takes effect. New tags `applies` (liable, obligated, must, impure; blue) / `not-applies` (amber), no icon yet (the cell shows the word). `tag_pass.py --fill` (Sonnet 5 batch, $0.18) filled 42 of the 115 open cells (+13 in Hebrew outlines, copied from Medium), sending only charts with questions and never changing an existing tag (originals `*.before_tagfill.json`); 15 non-money cells the first pass had marked `exempt` (karet, bekhorah, covering the blood) became `not-applies`. Doubtful, conditional and two-outcome cells stay untagged. Diagram rulings use the same tags (lettering only, no badges). Site redeployed with these 2026-12-01. **V2 test run (2026-10-18):** BM 2–5 + Bekhorot 13 with the revised prompt (Opus 5.5 Medium, batch, $4.43; tag `opus55_medium_v2`, on the site as "(V2)"; deploy recipe adds `s/_V2$/@opus55_medium_v2=V2/`). The author's review of it added: glosses at the first mention outside a heading; numerals for amounts over ten; italics in headings and picture labels; one point per picture, claims in separate bubbles, each outcome once, paired badges, blue/amber (not ✓/✗) for oath/division; chart cells may carry two tags joined with `+` (the disputed one first) and mark the ruling words in `**…**`, which the renderer sets larger in the outcome's colour (green/red for good/bad tags, blue/amber pairs from `PAIR` otherwise); keeps uses the acquires icon. `check_output()` now also flags spelled-out large numbers in headings, "over the …", a key term naming two things, and picture labels crossing a figure, object or line (`label_overlaps`, estimated from label length). Key terms from the tractate's other built dafim link where a daf mentions them (`SHARED_TERMS` in build_prototype.py; glossary shows "On Bava Metzia 2"); they are left out of the games and the top terms list. Review page: https://claude.ai/artifact/Vxv4FdUVSWs6Yt69jNqQAN. Waiting on the author's review, then a test run (BM 2–5 + Bekhorot 13, Medium, `--suffix v2`, 5 requests, about $3.50, needs authorization). The site has not been redeployed with the new sprite yet.

#### Transliteration standard (author-approved 2026-09-24)

`daf-processor/outline/transliteration.md` + `transliteration_exceptions.json`. Kaf without dagesh
= **kh** (chinukh), chet = **ch**, final ה = **-ah**, tz, t (never s), apostrophe for א/ע between
vowels only where they would otherwise run together (re'iyah, but nituach), and an apostrophe
for prefixes, never a dash (ve'nituach, be'Sinai: the author finds dashes academic and off-putting). Conventional spellings override via the exceptions
list (first entry: *halakha*, not halakhah), plus tractate names as the app lists them and sages'
names in common usage. Why a standard was needed: with no rule the model copies whatever source
it is reading — the shiur essays mostly write kaf as "ch" (halacha 5,945 vs halakha 926; chinuch
232 vs 0), Sefaria writes "kh" and "ḥ" (halakha 18,789 vs 0). The Chagigah 6 example was respelled
(chinuch → chinukh, mehacha → mehakha, venitu'ach → ve'nituach, u-feratot → u'feratot,
beSinai → be'Sinai); the rules go into the prompts with the other queued
changes. Shiur essays: later, not urgent (TODO.md).

#### Key conceptual terms (glossary) — pilot built 2026-09-24, not yet run

| File | Role |
|---|---|
| `key_terms_pass.py` | Pilot pass: per-daf key terms from the daf text + an existing outline (default: Opus 5.5's). One batch per model; `--dry-run`, `--check-only`. Writes `outline/results/<key>/05_key_terms_<model>.json`. Local checks: section ids exist, aliases occur in the outline, Hebrew occurs in the daf text (warning only — a term like *chinuch* can be key without appearing verbatim) |
| `outline/key_terms_example_chagigah_6.json` | Hand-drafted worked example (8 terms), **awaiting author review** — its definitions set the model's standard |
| `build_master_glossary.py` | Local clustering into `outline/glossary/master_draft.json`: groups spellings by Hebrew skeleton + folded transliteration, splits senses by the `sense` line, keeps every candidate definition with its daf, suggests related AskAnyDaf taxonomy topics (suggestions only: the taxonomy is coarser, e.g. *olat tamid* → Korban Tamid, and Hebrew homographs collide, e.g. חינוך/חנוך) |

The pilot is a separate pass so it can reuse the 12 existing outlines; in production the same
instructions fold into the outline call.

**Pilot run 2026-09-24** (12 dafim × Sonnet 5 and Opus 5.5, effort `medium`, batch): **$1.30
total** ($0.37 Sonnet, $0.93 Opus 5.5). Both gave 6–8 terms per daf; half of Opus 5.5's 90 terms
were also Sonnet's. Local checks: Opus 5.5 clean on aliases and fields; Sonnet 5 put Hebrew
spellings into `aliases` 52 times (against the instructions) and left 2 fields empty. On BM 11,
Sonnet listed *yad* and *shaliach* as separate terms and attached *kinyan chatzer* to nearly every
section; Opus 5.5 folded yad/shaliach into the *kinyan chatzer* definition and added *omed be-tzad
sadehu* and *shikhechah*. Author review pending: https://claude.ai/artifact/Xqa5a7rhaK7EFUg6THCHz9
(built by `build_key_terms_review.py`). `build_master_glossary.py --tag opus55`: 98 terms → 91
entries, 1 flagged for sense review.

Design (agreed 2026-09-24):

Not a vocabulary list of hard Aramaic words: the legal categories and principles a sugya turns
on (*chatzer*, *yad*, *shaliach*, *ona'a*, *garuf ve-katum*, *mitztamek ve-yafeh lo*), 3–8 per daf.
- **Per daf (easy, a few cents):** add `key_terms` to the outline call: term (Hebrew +
  transliteration), short definition, one line on how it's used on this daf, ids of the sections
  where it matters. UI: list at the top of the outline + highlighted in bullets, tap to define.
- **Consistency across Shas (the hard part):** (1) a sharp selection rule so it doesn't drift
  into vocabulary; (2) sense disambiguation — *chatzer* as kinyan (Bava Metzia) vs. courtyard
  (Eruvin), *yad* as acquiring hand vs. *yadot nedarim* — each sense its own entry;
  (3) a **master glossary**: one reviewed core definition per concept + a daf-specific usage
  line, which also normalizes spellings (chatzer/chatzeir/hatzer); (4) definitions are halakhic
  statements, so the author reviews the few hundred core concepts once; rarer terms may ship
  marked as drafts.
- **Head start:** the AskAnyDaf taxonomy (`topic_analysis/taxonomy/seed_taxonomy.json`, 1,222
  entries / 30 categories) and the 28,982 canonical corpus terms seed the master list, and let
  key terms link into AskAnyDaf's topic browsing later.
- **Plan:** pilot on the 12 test dafim → cluster by sense into the master glossary (seeded from
  the taxonomy), draft core definitions for author review → per-daf terms link to master entries.

#### Saved Bavli text (`build_daf_text.py`, 2026-09-24)

Our own copy of the whole Bavli text for the web app (and later the apps), so the Gemara shown
always matches the outline's anchors. `daf_text/<Tractate>.json` holds **5,407 amudim**: 5,165
collected from the pipeline's cached `sefaria*.md` files, 242 fetched from Sefaria (of 260 tried) with the
pipeline's own `sefaria._fetch_amud` (verified to number segments identically to the cache on
three amudim, including a Shekalim Yerushalmi ref). The 18 amudim with no text are tractate ends
on amud a, plus Nazir 33b, which Sefaria itself has as empty. Zero API cost; `--dry-run` counts,
reruns are resumable. `daf_text/` is gitignored (77 MB, regenerable in ~3 min).
`--upload` loads the Supabase table `daf_text` (one row per amud; created by
`daf-text-migration.sql`, repo root). **Loaded 2026-09-24: 5,407 rows**, publicly readable. The English is CC BY-NC
(William Davidson): pages showing it need a credit line.

#### Live-text daf image (`page_layout/`, 2026-09-24)

Word boxes on the apps' own Vilna scans (the Drive files in `pages.json`, fetched full size; BM /
Kiddushin / Bekhorot are 3468-3544px wide, Yevamot 2617px), from the author's POC (Claude Chat).
Aligns known Sefaria text (Gemara: "Wikisource Talmud Bavli"; Rashi/Tosafot: "Vilna Edition",
same segment numbering as our labels) to printed words by width with a DP — no OCR, no API.
`python -m page_layout.run Tractate 2a-11b` → `page_layout/out/<Tractate>/<amud>.json` (words with
refs; `segments`: one box per printed line per Gemara segment or comment). Run ranges in order:
each amud records `carry_out` (comment words left for the next amud) and the next one must place
exactly those. Before chaining, a free carry-in plus a free carry-out let a whole column shift by
four lines at almost no cost (Bekhorot 13a). Other rules learned: type sizes are measured per page (histogram peaks),
never fixed (Bekhorot's glyphs are ~10% smaller, and its Tosafot is smaller than its Rashi); look
for the margin gutters in the upper-middle band (bottom notes can span the full width); full-width
lines above and below the Gemara each try both owners; overlapping line boxes are merged until none remain (otherwise shared glyphs are read twice); lines thinner than half the commentary type are ornament (BM 2a's decorated opening word was cut into slivers that ate Rashi's words; found by the author). `page_layout.viewer` builds a review page,
`page_layout.report` the QC summary. Status and open items: TODO.md "Live-text daf image".
Bava Batra from 29a prints Rashbam in Rashi's column: `fetch.inner_commentator()` swaps the
name, and the refs read "Rashbam on Bava Batra 84a:…".

**Layout fixes (2026-12-01, diagnosed 2026-12-05; NOT uploaded to R2).** Code changes: `layout.type_height` (a line's size from its height-histogram peak when short lines' colons and reference marks pull the median down; BM 3a.14's row was filed as Tosafot), `layout.broken_ratio`/`heal` (scans that lost their thin strokes, Bekhorot 13b, are closed vertically; `run.amud_json` aligns raw and healed and keeps the cheaper Gemara; qc records `broken`/`healed`), a line wholly beside the Gemara column is never Gemara (Bekhorot 13a's Tosafot "הלוקח."), the in-column Gemara cut lowered (0.27 -> 0.12 of the size gap), and `split_tall` never leaves a piece under 0.6 of a line pitch. New: `scan_slips.py` (Gemara rows filed as commentary, no images: 195 of 5,349 amudim before), `rerun.py LIST` (reruns chosen amudim in order, following carry-over changes), `compare.py OLD SETS` (before/after per set). Old output kept in `page_layout/out_before_2026-12/`; rerun set `rerun_2026-12.txt` / `_sets.json` (281 Gemara-flagged, 110 unflagged with a slip, 300 random clean). Diagnosed 2026-12-05 by switching each change off on the regressed pages (constants `run.COL_CUT`, `run.BESIDE`, `layout.SPLIT_MIN`, `layout.TYPE_PEAK`, `layout.BROKEN`): the clean pages' rise was the column cut at 0.12 (now **0.16**, which restores them and keeps Arakhin 6a); Yevamot 103a broke only when the peak rule and the stricter split acted together, flipping the page's detected sizes (14/21 -> 21/25), so a page that comes out flagged is now also aligned without the peak and the better result kept (fewer unplaced words, then cost/word; raw cost isn't comparable, it grows with the words found; `qc.peak_off`); Moed Katan 29a's bad result was stale. Rerun of the set (717 amudim): Gemara-flagged 281 -> 175, slipped-row amudim 195 -> 66, clean sample flat (0.138 -> 0.135, one newly flagged: Yevamot 114b, 6 unplaced). **Full Shas rerun done 2026-12-06** (`run_all --redo`, ~2.5 h, no API): of 5,349 amudim, Gemara-flagged 281 -> 182 (106 fixed, 7 newly flagged), slipped rows 195 -> 70, mean Gemara cost/word 0.155 -> 0.145; ~50 pages slightly worse (listed by `compare.py` against `out_before_2026-12`). Uploaded to R2 the same day with `compact.renumber` (5,215 objects changed); `upload_r2.py` now runs from daf-processor's venv (boto3 installed there; system python no longer has it). Separate, older: Ta'anit's Rashi and Tosafot come back empty from Sefaria (0 tokens before and after).

**All of Shas (2026-10-09).** `python -m page_layout.run_all` (daf-processor's venv) runs every
tractate in the scans' order (pages.json; Shekalim and Kinnim skipped, no Bavli Gemara on Sefaria;
Tamid Gemara only), resumable (an amud already in out/ is skipped), logging to
`page_layout/run_all.log` and `out/_summary.json` (done / flagged / errors per tractate). Scans are
deleted after each amud (all of Shas is ~11 GB; free disk was 13 GB). ~2.5 s an amud. Sefaria
answers 404 for an amud with no Tosafot at all (Berakhot 5a); `fetch._sefaria` treats that as
empty. **Storage: Cloudflare R2**, the bucket AnyYCTorah's read-aloud audio uses (`yct-torah-audio`,
keys in `AnyYCTorah/scripts/content_index/.env`): `python3 -m page_layout.upload_r2 --apply`
(system python3, which has boto3) writes the site version (`page_layout/compact.py`, ~13 KB an
amud, ~75 MB for Shas) to `daf-layout/<Tractate>/<amud>.json` (apps' names, slugT spelling),
skipping unchanged objects. The bucket allows no cross-site reads (and these keys can't change
its settings), so the web page reads through its own `api/layout` function; the apps can read the
public r2.dev address directly. Any daf without an outline now gets its live text (`runtimeDaf`);
dafim with an outline still carry it in their data file.

**In the web prototype (2026-09-28).** Layouts now cover all 131 amudim the preview site shows
(the 12 test dafim + the 30-daf batch; Gemara clean everywhere except 6 unplaced words on
Yevamot 33b). `build_prototype.py`'s `page_layout()` puts a compact overlay per amud into each
daf's data file (`layouts[amud] = {g: {label: boxes}, c: [{who, on, boxes, dh, text}], rough}`,
boxes as fractions of the page so any image size fits; comment text is Sefaria's full Vilna text,
split at the dibbur ha'matchil). In `app.html`'s Daf pane: an SVG over the scan marks the current
section's Gemara lines with one blue border, no fill (`.secp`; `rowHulls` merges each printed row's boxes first,
or the gaps between segments on a row show as little holes; author 2026-11-08; not when the outline is off
screen, body class `textonly`; the Rashi/Tosafot on those lines were tinted amber until then, dropped as distracting); following the
outline turns to an amud the section is on (staying on the one in view if the section is on it)
and scrolls its first line into view; a tap (a press that doesn't move, so dragging still pans)
on a Gemara line moves the outline there and shows the line's Hebrew and English, and on a
comment shows its text and moves the outline to the Gemara it glosses; lines belonging to a
neighbouring daf's outline say so; "Highlight on the page" turns it off; an amud whose Gemara
alignment was flagged says positions are approximate. Hit-testing is done in JS, not by the SVG,
so pointer capture for panning keeps working.

#### Hebrew outlines (2026-10-05) — model outline in review

For Israeli readers, mainly mamlachti-dati high schools (author's call; midrasha register: plain
modern Hebrew in full sentences, the Gemara's own terms in Aramaic, no unexplained abbreviations).
`daf-processor/outline/example_chagigah_6_he.json` is a hand-written Hebrew Chagigah 6, written
fresh rather than translated, with the same structure as the English example: `lang: "he"`, key
terms and sages inside, shiur insights translated. Its five pictures are the English ones
mirrored (shapes in a `matrix(-1 0 0 1 W 0)` group, labels unmirrored and placed at W−x), so
sequences, camps and timelines run right to left; `fix_hebrew_direction()` then marks the labels
rtl. The renderer lays out any outline with `lang: "he"` right to left (`dir="rtl"`, CSS logical
properties throughout, Hebrew interface words in `WORDS`, Frank Ruhl Libre and Assistant type),
matches Hebrew key terms with the prefix letters ו ה ב ל מ ש כ, and skips a term after a Hebrew
negation; `hebSageMatcher` matches sages' Hebrew names (רבי / ר'). Charts start from the right
because the table is rtl. A daf whose outline is Hebrew is the Israeli version of the page (`HE` in app.html, body class
`hemode`): the Gemara pane shows Sefaria's Hebrew Steinsaltz ("William Davidson Edition - Hebrew",
CC BY-NC, credited under the text) in place of the English, with the switch reading
א / א+ביאור / ביאור; the English shiur (text pane and audio) is hidden, though the outline keeps its
shiur insights (author: outlines can and should include them). The Steinsaltz is saved for all of
Shas by `build_daf_text.py --steinsaltz` as `hx` on each line of `daf_text` (Supabase and
daf_text/*.json; raw copies in daf_text/steinsaltz/), one request per tractate; Sefaria spells
this edition Eruvin and Chullin, and has none for Shekalim, Kinnim or Middot. It is numbered line
for line with the Gemara; 98 amudim have one Gemara line it doesn't explain (a chapter's closing
"hadran" line or an empty line), found by matching the Gemara words Steinsaltz quotes in bold
(`skipped_line`). 81,484 lines in all. On the preview site it is "Chagigah 6 (HE)" (`chagigah_6@he=HE`;
`Local.aids` reads the file for tag `he`). **Hebrew interface (2026-10-06):** an English / עברית
button on the bar (or `?lang=he|en` in a link; remembered as `prefs.ui`) reloads the page in the
other language at the same daf. In Hebrew (`UI`/`RTL` in app.html) the whole page is `dir="rtl"`
(the page CSS now uses start/end properties throughout), all wording is Hebrew (`HEW`, keyed by the
English: `i18nStatic()` translates the fixed markup once on load, `tr()` the code's own strings),
tractates and dafim are named in Hebrew (`dafName`, `amudName`, `dispTitle`), the ← → keys swap,
every daf is in the Israeli mode above (Steinsaltz, no shiur or audio), the outline menu and ✦ marks
list only Hebrew outlines (`DAFIM_UI`, `OUT_BY`; `OUT_ALL` keeps the English ones, offered as
"הצגת המתווה באנגלית" on a daf with no Hebrew outline), and the Sages window shows Hebrew names and
Sefaria's Hebrew bios (`bio_he`, 262 of 1,032 sages; `alts_he`, `wiki_he`, Hebrew teacher/student
names, all added to `build_sages.py`'s panel). The renderer now sets `dir="ltr"` on an English
outline rather than leaving it unset, so it stays left to right inside the Hebrew page; the page
scan is always `direction:ltr` (its panning uses scrollLeft). The columns keep the English order
in Hebrew (author: the Talmud reads right to left, and in Hebrew it comes first): `.main` and
`#outCol` stay ltr and only their contents run rtl. **Entry address (2026-10-06):** a first visit
through italmud.com / .org opens on the outline alone, through the AnyDaf address
(anydaf-outlines.vercel.app) on the daf page and the shiur side by side, no outline (`ENTRY_TEXT`;
author, 2026-10-09); after that each domain remembers the reader's own choice. With two panes
open, the first pane's Daf / Gemara / Shiur switch (`#paneSeg`) moves from the top bar into its
own header (`layoutPanes`). The daf page's explanatory paragraph is gone. The Sages window opens each card's About. With Contents open,
Hebrew reads Gemara, Contents, outline from right to left (CSS `order`); there the contents
column's handle sits on the outline's edge and the text side's on the Gemara's own edge (`#gGem2`,
inside `.gem`). The contents column has a Close button (סגירה) at its top in both languages. With the text side alone on a
wide screen, the daf page keeps the size it has beside the outline (`--gemw`), centred, so the zoom
steps match in both views (a whole-page fit was tried and was too small to read). On the daf page,
"Show the text on tap" (`#popTog`, `prefs.pop`) turns off the line/comment box for testing; a tap
still marks the line and moves the outline and the audio. Hovering draws one border
around the passage's outside (`drawHover`: line boxes stretched to meet, edges of the covered grid),
not a box per printed line; the line the shiur is reading gets the same single teal border over
its fill (`outlinePath`, shared). Sage links skip a verse citation ("I Shmuel 1:22": a numbered book
before the name or chapter:verse after it), and English Chagigah 6 uses the example's own sages
(`EXAMPLE_SAGES`) instead of the name-matching guesses, which had listed the Amora Shmuel. **Hebrew Kiddushin 2–12 and Bava Metzia 2–11 (2026-10-16):** `daf-processor/hebrew_pass.py` (Batch, Opus 5.5 Medium, 21 requests, all succeeded, ~48K output tokens per daf; batch msgbatch_01698DPf2L4Uwg2UgisoRWBJ) adapts each English Medium outline into Hebrew rather than writing a fresh one (author's choice): same sections, ids, anchors, charts and sages, pictures mirrored right to left, with the English and Hebrew Chagigah 6 as a model pair; `check_same()` compares with the English (all 21 clean). Results `outline/results/<daf>/04_outline_he.json`, on the site as "(HE)" (`<daf>@he=HE`). Their quizzes are the hand-written English ones translated by hand (`quizzes/<daf>_he.json`). Earlier plan: once the author and an Israeli reader approve it: a Hebrew outline pass on 10 dafim (Batch, about $7–8;
needs authorization).

#### Key terms in the original (author, 2026-09-25) and the local repair

The outlines wrote many key terms in English ("oven", "firstborn donkey", "stain", "swept"), and the
key-term instructions allowed an English rendering as an alias, so the glossary linked "swept" to a
definition of "swept". Not caused by the round-3 Hebrew rule alone: the 11 original test outlines
(before that rule) did it too. **Rules now** (`outline_pass.py` "Hebrew and Aramaic words: key terms in
the original", `key_terms_pass.py`): anything that merits a key-term entry is written transliterated
every time, with its English once in parentheses at first mention; aliases are transliterations
only; opposites are separate entries (*mitztamek ve'yafeh lo* / *ve'ra lo*, *chatzer ha'mishtameret* /
*she'einah mishtameret*), or one entry names both and defines each. Previous prompt kept as
`outline_pass.before_terms_rule.py`.
**Repair of the 71 existing outlines, no API:** `fix_key_term_english.py` (RULES = 110 English->term
pairs reviewed by hand from 220; applies only where that daf's own glossary listed the English;
skips quotes, italics, existing glosses, SVG labels; glosses the first mention; fixes a/an), 1,030
changes, originals kept as `*.before_termfix.json`. Then English aliases dropped, transliterations
added (`add_translit_aliases`), Shabbat 38 hand-edited (swept / returning / penalized / shrivels),
*mitztamek ve'ra lo* and *chatzer she'einah mishtameret* (BM 11, all three versions) added as their
own entries, opposite aliases dropped on Shabbat 21, Kiddushin 9 and 10, and "prohibited" ->
"forbidden", "dilemma" -> "question" on the 11 older test outlines. The renderer now always matches
the term itself, tries dash and apostrophe spellings, and never links a term right after a negation
(*shelo lishmah*).
Chart colors: the outline pass now marks each cell itself (`chart.tones`, same shape as `rows`, "ok" / "no" / null, validated by `check_output()`), and the renderer uses that when present. The word-reading below (`cellTone()`: a cell stating one ruling is colored whole, else only its ruling words; quotes, "that he may", "the answer fails" ignored) is only the fallback for outlines made before `tones`. Also 2026-09-25 (author's list): chart cells color rulings (permitted / valid / acquired / succeeds /
takes effect / betrothed green; the negatives red; liable/exempt deliberately not, since which is
the good outcome depends on the case); glossary order "As they appear" / A–Z (`glossary(..., {order})`,
`setOrder`); Sages box has a larger-size button and a divider to size the timeline.

#### Blind A/B test on Vercel (2026-09-25) — https://anydaf-outline-test.vercel.app

`build_ab_review.py --hosted ../AnyDafWeb/ab-site` writes a stand-alone copy whose votes are saved
per daf ("Save verdict" / "Save and next daf") to Supabase `outline_ab_votes`
(`outline-ab-votes-migration.sql`, insert-only for the public key; a random tester id in the browser
groups one tester's votes, and the latest row per tester and daf counts). The key stays in
`outline/ab_key_round3.json` (gitignored: the repo is public, so the key and any fixed shuffle seed must
never be committed; `build_ab_review.py` draws a new random assignment on every build); `fetch_ab_votes.py` tallies and unblinds. Vercel project
`dovlinzers-projects/anydaf-outline-test`; rebuild into `ab-site/` without deleting `.vercel/`.

#### Sages panel pilot (`build_sages.py`, 2026-09-24)

No API cost. `fetch` caches Sefaria's people topics ("talmudic-people" + "talmudic-figures", then
everyone they name as teacher/student/colleague: 1,032) and Hebrew Wikipedia's category trees
(אמוראי ארץ ישראל / אמוראי בבל / תנאים, by generation) under `outline/sages/cache/` (gitignored);
`build` merges them into `outline/sages/sages.json` (Sefaria has generation codes like A2, T4,
A3/A4, TA, but no region; region comes from Wikipedia via Sefaria's heWikiLink, or a unique
Hebrew-title match, then `authorities_taxonomy.json`, then `outline/sages/overrides.json`, which is
for the author to confirm); `mentions KEY...` matches Hebrew names in `daf_text/` (nikud stripped;
title + name, a few one-word names, and "רב"/"לוי" only after אמר). Names shared by several sages
get a guess from the era of unambiguous sages within two lines (restricted to tanna'im when every
candidate is a tanna, and likewise for amora'im), shown with a "?"; it is often wrong. **Since
2026-09-27 the outline pass names its sages** (previous prompt kept as
`outline_pass.before_sages.py`): `sage_candidates()` puts the names `find_names()` finds in the
lines to outline into each prompt, with every candidate's id and description; the model returns
`sages: [{id, name, full_name?, hebrew, sections}]`, `id` null (with `full_name`) for a sage the
list missed (bare "רבי" = Rebbi isn't matched locally) or one named only from the shiur; biblical
figures (Shmuel the prophet), schools, anonymous voices and rishonim are left out. `resolve()`
maps an entry to its sages.json slug; `check_sages()` runs at harvest; `panel(key, outline)`
prefers the outline's list (no "?") and falls back to the guesses for older outlines. The Chagigah
6 example's sages are `EXAMPLE_SAGES` in `outline_pass.py`. `panel(key)` shapes the list for the prototype,
which shows it as a pop-out ("Sages" button). The shared renderer highlights the sages' names in
the outline (`sages: [{aliases}]`, `onSage`): spellings are compared by a folded skeleton (R./Rabbi,
ch/h, a final h, doubled letters, vowels dropped except a final one, "son of"/"bar R." -> "b"), with a comma before the patronymic kept in the name ("Rabbi Eliezer, son of Rabbi Yosei HaGelili" is not R. Eliezer ben Hyrcanus; fixed 2026-12-03), and
a trimmed match may drop a trailing ordinary word but never a patronymic or the name after a bare
title (so "Rav Nachman bar Yitzchak" never links to Rav). A sage links once per daf, at the first
mention (author's call, 2026-09-24; key terms too); Detailed and shiur bullets can hide, so
a mention there links without using up the first one. `mentions` scans the lines the outline's
anchors cover, which often start on the previous amud (Chagigah 6 opens on 5b). Line labels (e.g. 11a.6) are the sync
key only and are hidden from readers (author: too technical). The pop-out (`AnyDafWeb/prototype/
app.html`, `#swin`): order As they appear / A–Z / By era; the timeline stays pinned at the top
(row labels sticky, the EY/Bavel bands reach the panel's left edge) and follows the card list as
it scrolls, highlighting and scrolling to the sage whose card is in view. After a jump
(`showSage`), following is held until `scrollend`, or the smooth scroll drags the highlight
through every card in between. Each card's "In the outline" pills jump the outline to that
section.

#### Delivery: two parallel tracks (author's direction, 2026-09-24)
1. Implement the study aids (outline, charts, illustrations, key terms) in the AnyDaf app.
2. A standalone web app for this audience, which doesn't need most of AnyDaf's features and has
   room for more (e.g. text beside outline, the extended-sugya / mind-map view, glossary browsing).
   **Location: with AnyDaf, NOT with AskAnyDaf** (AskAnyDaf is shelved). Mirror AnyTorah's layout,
   where the web app lives in the same repo as `AnyTorah/AnyTorahWeb/` — i.e. `AnyDaf/AnyDafWeb/`.
   Don't reuse the existing `AnyDaf/web/` folder: that holds the WordPress widget, episode/page
   builders and the proxy worker, a different job. (An Ask AnyYCTorah web app is also expected,
   following the same app + web pattern.)
Architecture intent: generate once (daf-processor batch pass) → store per-daf JSON in Supabase →
both surfaces read the same data. **Decided (author, 2026-09-24): one shared HTML/JS renderer —
the prototypes' — used by the web app and embedded in both apps via WKWebView / Android WebView
(the apps already do this for articles, `ArticleReaderView`/`ArticleReaderScreen`). Reasons:
SwiftUI/Compose don't render SVG natively; the nesting/toggle/chart/link UI already exists;
and one renderer gives iOS/Android parity for free instead of a third and fourth copy to sync.
Cost: less native feel, and offline caching of the JSON needs its own handling.

**Web app, first features (author, 2026-09-24):** a parallel pane beside the outline showing the
Gemara text (Hebrew/Aramaic + English, from the cached Sefaria files) or the daf image, scrolling
in step with the outline; and pop-out windows (glossary list first; charts, illustrations and the
mind-map view are natural candidates).
- **Sync anchors:** every outline section now carries `"text": {"from": "6a.8", "to": "6a.15"}`,
  the Sefaria line labels the model was shown (`outline_pass.py` prompt + worked example;
  `check_anchors()` validates labels exist, run forward, nest inside the parent and follow text
  order, and prints problems at harvest — free, local). The 2026-09-24 test outputs predate this
  and have no anchors.
- **Written shiur pane (planned):** the shiur (`03_final.md`) can scroll in sync too, at zero API
  cost. Its Gemara blockquotes are verbatim Sefaria text (v10 assembly), so each maps to Sefaria
  labels by the same matching `find_sefaria_indices.py` already does; outline `text` ranges use
  the same labels. Same approach as the phone app's Shiur↔Text sync (see "Text View Segment
  Navigation", including its four fixed bugs — reuse that range/owning-segment logic). Known
  limits: ~23% of a daf's Sefaria lines aren't quoted (fall back to the nearest earlier quote);
  commentary rides with the quote before it; where the shiur departs from text order (reviewing
  the previous daf, a back-reference), keep the sync monotonic. Optional later: have the outline
  pass also cite the essay section each `shiur` bullet draws on.
- **Daf image:** anchors can flip the image to the right amud, but not point at a line — there is
  no line-position data for the page images (`pages.json` is Google Drive thumbnails). Line-level
  highlighting on the image would need a separate source of page-layout coordinates.

