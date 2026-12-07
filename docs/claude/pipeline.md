<!-- Moved out of CLAUDE.md on 2026-12-07, unchanged. Daf processor: shiur pipeline (passes 1-3), v10 Sefaria-first assembly, known bugs and fixes, upload_to_supabase. -->

## Daf Processor (`AnyDaf/daf-processor/`)

**This is the canonical daf-processor.** Do NOT use `old-dp/` (a retired copy kept for reference only).

**Anthropic API usage policy — always follow:**
- **Never run `main.py` (or anything else that calls the Anthropic API) without first getting explicit authorization from the user for that specific run.** State what will run (which dafs/passes) and roughly how many API calls that means before starting.
- **Default to the Batch API, not `--no-batch`.** Batch mode gets a 50% cost discount; only use `--no-batch` (direct/synchronous calls) when the user has explicitly said they need faster turnaround for that run and has accepted paying full price for it. Don't default to `--no-batch` just because it's easier to monitor progress.

Key scripts:

| Script | Purpose |
|--------|---------|
| `main.py` | Entry point — processes SRT files through all passes |
| `pipeline.py` | Orchestrates passes 1 / 2 / 2.5 / 3 + amud B detection |
| `prompts.py` | All Claude prompt templates |
| `find_amud_b.py` | Detects amud B boundary; auto-called by pipeline after pass 3 |
| `upload_to_supabase.py` | Uploads `output/` dirs to Supabase `shiur_content` + optionally `shiur_sections` |

`pipeline.py` imports from `prompts.py` (not `prompts2.py`) and `find_amud_b.py`. **Never reference `prompts2.py` or `pipeline2.py`** — those files no longer exist.

Output dirs live in `daf-processor/output/<masechta>_<daf>/` with files:
- `01_segmentation.json` — macro/micro segments + amud_b fields (written by find_amud_b)
- `02_rewrite.md` — pass 2 essay
- `025_cleanup.md` — pass 2.5 cleaned essay (note: filename is `025_`, not `02.5_`)
- `03_final.md` — final essay with Sefaria blockquotes
- `sefaria.md` — cached Sefaria text for the full daf
- `sefaria_prev.md` — b-side of preceding daf (context for pass 3)
- `sefaria_next.md` — a-side of following daf (context for pass 3)

### Pipeline Passes (pipeline.py)

Passes run in sequence: 1 → 2 → 2.5 → 3 → amud B detection. Use `--passes <N>` to run a single pass; use `--resume` to skip passes whose output files already exist.

**Pass 1 — Segmentation** (Haiku): SRT timestamped text → `01_segmentation.json`
- Prompt: `segmentation_prompt()`. Accepts `--amud a|b` when a shiur covers only one amud.
- Post-processing `repair_segmentation()` runs automatically on every pass 1 output:
  1. Sorts micro-segments within each macro by timestamp
  2. Re-anchors each macro's timestamp to its first micro
  3. Sorts macros chronologically
  4. Splits non-contiguous macros (Claude sometimes groups thematically across time gaps) by inserting a `(continued)` segment at the correct chronological position — iterates until no overlaps remain
  5. Enforces 25-char `display_title` limit on all macro and micro segments
- Retries once if output JSON is invalid.

**Open, deferred — micro-segment thematic grouping can override chronology (2026-07-31).**
`repair_segmentation()` already guards against this at the macro level (item 4 above), but
found a micro-level instance on Bava Batra 84: the "*im hayah pikeach, socher es mekoman*"
mishna clause was spoken at 28:08, inside "Meshicha Rule"'s own window (26:48–28:49) — well
before "Flax Hagbaha" (28:49) and "Attached Items" (28:59) — but segmentation assigned it to
"Attached Items" anyway (its generated micro-title literally reads "...Smart Buyer Can Rent
Space for Alternative Kinyan," grouping it with "attached items" as a shared theme). Pass 2
then wrote it in that position, faithfully following segmentation's order — pass 2 is not at
fault here, unlike the aggada-scoping gap above. Confirmed against both the SRT and the
Mishna's own text (this clause is textually part of the *first* teaching, before the
separate flax teaching begins), so this wasn't a borderline call. User-assessed as minor and
not worth chasing alone; noted here in case a pattern shows up across more dafim later.

**Pass 2 — Rewrite** (Sonnet): raw SRT text + segmentation JSON → `02_rewrite.md`
- Prompt: `rewrite_prompt()`. Produces a written essay; inline Aramaic is translated to English.

**Pass 2.5 — Cleanup** (Sonnet): `02_rewrite.md` → `025_cleanup.md`
- Prompt: `cleanup_prompt()`. Preserves Aramaic direct quotes hidden in HTML comments; strips inline re-citations and other artifacts. This output feeds pass 3.

**Pass 3 — Source Insertion** (Sonnet — see model-choice note below): `025_cleanup.md` + Sefaria text → `03_final.md`
- Prompt: `source_insertion_prompt()`. Inserts Sefaria Hebrew/Aramaic + English translation blockquotes after each `##` macro header where relevant. Strips the HTML comments from pass 2.5.
- Fetches (and caches) three Sefaria texts: current daf, b-side of preceding daf, a-side of following daf — all three are passed as context so the insertion model knows where the daf begins and ends.
- Skips gracefully if Sefaria text is unavailable.
- Uses `025_cleanup.md` if it exists; falls back to `02_rewrite.md`.
- **Why Sonnet, not Haiku:** Haiku unreliably preserved `##`/`###` document structure on dense, quote-heavy dafs (silently merging or fabricating headings) — on a 10-daf test set Sonnet was 10/10 clean where Haiku was 5/10. `SOURCE_INSERTION_MODEL` in `config.py` was switched accordingly.
- **Structure/bold audit runs automatically after pass 3** — see below.

**Amud B Detection** (local, no API): runs after all passes via `find_amud_b.process_dir()`
- Reads `01_segmentation.json` and `sefaria.md`/`03_final.md` to locate the amud B boundary
- Writes `amud_b_segment_index`, `amud_b_timestamp`, `amud_b_micro_title` into `01_segmentation.json`
- Runs with `force=True` so it always re-detects (the segmentation may have been repaired)

### Section headers are deliberately `display_title`, not `title` — and why

**Read this before "fixing" short or truncated `##`/`###` headers.** They are short on purpose.

Each macro/micro segment in `01_segmentation.json` carries two labels from pass 1:

| Field | Length | Used for |
|---|---|---|
| `title` | unlimited | full descriptive title (pass 1 output; largely unused downstream) |
| `display_title` | ≤25 chars | **navigation pill in the app AND the `##`/`###` header in the essay** |

The essay header and the nav pill must be the *same string* so a user tapping a pill lands
on a heading they recognise. That correspondence is enforced **after pass 2**, not by it:

| Script | What it does |
|---|---|
| `apply_display_titles.py` | Overwrites `##`/`###` headings in `02_rewrite.md` and `03_final.md` with `display_title` values, **matched by position**. This is why 2,356 of 2,359 dafim have short headers. |
| `sync_md_headers.py` | Propagates `display_title` *renames* into the `.md` files by targeted search-and-replace (safer than positional matching when the segmentation was re-run after the `.md` was generated) |
| `check_segmentation.py --fix` | Repairs duplicate/near-duplicate `display_title`s in the JSON (appends " (II)", " (III)") |
| `fix_h2_mismatch.py` | Demotes excess `##` headings to `###` when a daf has more `##` than macro segments |

`rewrite_prompt()` also tells pass 2 to use `display_title` directly, so the essay is right
the first time; `apply_display_titles.py` remains the corpus-wide normaliser. **The prompt
previously referenced a `heading_title` field that exists in 0 of 2,359 segmentations** —
pass 2 then guessed between `title` and `display_title`, which is harmless only because
`apply_display_titles.py` overwrites the result. Fixed to name the real field.

**Known open defect — mid-word truncation.** `pipeline.py`'s `_truncate_display_title()`
hard-cuts anything over 25 chars at character 24 and appends "…", producing headers like
`Arevim: Concept & Obliga…`. As of 2026-07-29 this affects **2,131 of 98,885 display_titles
(2.2%) across 752 dafim** (worst: `avodah_zarah_36` 26, `sotah_3` 24, `bekhorot_22` 20).
The fix is to regenerate a clean ≤25-char label from the segment's full `title` rather than
chopping — not to lengthen the headers, which would break pill↔header correspondence.

**Gotcha:** re-running pass 2 on a daf *after* `apply_display_titles.py` has run reverts
that daf to whatever pass 2 wrote, silently breaking the correspondence. Re-run
`apply_display_titles.py` for any daf whose `02_rewrite.md` is regenerated.

### Pass 3 prompt reliability — two known failure modes, both fixed

Pass 3 juggles several sub-tasks in one call (insert blockquotes, preserve every `##`/`###` heading verbatim, strip HTML comments, preserve Sefaria's own `**bold**` markup, and produce nothing but the final document). Two silent-failure modes were found and fixed via `prompts.py`:

1. **Reasoning-preamble leak.** The prompt walks the model through 4 internal "STEP" labels (Alignment, Insertion, Comment Removal, Verification) as a private reasoning scaffold — but nothing told the model these labels and any narration around them shouldn't appear in the actual response. On some dafs the model echoed its own step-by-step analysis (`# STEP 1: ALIGNMENT`, "I will now insert Sefaria blockquotes...", etc.) as literal leading text in `03_final.md` — the "Claude talking to itself" artifact. Found live on 12 already-processed dafs (not just the one reported), 8 of them already uploaded to production Supabase. **Fix:** the prompt now states up front and again right before the essay input that the response must contain nothing but the final document, starting directly with its own first heading — no step labels, no narration.

2. **Bold-markup drop.** Sefaria's source text (`sefaria.md`) already carries `**bold**` markup distinguishing literal Talmudic words (bold) from Sefaria's own interpolated Rashi-style clarifications (plain) — this is what drives the amber highlighting in Shiur mode (`ShiurTextView.swift`'s `translationAttributedString`). The old prompt phrased this as "translation... with **bold** for Talmudic source text," which invited the model to *re-derive* the bolding rather than copy it verbatim, and it sometimes dropped it entirely while transcribing. Found on ~250 of 2,362 processed dafs (54 with zero bold anywhere in the daf). Text mode was unaffected because it renders Sefaria's translation live from the API, not from `03_final.md`. **Fix:** the prompt now explicitly instructs verbatim character-for-character preservation of the `**` markers from the source Sefaria segment.

Both fixes were verified on random samples to not regress the other (a random 18-daf sample, not pre-selected for known defects, came back 18/18 genuinely defect-free on both headings and bold markup after the fix — the 2 flags the audit script raised on that sample were both confirmed false positives of the pattern below).

### check_anchor_section_mismatch.py — free local pass-3 audit, wired into the pipeline

Runs automatically after pass 3 for every processed daf (`pipeline.py`, gated on `_should_run(3)`, after the amud-B-detection loop) — purely local text comparison, no API cost, logs a `WARNING` with flag count for anything suspicious or an `INFO` "clean" line otherwise. Can also be run standalone: `python check_anchor_section_mismatch.py [output/some_daf ...]` (defaults to the whole corpus).

**Rewritten (2026-07-22) to check actual content instead of structural presence.** The original version compared *structure* only — does this section have an HTML-comment anchor in `025_cleanup.md`, does it have a blockquote in `03_final.md`. That heuristic had two well-documented false-positive modes, both arising because it can't tell "several sections legitimately share one blockquote" or "one long passage legitimately splits across many headers with no anchor of their own" (both correct, prompt-instructed behavior) apart from a real bug. On the Hullin batch this produced 10-30 flags per daf on the large majority of dafs — noise, not signal. Replaced with real text-matching against the actual Sefaria source, reusing `find_sefaria_indices.py`'s parsing/matching (`parse_sefaria_items`, `match_hebrew`, `strip_nikud`). Result on the same Hullin batch: 113 dafs checked, 41 flagged, 58 total flags — the large majority of remaining noise is now concentrated in one still-imperfect category (see below) rather than spread across nearly every daf.

Checks:
- **Content fidelity** (`check_content_fidelity`) — every blockquote's Hebrew/Aramaic text is matched against a combined, ordered pool built from `sefaria_prev.md` + `sefaria.md` + `sefaria_next.md`:
  - `FABRICATED` — blockquote text not found anywhere in the source pool. No known false-positive mode.
  - `DUPLICATE` — two blockquotes share a long *contiguous* run of text (measured via `difflib.SequenceMatcher.find_longest_match`, as a fraction of the shorter blockquote's length — **not** a simple prefix/suffix or aggregate-similarity check, both of which false-positived on Talmudic text's formulaic parallel clauses, e.g. "three log of water minus a kortov, into which fell a kortov of *wine*..." vs "...of *milk*..." shares a long template but is a genuinely different ruling). Caught a real bug this way: Hullin 126 quotes the exact same passage verbatim under two different headers ("Daf & Opening" and "Bed Ropes & Lattice") — not yet fixed as of this writing.
  - `OUT OF ORDER` — a blockquote matches an earlier position in the source pool than the previous blockquote did. **Residual false-positive mode**: the Gemara itself sometimes makes a deliberate backward cross-reference to an earlier Mishna (confirmed case: Sefaria's own translation says "the mishna stated (89b)" for text discussing something ~80 daf-segments earlier) — a faithful shiur legitimately follows that same non-linear structure, and this check can't distinguish that from a genuine reordering bug using text position alone. This is the majority of remaining flags (43 of 58 in the Hullin batch) — spot-check the source Sefaria text around the flagged passage before concluding it's a real defect.
- **Heading structure** — heading text + order comparison against `025_cleanup.md` (or `02_rewrite.md` for older, pre-pass-2.5 dafs). Catches dropped/merged/reordered headings. No known false-positive mode.
- **Missing bold markup** — flags any blockquote whose Translation line has zero `**` spans. No known false-positive mode.

Only `OUT OF ORDER` still needs a skeptical read; the other four flag types (`FABRICATED`, `DUPLICATE`, header structure, bold markup) can be trusted directly.

### Approach B — Sefaria-first assembly, replacing passes 2.5 and 3 (prototype, 2026-07-29)

**Status: candidate is `prototype_text_first_v9.py`, under human review. Not yet wired into
`pipeline.py`. Nothing uploaded.**

**The problem it solves.** Pass 3 asks an LLM to reproduce the whole essay while inserting
Sefaria blockquotes. LLMs are unreliable at lossless reproduction under volume, so text
silently vanishes: measured across the 200 dafim that have all three files, **24 (12%) lose
entire `##`/`###` sections between pass 2 and pass 3** (pass 2.5 loses none — pass 3 is
where it happens). On a 5-daf sample pass 3 carried only **55% of the daf's Sefaria
segments**; the same dafim assembled by B carried **77%**, with commentary retention at
100% versus A's 99%.

**The inversion.** Instead of inserting Sefaria text into the essay, make the Sefaria text
the backbone and splice the essay's sections into it. The Gemara is then copied verbatim by
Python string slicing and *cannot* be dropped or fabricated. Both invariants are asserted
numerically before any file is written:
  - every essay section emitted exactly once, in document order
  - every in-span Sefaria segment emitted exactly once, in text order

**Why it costs nothing.** Placement needs no LLM because three sequences are already
time-indexed: the SRT carries timestamps, pass 1 timestamps every essay section, and the
SRT itself contains the Hebrew the lecturer reads aloud — so "when was segment N recited"
is local text matching, not comprehension. A full corpus run is ~5 minutes and $0. Pass 2
(Sonnet) still runs; **2.5 and 3 disappear entirely** (2.5 exists only to plant HTML-comment
anchors for 3, and only 201 of 2,363 dafim ever had it).

**Pass 2's drops mostly stop mattering.** Of 24 confirmed pass-2 drops examined, **23 (96%)
are Gemara recitation that B restores verbatim from Sefaria**. Only dropped *analysis* stays
lost. `check_pass2_coverage.py` remains the detector for that residue — it is the one piece
of the old repair machinery still worth keeping (`fix_pass2_gaps.py` is superseded).

**Version lineage — each step came from a specific reported defect. Do not "simplify" these
away; every one is a fix for something a reader actually hit:**

| Version | Fix |
|---|---|
| v3 | Pool `sefaria_prev`/`sefaria.md`/`sefaria_next` into one index space — a shiur routinely runs past its own daf (Sanhedrin 6b continues into 7a; 10 of its 11 "missing" passages were there). Replace greedy forward matching with best-match-per-segment + longest chronologically-consistent run — one bad early guess had truncated 82% of bekhorot_10 |
| v4 | Emit `heading -> Gemara -> commentary`, not `Gemara -> heading -> commentary`. Also fixes the downstream parser contract, since `upload_to_supabase.py` expects the blockquote right after the heading |
| v5 | Assign segments to sections by monotonic DP over content agreement, replacing timestamp windows — pass 1's micro timestamps are approximate topic markers (two adjacent ones 8 seconds apart covering minutes of material) |
| v6 | Never split a block mid-sentence; prefer starting a block at Sefaria's own `§` topic marker |
| v7/v8 | Lateness penalty (place a passage where its discussion *starts*). **Rejected** — fixed Berakhot 31b's header-traversal problem but pulled unrelated Gemara into Gittin 18b's opening and stripped its tail |
| v9 | v6 + the colon fix. |
| **v10** | **v9 + three fixes from human review of Bava Batra 174/153/103. The candidate.** See "v10 fixes" below. |

**Two calibration decisions, both from human review:**
- **v9 over v8.** Reviewer rated v6 "almost perfect" on halakhic Gittin 18b and 90-95% on
  aggadic Berakhot 31b with "not so noticeable" misses. v7's traversal fix was a bonus on
  aggada that cost real damage on halakha. Aggadic dafim carry little lecture content
  anyway, so v9 is the right trade.
- **No auto-selector exists.** Four separate metrics all ranked Gittin-v6 *worse* than
  Berakhot-v6 — the opposite of the reviewer's judgment. Content-overlap scores do not track
  reading experience. Do not build a per-daf v6/v8 switch without many more labelled
  examples.

**v10 fixes (2026-07-29/30), each calibrated against a corpus sample before shipping — do
not re-tune these thresholds without recalibrating the same way:**

- **Guarded search, `guarded_consistent_run()`.** `longest_consistent_run()`'s LIS only
  enforces non-decreasing time; nothing stops one isolated, marginal-score match at a much
  later INDEX from becoming `span_end`/`span_start` and dragging every unrecited segment
  between it and the true boundary into the essay (assembly emits the full span,
  matched or not). A transition jumping more than `JUMP_GAP=3` indices without clearing
  `HIGH_CONFIDENCE=0.85` is now unreachable in the search itself, not filtered from its
  output after the fact — the distinction matters: a post-hoc filter tried first and lost
  Bava Batra 103's own mishna text as collateral damage, because it could only delete from
  whichever chain the plain LIS's tie-break happened to pick, not recover the one it
  discarded. Fixed: BB174's 22-segment drift into the next daf's mishna; BB153's
  three-way identical-timestamp tie (physically impossible — one lecturer can't recite
  three passages simultaneously). Symmetric: also trims spurious opening matches into the
  *previous* daf (found on Yevamot 33, Zevachim 29 — unreviewed, flag if you get to them).
- **Singleton rescue, `rescue_homeless_singletons()`.** A section whose entire block is
  one segment scoring both LOW (`LOW_SCORE_FLOOR=0.45`) and AMBIGUOUS
  (`LOW_MARGIN_FLOOR=0.01` ahead of the runner-up) merges onto whichever section already
  owns the segment before it, rather than sitting under whatever heading won a
  near-coin-flip. Either signal alone is common even on CORRECT placements (11-26% of all
  singleton sections in a 180-daf sample) — neighboring sections in a continuous sugya
  share vocabulary — so only their conjunction (~2.6%) is used. Fixed: BB174's Rabban
  Shimon ben Gamliel aside, previously stranded under "Level 5" though the essay never
  discusses it there; now correctly lands as a coda to the Mishna material it actually
  glosses.
- **Head extension, `extend_head_to_confident_neighbor()`.** `span_start` pulls back by
  one segment if excluded only because it was paraphrased in English rather than recited
  (scores just under `DEFAULT_THRESHOLD`), provided the CURRENT opening is itself
  near-certain (`HEAD_ANCHOR_CONFIDENCE=0.90`) and the excluded neighbor still clears
  `HEAD_NEIGHBOR_FLOOR=0.40` on its own. Fixed: BB103 opened mid-sentence at "*ein
  nimdadin imah*" because "*tnan hatam: hamakdish sadeihu...*" scored 0.41 (explained in
  English, not recited) one segment before a 1.00 match. **Deliberately head-only** — a
  180-daf sample found tail candidates (`span_end+1`) at 2-3x the head rate with no
  signal yet to distinguish a real recitation from an echo of the fabricated-tail problem
  the guarded search exists to reject. Do not add the symmetric tail rule without that
  signal; it risks re-opening exactly what the guard fixed.

Full corpus diagnose (`--all --diagnose`, ~2:30, no files written) confirmed 0 completeness
assertion failures across all 2,343 processable dafim after each of the three fixes above.

**Tried and rejected: "section opening sentence" bonus (2026-07-30).** Motivated by a BB174
case where a section opens with Gemara that actually belongs elsewhere ("no strong home,"
distinct from the singleton-rescue case above — this was a *confident* but wrong opening
match, not a weak/ambiguous one). Built a DP bonus rewarding a section's own opening
sentence for landing at the start of its block, calibrated on a corpus sample (restricting to
nearby misattachment, `|owner - section| <= 2`, to avoid the same long-range false-positive
trap v1 hit — see v1's entry above). Tested against 7 confirmed nearby-misattachment cases:
fixed only 1/7 (shabbat_61). Failed on its own motivating BB174 case (the essay's opening uses
transliterated Hebrew, e.g. "the *ibayu lehu*," while Sefaria's English translation uses
different words — zero word overlap, a blind spot no bonus tuning fixes) and was blocked
outright on sukkah_10 by the pre-existing `is_continuation` hard constraint (the candidate
segment has no terminal punctuation, so it's categorically barred from starting any block).

**Tried and rejected: transliteration matching + IDF word-rarity reweighting (2026-07-31).**
Motivated by BB84, where two Gemara blocks *confidently* open the wrong section (not a
near-tie, not weak/ambiguous — same "confident wrong opening" class as the case above, found
independently): `content_words_en()` overlap rewards generic recurring domain vocabulary
(buyer/seller/sale) over the section that actually discusses the quote, because that
section's own prose paraphrases it in different English words than Sefaria's translation.
Built two candidate signals:
- **Transliteration skeleton match** — compare the essay's own italicized Aramaic/Hebrew
  transliteration against each candidate segment's actual Hebrew (nikud-aware consonant
  skeleton, `SequenceMatcher` edit-distance ratio, essay-local stopwording for terms
  recurring across >2 sections of the same essay). This one **works** as a signal — cleanly
  separates the correct section from the wrong one on BB84's two confirmed cases (e.g. 0.82
  vs 0.68), and correctly stays neutral on BB174's `ibayu lehu` case (a genuine near-tie
  even under this signal, consistent with rejecting a fix there above).
- **IDF-weighted content overlap** (down-weight English words that recur across many of the
  essay's own sections) — tested alone, in isolation, across several thresholds: never
  recovers BB84's two confirmed cases. The two sections' prose just uses different English
  words for the same content; there's no rare-vs-common signal to rescue, because there's
  barely any shared vocabulary at all. Not a substitute for the transliteration signal —
  a different, weaker one that doesn't cover this failure mode.

**Both were rejected regardless**, because wiring either into `align_constrained`'s DP —
even gated to block-opening positions only, even behind a hard absolute-score floor —
destabilized dense, argumentative dafim (bava_metzia_11, niddah_60, berakhot_31b,
zevachim_29: 84%+ of section boundaries shifted) while barely moving clean narrative ones.
Root cause: the DP assigns one contiguous, *monotonic* block per section across the whole
span, so a single new signal anywhere can pull the globally-optimal partition everywhere
else, and dafim whose base content-word signal is already thin/ambiguous throughout are the
most exposed. Verified concretely on BB84 itself (the motivating daf): the gated version
fixed the 2 target cases but also broke a previously-correct placement (segments 15–18,
the wine/vinegar mishna text, pulled from "Consumer Preference" — where the essay literally
quotes that passage — into "Rabbi vs Rabbanan," which doesn't quote it at all).

Also surfaced, independent of the above and worth remembering on its own: `content_words_en()`
filters any word of length ≤3, which silently drops short-but-meaningful English words like
"red" and "sun" from every content-overlap comparison in the corpus, not just this case.

**Conclusion:** "confident wrong opening" (this case and the BB174 one above) is accepted as
inherent imprecision of word-overlap-based section assignment without semantic
comprehension — not fixed by v10, not scheduled for further work absent a new idea.
Reverted in full — constants, `section_opening_words()`, and the DP wiring — rather than
ship a fix with a 1/7 success rate. If revisited, the real blocker is scoring by English-word
overlap when the essay quotes Hebrew/transliteration directly — see the still-open "confident
wrong opening" problem this was meant to solve, and the transliteration-vs-Hebrew idea under
consideration as of 2026-07-31 (BB84 review).

**Two subtle bugs worth remembering:**
- **`:` is not a sentence terminator in Talmudic text** — it introduces quoted speech
  ("*amar leih:*" then the reply). Treating it as terminal split quotations from their
  speakers. 1.1% of segments.
- **`WINDOW_ENTRIES` was 40, spanning a median of 2.0 minutes.** Two minutes of the lecturer
  *reviewing* a sugya accumulates enough of its shared Hebrew vocabulary to "cover" segments
  never recited. On Bava Batra 174b, whose opening recaps the previous daf, five separate
  segments matched inside one minute (two at a perfect 1.00), putting six unrelated passages
  ahead of the lecturer's first words. Now 20 (~1 minute), which requires the tight burst
  that real recitation produces.

#### What must be re-pointed when B replaces pass 3 — DO NOT SKIP

Two post-pass-3 steps read `03_final.md` and **skip outright if it is missing**
(`find_amud_b.py:134`, `find_sefaria_indices.py:143`). They write the fields that drive the
amud A/B marker and the Text-view pill navigation, and both apps decode them
(`ShiurClient.swift:93-96`, `ShiurClient.kt`). Dropping pass 3 without re-pointing these
silently removes both features:

| Script | Writes | Feature it powers |
|---|---|---|
| `find_amud_b.py` | `amud_b_segment_index`, `amud_b_timestamp`, `amud_b_micro_title` | the A/B marker in Shiur mode |
| `find_sefaria_indices.py` | `sefaria_index` per macro, `amud_b_sefaria_index` | Text-view segment pills + Shiur↔Text position sync |

**Verified 2026-07-29: both run correctly against B's output with no code change** — only
the input filename differs. This works because v4 made B emit `heading -> blockquote`, the
same shape these parsers expect. Tested on gittin_18, hullin_88, bava_batra_174: all `OK`.

**`amud_b_sefaria_index` is unchanged** by the switch (16/10/15 under both) — it derives
from `sefaria.md`'s own amud-A count, not from the essay. **`amud_b_segment_index` does
shift** on some dafim (hullin_88: 4 → 6, gittin_18: 6 → 5) because it names the essay
*section* containing the boundary, and B places blockquotes differently. Expected, not a
regression — but spot-check the A/B marker on a familiar daf after the switch.

Full wiring checklist: (1) `find_amud_b.py` input, (2) `find_sefaria_indices.py` input,
(3) `upload_to_supabase.py`'s `final` source, (4) `pipeline.py` calls B instead of 2.5 + 3.

#### Corpus-wide run order when B goes live — strict sequence

No API cost at any step: everything below reads existing `02_rewrite.md` output.

| # | Step | Why it sits here |
|---|---|---|
| 0 | `apply_display_titles.py --rewrite-only --only daf-processor/title_pass_aligned.txt` | **Must precede v10.** v10 copies `02_rewrite.md` headings verbatim, so a stale `…` heading gets baked into the final |
| 1 | Back up `03_final.md` corpus-wide (`.bak_pass3`) | Step 3 overwrites 2,362 files |
| 2 | `prototype_text_first_v10.py --all` (~2:30) | Watch for `COMPLETENESS ASSERTION FAILED`; confirmed 0 across the full corpus as of 2026-07-30 |
| 3 | Promote `03_text_first_prototype_v10.md` → `03_final.md` | v10's filename is read by nothing downstream |
| 4 | `find_sefaria_indices.py` | order-independent of step 5 |
| 5 | `find_amud_b.py` | order-independent of step 4 |
| 6 | `upload_to_supabase.py` | |

The easy mistake is running v10 first because it looks like step 1. It is step 2, and getting
that wrong means redoing the whole corpus. (v9 is superseded — see "v10 fixes" above — do not
run v9 corpus-wide.)

**Exception: three dafim need pass 1 + pass 2 rerun FIRST, not just the v10 pass above.**
The corpus-wide steps above only touch `02_rewrite.md` onward — they cannot fix a source SRT
problem, since passes 1 and 2 already ran on the bad transcript. Before or separately from the
corpus-wide run:

| Daf | SRT problem | Status |
|---|---|---|
| Menachot 79 | 0 Hebrew characters — see "Menachot 79" section below | Author re-transcribing audio |
| Bava Batra 153 | Fabricated tail after the real ending ("let's go on to daf 154 amud bet...") | **Patched 2026-08-07** — SRT already fixed by the author; fabricated `## Found Document` macro section (heading + 3 sub-headings + prose) manually deleted from `02_rewrite.md` and `02_rewrite_wall_patched.md` in place of a full pass 1+2 rerun. Clean removal, no orphaned headings. Cleared for the normal corpus-wide v10 pass. |
| Bava Batra 174 | Same pattern — fabricated `והלכתא`/next-mishna tail | **Patched 2026-08-07** — same manual fix: fabricated `### Final Halakha & Shtar` section deleted from both essay files. Clean removal, no orphaned headings. Cleared for the normal corpus-wide v10 pass. |

Once each daf's SRT is fixed, that daf needs pass 1 (segmentation) + pass 2 (rewrite) rerun —
**both call the Anthropic API, requiring explicit authorization per the standing rule above**
(state which dafim/passes and the API call count before running) — followed by v10 on that
daf specifically. Don't fold these three into the corpus-wide v10 pass until their SRTs are
fixed; v10 already contains guards against exactly this failure mode (the guarded search
correctly excludes BB153/174's existing corrupted tails today), but starting from a corrected
SRT should also fix the underlying pass 1/2 content rather than just papering over it at the
matching stage.

BB153 and BB174 took a manual-patch shortcut instead of the full pass 1+2 rerun (same
philosophy as the Hullin 88 fix): since the downstream pipeline reads its section list from
`02_rewrite.md`'s own headings rather than asserting against `01_segmentation.json`, a clean
whole-section deletion is functionally equivalent to a rerun for everything that matters —
the only residual is stale, functionally-inert entries for the deleted titles left behind in
each daf's `01_segmentation.json`. Only Menachot 79 still needs the full SRT-fix +
pass 1+2 rerun before it can join the corpus-wide pass.

#### Post-run manual check: prev-daf-boundary drops (Hullin 88 class, found 2026-08-06)

`best_match_times`/`guarded_consistent_run` can silently drop a shiur's own opening when it
genuinely spans into the prior daf's amud b: prev-daf items scoring just under
`DEFAULT_THRESHOLD` (0.5) never enter the matched chain and vanish from v10's output, even
though pass 2's prose already covers them (it doesn't depend on v10's matching). Confirmed on
Hullin 88 — manually fixed in its `03_text_first_prototype_v10*.md` already — and, via a
corpus-wide dry-run scan (no API cost), 43 more dafim that would hit the identical pattern
once actually run through v10.

A structural fix (multi-step head-extension into `sefaria_prev.md`, gated on anchor confidence
+ time-consistency) was built and safety-tested 2026-08-06, then **rejected as a bad
cost/benefit and reverted** (not shipped, not in the current `prototype_text_first_v10.py`):
it only cleanly rescues 3 of these 44 dafim (Hullin 88, Pesachim 47, Shabbat 11), and a more
permissive version tested to reach further helped only ~12 more total while reintroducing the
same category of same-daf scope creep already caught and rejected once during that same
investigation. See git history on `prototype_text_first_v10.py` around that date if
reconsidering — the diff and reasoning (including two real bugs found and fixed in the
process, one of which is a latent same-daf timing bug in the *already-shipped* single-step
mechanism, `extend_head_to_confident_neighbor`, that was never actually fixed since the whole
feature was reverted) are fully documented there.

**Hand-patches to derived v10/wallpatched files do not survive pipeline reruns — this bit us
on Hullin 88 itself, 2026-08-07.** Hullin 88 was hand-patched (restored the missing opening
blockquote directly into `03_text_first_prototype_v10_wallpatched.md`) around 2026-08-02.
On 2026-08-06 the neighbor-aware wall-of-text fix (see below) was re-run on the 12-daf test
batch, which regenerates `02_rewrite_wall_patched.md` and then re-runs v10 assembly on it —
silently overwriting Hullin 88's hand-patched file and erasing the restored blockquote, with
no warning. It stayed missing through every subsequent rerun that touched that daf (the
`apply_moves.py` fix, the rescue-starved-headings pass) since nothing re-checks for it.
**Any rerun of `fix_wall_of_text.py`, `prototype_text_first_v10.py`, `apply_moves.py`, or
`relocate_run_all.py` on a daf will silently destroy a hand-patch previously applied to that
daf's derived output** — these scripts have no awareness that the file they're about to
overwrite contains a manual fix, and there is no diff/warning step. **Consequence: this check
must be the very last content-touching step for each daf, run only after every other pipeline
step has finished and nothing further will regenerate that daf's `03_text_first_prototype_v10*.md`
— never mid-batch, and re-verify/reapply after any later rerun that touches the same daf for
an unrelated reason** (as just happened here).

**Action once the full corpus-wide v10 run (step 2 above) completes**: manually check all 44
dafim's (43 below + Hullin 88, re-added since its earlier fix was lost) new v10 output for a
dropped opening (compare against the old `03_final.md`'s content or the SRT directly) and
hand-patch — restore the missing blockquote(s) at the correct position from the pre-v10 text —
**as the last step before promoting that daf to `03_final.md`/uploading**, per the fragility
note above. Re-running `find_amud_b.py --dry-run --force` and checking `shiur_starts_on_prev`
directly (see its 2026-08-06 investigation notes on why the stored `shiur_start_amud` field
itself undercounts ~4x) is a good starting point for re-deriving this list against the actual
post-run output rather than trusting this pre-run snapshot as exhaustive — it only checked a
5-item window per daf.

The 43 (plus Hullin 88, whose fix must be redone — see above):
bava_batra_172, bava_batra_88, bava_kamma_56, bava_metzia_18, bava_metzia_3, bava_metzia_63,
bava_metzia_7, bekhorot_51, hullin_135, hullin_39, hullin_47, hullin_73, kiddushin_28,
meilah_8, moed_katan_24, nazir_52, nazir_8, nedarim_8, nedarim_90, niddah_41, pesachim_110,
pesachim_47, pesachim_68, pesachim_89, rosh_hashanah_6, sanhedrin_67, sanhedrin_85, shabbat_11,
shekalim_14, sotah_16, sukkah_31, sukkah_51, yoma_3, yoma_59, zevachim_110, zevachim_18,
zevachim_20, zevachim_34, zevachim_45, zevachim_48, zevachim_77, zevachim_82, zevachim_83

A further ~213 dafim have a milder version of the same pattern (the matched chain already
reaches into `sefaria_prev.md` on its own, but with a smaller 1-2 item gap alongside) — lower
priority, not enumerated here; re-derive via the same near-miss scan if pursuing further.

#### Wall-patch placement drift (Gittin 18 class, investigated 2026-08-06 — no fix, closed)

`fix_wall_of_text.py`'s explanatory prose insertions can shift `align_constrained`'s placement
DP for OTHER, unrelated nearby items — not just the section being patched. Mechanism: the DP
scores placement mainly by word-overlap between an item and each candidate heading's own prose
(3:1 over timing); a prose insertion written to explain one topic by contrast with another (e.g.
"For Rav... For Shmuel, the reverse is true...") can pull in vocabulary from the topic it's
contrasting against, making that heading look like a false match for content that actually
belongs elsewhere. Confirmed on Gittin 18 (original report) and independently on Bava Batra 153
(Rav's own ruling pulled under a "Shmuel Position" heading whose new prose happened to restate
Rav's view for contrast).

`scan_wallpatch_placement_drift.py` (flag-only, zero API cost, kept in the repo) diffs
`align_constrained`'s plain-vs-wall-patched item→heading assignment. Run across the 12 dafim
with both variants: 29 placement changes total. Manually spot-checked 9 of those clusters — 5
were genuine improvements (the patch's new prose was a *better* match), 2 were confirmed
regressions of the above kind (Gittin 18, Bava Batra 153), 1 was a false alarm already corrected
downstream by `relocate_check.py`, 1 was ambiguous.

**Decision: not worth fixing.** On direct user review, the confirmed Bava Batra 153 regression
was "almost imperceptible from a user perspective." Given that and the small sample size, this
was closed without a structural fix or a shipped detector — `relocate_check.py`'s existing
quote-placement review already covers some of this class incidentally (it caught Gittin 18,
though only after a manual placement fix, so it's not confirmed to catch this class unaided).
Revisit only if a future review surfaces a case where the drift is actually user-visible; the
diagnostic script is already there to quantify it again on a fresh sample if needed.

#### Missing-preceding-heading-candidate class (architectural gap) — tracked instances, revisit for a targeted fix

**Running tracker, per user request 2026-08-07** — every confirmed case of the shared root
cause below, kept in one place so a future targeted-fix attempt has the full evidence base
instead of re-deriving it per daf. Do not close/delete this section when a new instance is
found; add a row.

| Daf | Heading / content | Never-offered heading | Disposition |
|---|---|---|---|
| Bava Metzia 11 | "Tosafot Question" (6-item run: Ravina's answer, a challenge, Rav Samma's answer, second *mai beinaihu*) | "Resolving Mai Beinaihu" (immediately preceding, emptied by round 1) | **Fixed** 2026-08-07 — caught by the starved-heading rescue (this instance happened to also be starved; see below) |
| Bava Batra 174 | "Rav Huna: Tzrari Issue" run | its immediately-preceding heading (emptied by round 1) | **Fixed** 2026-08-07 — also caught by the starved-heading rescue |
| Hullin 88 | אמר רב מרי quote, single-block run under "Rashi & Tosafot" | "Klal Tzarich l'Prat" (immediately preceding, NOT starved — keeps its own 4 quotes) | **Left as-is** — investigated, narrow "abutting" gate tried and rejected (89 false-positive matches across 12 dafim, see below), closed same disposition as Berakhot 31b |
| Sotah 16 | Rav Pappa's "supersedes and adds" quote, item 1 of a 4-item run under "Rabbi Akiva Hermeneutics" | "Shaving Metzora Adds" (immediately preceding, NOT starved — keeps its own 2 quotes) | **Fixed** 2026-08-07 — hand-patched split after manual content verification (Rav Pappa's quote is paraphrased almost verbatim in that heading's own prose); items 2-4 (Rav Ashi's own continuous statement) correctly stay at "Rabbi Akiva Hermeneutics" |

The first two rows are the "starved heading" sub-case, mechanically fixable because the
preceding heading's quote-count genuinely drops to zero — that's what `relocate_rescue_starved.py`
detects and fixes automatically, corpus-wide, no manual step needed. **The Hullin 88 and
Sotah 16 rows are the harder sub-case**: the preceding heading is never emptied (it keeps its
own quotes), so there's no zero-quotes signal to gate on — each one so far has needed a human
to read both headings' prose against the quote's actual content and judge it directly. Two of
these harder cases have now been found by manual review in just 18 dafim (Hullin 88, Sotah
16) — both hand-patchable once found, but with no cheap automated way to *find* them short of
reading every run's placement, which is what the 12+6-daf manual review batches were already
doing. Worth another look at a targeted fix once a few more instances accumulate, since two
data points confirmed both directions (Hullin 88: left as-is / Sotah 16: fixed) rather than
one clean story — see the abandoned "abutting" gate below for what's already been ruled out.

Same root architectural cause as the starved-heading fix (`build_windows()`'s static
per-window candidate list never offers a run its own immediately-preceding run's heading —
see relocate_rescue_starved.py's docstring). **Hullin 88** was the first non-starved instance
found: its אמר רב מרי quote (single-block run) sits directly under `### Rashi & Tosafot` with
zero prose before it, yet its content is the concluding answer to a challenge raised in the
*preceding* heading's ("Klal Tzarich l'Prat") own prose. relocate scored "Rashi & Tosafot" as
high-confidence correct — genuinely, since that heading's prose does discuss this quote — but
was structurally never offered "Klal Tzarich l'Prat" as an alternative to weigh it against.

**Investigated fix, rejected before spending any API budget on it.** The natural narrow gate
— "offer the previous run's heading as an extra candidate whenever the current run is a
single quote block landing immediately after its own heading, with no prose in between" —
was checked with a static (no-API) scan across the same 12-daf batch first. Result: **89
matches across 12 dafim**, not the handful expected. A single quote opening a heading with no
lead-in prose turns out to be the *normal* shape for a large fraction of sections in this
pipeline (a heading states its defining quote, then explains it) — not a rare tell specific to
the Hullin 88 case. Applied as literally scoped, this gate would have re-litigated nearly every
section boundary in the essay against its predecessor, i.e. it collapses into the general
"always offer neighboring headings" expansion already rejected once during the BM11
investigation for the same reason (unpredictable ripple effects, no longer a bounded search).
**Abandoned without running the dry run** — no fix shipped, `relocate_rescue_abutting.py` was
written, statically scanned, and then deleted rather than left as dead code. Hullin 88's Rav
Mari placement is left as-is, same disposition as Berakhot 31b's "Judging favorably" case:
known, understood, not fixed.

If revisited, the real blocker is the same one noted in the starved-heading section: telling
this case apart from the other 88 requires actually reading whether the *preceding* heading's
prose leaves a question open, which is exactly the judgment call an LLM check would need to
make per-candidate anyway — there's no cheap structural signal left to gate on short of that.

#### Wall-patch duplicate-content pileup (Bava Batra 84 class, fixed 2026-08-07)

A more severe variant of the drift above: `fix_wall_of_text.py` flags/patches sections by
raw-transcript TIME WINDOW, not topic. If the lecturer verbally previews an upcoming point
while still inside an earlier heading's time window, Stage A correctly says that content is
"missing" from that section's prose, and Stage B faithfully writes it in — duplicating
material a LATER heading already treats in full. On Bava Batra 84's "Resolution Vessels",
this duplicated paragraph made that heading's prose narrate the *entire* downstream arc,
so `relocate_check.py`'s split judge (correctly, given the corrupted prose) merged 5 quote
items under one heading — the exact pileup class `relocate_check.py` exists to prevent, just
caused by a corrupted essay rather than a placement-logic bug. The same signature (items
from multiple original headings pulled into one) was confirmed on 4 of the 12 test dafim,
worst on Bava Metzia 11 (9-item merge).

**Fix shipped:** `fix_wall_of_text.py`'s Stage A and Stage B prompts now receive the
previous/next section's prose as context, with an explicit rule not to flag or duplicate
content a neighboring section already covers in full — at most a brief one-clause
forward/backward reference. Re-run on the 12 test dafim: BB 84's and BM 11's pileups are
gone (BB 84 now cleanly splits 2/3 across the right two headings); the fix reproduces the
same placement `relocate_check.py` already made on the never-patched plain baseline for the
one adjacent-heading judgment call left in BB 84, so it isn't inventing new behavior. One
side effect: Niddah 60's marker-gated 3-way split (see above) no longer fires on the same
window because the cleaner prose lets ordinary placement get it right without the special
case — verified the resulting output is still correct, just reached via a different path.
Promoted to the canonical `02_rewrite_wall_patched.md` / `03_text_first_prototype_v10_wallpatched.md`
for all 12 test dafim; will apply automatically to the corpus-wide run.

#### `apply_moves.py` inserted relocated content at the WRONG position (found+fixed 2026-08-07)

Found while re-reviewing Bava Batra 174 after the fix above: under "Amoraim Debate: Labels",
Rav Chisda's and Rava's quotes appeared BEFORE the dilemma + Rabbi Yitzchak's resolution,
reversing their true order in the daf (the dilemma/resolution have a lower pool index — they
were the tail of "Rav Huna: Language Test", moved forward into this heading by a `split`).
Root cause: `move_subrun()` always spliced relocated content at the fixed END-of-heading
insert point, with no regard for where it belongs relative to that heading's own untouched
native content. This is not new to this session's work — it's been live since `split`
support was added — and it isn't cosmetic: it silently reorders which Gemara text a reader
sees first whenever a moved sub-run has a lower pool index than content already sitting at
its target heading, which is inherent to how splits work (the moved half is, by definition,
adjacent to the boundary with the neighboring heading).

**Fix shipped:** `apply()` now interleaves every insertion by original pool/block index
against the target heading's surviving native content, instead of always appending at the
end (see the docstring on `apply()` for the mechanism). Re-ran move application for all 12
test dafim: **every single one** changed output (confirmed via `git diff`), meaning this bug
was silently misordering content across the entire test batch, not just Bava Batra 174.
Verified no content was lost or duplicated anywhere: quote-block count in the final
relocated output matches the raw (pre-relocate) v10 file exactly, daf by daf. Given this
touched all 12 already-reviewed dafim (not just the ones patched by the wall-of-text fix
above), **the 4 previously-reviewed dafim (Nazir 59, Niddah 60, Hullin 88, Gittin 18) are
worth a fresh look**, superseding the earlier "no need to re-review" guidance, which
predates this fix.

#### Starved-heading rescue: `build_windows()` candidates are computed from a stale snapshot (found+fixed 2026-08-07)

Found while reviewing Bava Metzia 11's "Tosafot Question": 6 quote items (Ravina's answer,
a challenge, Rav Samma's competing answer, and the second *mai beinaihu* distinguishing
them) sat under "Tosafot Question" — an unrelated heading about a completely different
question — instead of "Resolving Mai Beinaihu", the heading immediately before it whose own
prose is precisely what these items answer.

Root cause, confirmed against the raw transcript and the relocate JSON directly:
`build_windows()`/`quote_runs()` compute every window's candidate list ONCE, upfront, from
the static v10 assembly, before any relocate verdict exists. "Resolving Mai Beinaihu"
originally owned exactly one quote-run (a single item restating the *chatzer*/*shlichus*
puzzle) — round 1 correctly relocated that lone item away to "Ein Shaliach Aveirah" (8
headings earlier, where the puzzle is first posed), which is a defensible call in isolation
but empties "Resolving Mai Beinaihu" of quotes entirely. The very next window (the 6-item
run) was never offered "Resolving Mai Beinaihu" as a candidate in the first place — by
construction, `build_windows()` never offers a run's own immediately-preceding heading,
since that heading owns the "previous run" that bounds the search — so it had nowhere to go
but the only other option, "Tosafot Question". Two compounding gaps: relocate judges each
quote-run in total isolation with no model of "this is the direct continuation of the
previous run's content", and `build_windows()`'s candidate snapshot never gets revisited in
light of round 1's own moves.

A broader fix (always offer a run's preceding heading, or merge pool-adjacent runs across a
heading boundary into one combined decision) was considered and explicitly rejected as too
large a blast-radius change for this stage — pool-adjacency across a heading boundary is the
*normal* case throughout the corpus, so either approach would reopen the search space
almost everywhere, not just here.

**Fix shipped — narrow and evidence-gated only:** a second relocate pass
(`relocate_rescue_starved.py`, wired into `relocate_run_all.py` via `apply_rescue_pass()`,
runs automatically as part of every relocate pass including the corpus-wide one). A heading
H counts as **starved** only if it natively owned at least one quote-run in the original v10
assembly AND ends up with zero quote blocks after round 1's confidence-gated moves are
applied — a heading that simply never had any quotes to begin with (e.g. BM11's "Two Reasons
Explained", which sits between "Ein Shaliach Aveirah" and "Mai Beinaihu" but was never a
`current_heading` for any run) does **not** qualify; there's no before/after transition to
detect. For each starved H, the one window whose own current heading is the very next h3
after H (no other h3 in between) gets a round-2 re-check with H added as an extra candidate;
round 2's verdict always wins over round 1's once it exists (same candidates plus one more,
so it's strictly better-informed).

Dry-run across the 12 test dafim: 19 starved-heading rescue opportunities found, only **2**
actually changed the verdict (Bava Metzia 11's "Tosafot Question" run and Bava Batra 174's
"Rav Huna: Tzrari Issue" run, both moving to the heading immediately before them where they
belong) — the other 17 confirmed the existing placement even with the new option on the
table, evidence the mechanism doesn't over-fire. Both changes reviewed directly by the user
and confirmed correct; applied to the canonical `bava_batra_174`/`bava_metzia_11`
`_wallpatched_split.json` and `_wallpatched_split_relocated.md`. Verified no content lost:
quote-block count in the final output matches the raw v10 file exactly for both.

**Known, explicitly out of scope:** this does not fully solve "keep one continuous Gemara
exchange together" — in the BM11 case, the single item that started the whole chain (the
*chatzer*/*shlichus* puzzle, relocated to "Ein Shaliach Aveirah") is still separated from its
own direct answer (the rescued 6-item run, now at "Resolving Mai Beinaihu") by one heading's
distance, just less badly than before. A more complete fix (evaluating pool-adjacent runs as
one combined decision, gated on the preceding run being suspiciously small) was scoped and
deliberately deferred — same blast-radius concern as above, not validated.

#### Pass 2 self-invents a "see above" placeholder for a duplicate heading (found 2026-08-07, corpus-wide scan done, not yet fixed)

Found reviewing the 6-daf pre-corpus validation batch: `avodah_zarah_17`'s `02_rewrite.md` has
"Proverbs Interpretation", "Physical Contact Rules", and "Leech's Daughters" each written out
in FULL, correctly, in their right structural position — and then a second time, much later
(right after "Elazar Durdaya", before "Crossroads Story"), as bare empty `## ` headings whose
only content is a self-invented placeholder line: `*(continued — see above)*`. That exact
phrase appears nowhere in any prompt in this codebase (checked) — the model invents it live.

**Confirmed origin: Pass 2 (the essay-rewrite pass) itself**, upstream of everything else —
present already in `025_cleanup.md` (pass 2.5's own output, which reads pass 2's output as
input), so wall-of-text/v10/relocate all just passed it through unchanged. Checked and ruled
out a chronological-ordering-confusion theory (segmentation's macro timestamps are in perfect
order, no inversion) using the actual segmentation data rather than assuming. The likely
(not fully certain) trigger: "Rabbi's Reflection", the section immediately before the
duplicate block, makes a genuine backward textual cross-reference ("the gemara connects the
bas kol's answer to the earlier question: what about Rav Padat's position...") — Pass 2 may
be trying to also mark that callback structurally by resurfacing the referenced heading, even
though it has no new content to add there. Doesn't fully explain the pattern on its own
("Woman's Confession" gets the same kind of callback in that same sentence and wasn't
duplicated) — likely compounded by ordinary long-generation drift on an 11-macro/40-micro daf.

**Corpus-wide scan (mechanical, zero API cost, run over all ~2,364 `02_rewrite.md` files):**
21 dafim have some exact-duplicate `## ` title. Splitting that by what it actually is:
- **13 are `(II)`/`(III)`-suffixed titles** (e.g. `bava_batra_39`'s "Two vs Three Witness
  (II)") — a separate, already-documented, likely-intentional convention (see the 161-daf
  "(II)"-style part-number note under "Corpus reprocessing status" below). Not this bug.
- **4 have a substantial, comparable-or-larger second occurrence** (`sanhedrin_85`,
  `sanhedrin_40`, `niddah_44`, `zevachim_67`) — almost certainly two genuinely different
  passages that happened to share a short auto-generated title, not a defect. Left alone.
- **4 match this bug cleanly** — second occurrence is a near-empty, differently-worded
  self-invented "see above" note each time (confirming it's not a fixed template):
  `avodah_zarah_17` (3 duplicates), `berakhot_39` (2: "Blessing Priority", "Processing
  Vegetables"), `menachot_20` (2: "Blood Question", "Ashbanat Tamei"), `sanhedrin_72` (1:
  "Mishnah Teaching"). Mechanical fix is safe for all of these — delete the empty duplicate
  block (heading + placeholder + divider), zero content loss since the real material already
  exists correctly earlier in the essay.
- **1 borderline case**: `bava_metzia_77`'s "Mid-Job Departure" duplicate (308 chars) has one
  real, new sentence (a ruling) mixed in with the pattern — needs a manual look, not a blind
  mechanical delete.

**Not yet fixed** — found late in the 6-daf validation review, flagged here so it isn't lost
before the corpus-wide push. Detection recipe for re-deriving this list if `02_rewrite.md`
changes: for each daf, find `## ` titles appearing more than once (excluding `(II)`/`(III)`
suffixes), split the essay on H2 boundaries, and flag any duplicate whose LATER occurrence is
under ~350 characters — that threshold cleanly separated the 5 genuine hits from the 4
false-positive "different content, same title" cases in this scan.

#### "Hadran" item swallow bug — `ITEM_RE` boundary failure on empty-translation Sefaria items (found+fixed 2026-08-07, corpus-wide)

Found on Meilah 8: the essay's first inserted quote was the chapter-closing "*Hadran*"
formula (הדרן עלך קדשי קדשים) with a garbled `**Translation:** **3.**` followed by bare,
un-blockquoted raw markdown dumped into the essay body — the literal next Sefaria item's
`**N.**` label, its Hebrew, and its real translation, all mis-attributed as if they were the
Hadran line's own translation. The real content that got swallowed (the Chatas Ha'of Mishna)
was, as a result, unavailable as its own quotable pool item at all — not just cosmetically
garbled, a genuine content-availability loss.

**Root cause**, confirmed by testing the regex directly against real data: `ITEM_RE` in
`prototype_text_first.py` (the shared parser `build_pool()` in `prototype_text_first_v3.py`
uses to read `sefaria.md`/`sefaria_prev.md`/`sefaria_next.md` back into matchable items) used
`\s*(.+?)` for the translation group — `\s*` also matches newlines, and `.+?` requires at
least one character. Sefaria genuinely has no English translation for some items — chapter
boundary markers like "Hadran" aren't organic Talmudic text, so Sefaria's own translation
field is empty for them (confirmed: `sefaria.md` itself is correct/faithful here, this is a
pure parsing bug, not a data problem). Faced with a zero-length translation, the greedy `\s*`
ate past the intended boundary (the blank line before the next item), and the one-or-more
group was then forced to consume the ENTIRE next item searching for the next `\n\n**`
boundary, silently merging two pool items into one garbage-translation entry.

**Fix shipped**: `ITEM_RE` changed from `\*Hebrew/Aramaic:\*\s*(.+?)\n\*Translation:\*\s*(.+?)(?=\n\n\*\*\d|\Z)`
to `\*Hebrew/Aramaic:\*[ \t]*(.+?)\n\*Translation:\*[ \t]*(.*?)(?=\n\n\*\*\d|\Z)` — `[ \t]*`
(not `\s*`) keeps each label's own line separate from the next, and `(.*?)` (zero-or-more,
not one-or-more) lets a genuinely empty translation match zero characters instead of forcing
a search past the boundary. Verified directly against Meilah 8's real data (old regex: 5
items parsed for amud a, missing one; new regex: 6, correct) and regression-checked against a
random 60-file sample from the corpus: 0 regressions (byte-identical output on every
unaffected file), 3 files correctly recovered a previously-swallowed item.

**Corpus-wide scope, scanned (zero API cost — a static regex scan, not a rerun)**: **416
`sefaria*.md` files / 420 items** across the corpus hit the empty-translation case that
triggers this. Of the 18 dafim already manually reviewed this session, 4 have it in their
pool (`bava_batra_103`, `hullin_88`, `sanhedrin_67`, `meilah_8`) — checked each with the
fixed parser for whether the swallowed item actually got matched into that daf's essay (only
that has visible impact): only **Meilah 8**'s did; the essay has been regenerated and
verified clean (no content lost, `raw==final` quote-block count). The other three have the
same pool-level corruption but the transcript never happened to match onto that specific
item, so nothing was visibly wrong — no action needed for those, and the fix already protects
any future rerun.

**Permanent safety net added** (`prototype_text_first_v10.py`, right after `build_pool()`):
an assertion that no pool item's translation contains the literal strings
`*Hebrew/Aramaic:*` or `*Translation:*` — the unambiguous signature of this corruption class
recurring in any form, on any daf, for any reason, without needing a human to spot a garbled
blockquote. Verified it doesn't false-positive: ran in `--diagnose` mode (no API cost) against
4 more affected-but-unprocessed dafim (`gittin_31`, `yevamot_66b`, `sotah_14`, `zevachim_47`)
— all clean with the fix in place.

**What's still needed before the corpus-wide push**: the 416-file prevalence count is a
*pre-run* (pool-level) scan — it can't yet say how many of those items will actually get
matched into a final essay, since that depends on `best_match_times()`'s per-daf transcript
matching, not just presence in the pool. Re-run the same "was the empty-translation item's
Hebrew found in the essay" check (used above for the 4 reviewed dafim) against the full
corpus **after** the real corpus-wide v10 run completes — same "post-run manual check"
pattern already used for the Hullin-88-class prev-daf-boundary drops. Given the safety net is
now in place, this post-run check only needs to look for *cosmetic* follow-up (e.g. whether a
correctly-empty `**Translation:**` line reads oddly to an end user in the app) rather than
corruption — the assertion means corruption itself can no longer land silently.

#### Relocate's retry loop didn't retry on a `None` result (found+fixed 2026-08-07)

`relocate_check.py`'s `check_window()` catches its own malformed-JSON/unparseable-response
failures internally and returns `None` rather than raising — a valid, expected return value,
not an error. `relocate_run_all.py`'s retry loop was `for attempt in range(3): try: result =
check_window(w); break except Exception: ...` — the `break` fired unconditionally after any
call that didn't raise, so a `None` result (a bad model response, not a network/API error)
permanently escaped the retry loop on the first attempt. `apply_moves.py` treats a `None`
result as "no move" (silent no-op), so the affected quote-run was just left wherever v10
assembly's own (unrelated, and not necessarily correct) initial placement put it — no retry,
no visibility, nothing to catch it short of a human noticing the placement looked wrong.

**Found via**: scanning all `review_v10_relocated/*_wallpatched_split.json` files from the
18-daf reviewed batch for `"result": null` — found 3 (`avodah_zarah_17` 1-item run,
`sanhedrin_67` 4-item run, `meilah_8`'s 8-item mega-run, see below). **Fix shipped**: the
loop now retries whenever `result` comes back `None`, not just on a raised exception. Two of
the three were transient — retried cleanly on the first extra attempt, verdicts applied,
regenerated, verified lossless. The third (Meilah 8) is not transient; see next section.

#### Censored-source insertion landed in the wrong place (Sanhedrin 67 "ben Setada" passage, found+hand-patched 2026-08-07)

Sanhedrin 67's ben Setada/ben Pandeira passage (a passage some printed editions censor) was
inserted by v10's Sefaria-matching under `### Akiva Example` (a *Mechashef*/witchcraft section
several headings later) — content-unrelated to its actual home. Per the user, who gave this
shiur: the printed text they read from had this passage censored out entirely, so it isn't
recited in the transcript in its usual position; v10 still matched and inserted it (likely a
low-confidence/partial match), just in the wrong place. Correct position, per the user's own
knowledge of the daf: immediately after the "Rav Pappa says... license to use the entrapment
method" paragraph, right before `## Mechashef Category`. **Hand-patched** — moved to the
correct position in `review_v10_relocated/sanhedrin_67_wallpatched_split_relocated.md`;
verified the passage now appears exactly once, quote-block count unchanged (43, a pure
reposition of already-present content, not new insertion).

**Same fragility as Hullin 88/Meilah 8 — this patch is in a DERIVED file, not the source, and
will NOT survive a rerun.** Unlike Meilah 8 (a relocate-schema limitation) or Hullin 88 (a
matching-threshold drop), this one originates in v10's own Sefaria-matching step
(`best_match_times`/`align_constrained`) inserting real content at a low-confidence position —
rerunning v10 assembly for this daf will very likely reproduce the identical misplacement,
since the matching is deterministic given the same inputs. **Action required when the
corpus-wide push reaches Sanhedrin 67**: reapply this same move to the final promoted output,
sequenced last, same as the other two — immediately before `promote_to_final.py`, after every
other step has already run for this daf.

#### Beyond-2-way-split ceiling: relocate has no schema for a run spanning >2-3 headings (Meilah 8 "Shtei Halechem" mega-block, found 2026-08-07, diagnosed, not fixed)

Meilah 8's `## Bread & Menachos` > `### Shtei Halechem` had an 8-item quote-run that is
actually one continuous Mishnah reciting *seven* distinct cases (olat ha'of, parim/se'irim
hanisrafim, olah, chatas/asham/zivchei shalmei tzibbur, shtei halechem, lechem hapanim,
menachos) — each belonging under a *different* one of six headings, all of which were
correctly present in the candidate list (this is NOT the missing-candidate class above; every
right answer was on offer). `relocate_check.py`'s response schema only supports FORM 1
(single target) or FORM 2 (exactly one 2-way split, itself narrowly scoped in-prompt to "one
wrap-up sentence glued to the start of the next topic" — explicitly not this shape). Facing a
7-way problem with only those two options, the model — reproduced live, twice, with different
API calls — recognized the passage "contains items from multiple different headings...
spanning the entire list of candidates" but had no way to say so, and fell back to FORM 1,
sometimes with a response malformed enough to trigger the `None`-result bug above instead.

FORM 3 (marker-gated 3-way split, already shipped for Nazir 59/Niddah 60) doesn't help here:
it requires exactly two literal `MISHNA:`/`GEMARA:` markers on items 2+, and this run has
zero (it's a single continuous Mishnah with no internal markers, even though item 1 itself
opens with "MISHNA:" — a marker on item 1 has no "before" boundary to split at, so it isn't
counted).

**Hand-patched 2026-08-07** (applied to `review_v10_relocated/meilah_8_wallpatched_split_relocated.md`,
verified lossless — 35/35 quote blocks match the raw v10 file, headings intact). Mapping (verified
against each target heading's own prose): item 1→Olat Ha'Of, item 2→Burned Offerings, item
3→Olah Me'ilah, item 4→Chatas & Asham, item 5→Shtei Halechem (stays), items 6-7→Lechem
Hapanim, item 8→Menachos (before its own existing quote). Confirmed via mechanical check that
none of the 4 non-current target headings already have a quote of their own, so no
duplication risk. **Note the mapping is not monotonic** — item 2's target heading comes later
in document order than item 3's target.

**Same fragility as the Hullin 88 lesson — this patch is applied to a DERIVED review file,
not the source, and WILL be silently wiped if Meilah 8's wall-of-text/v10/relocate/apply_moves
pipeline reruns for any reason before the real corpus-wide push reaches it.** Unlike the BB153/
BB174 SRT patches (fixed at the `02_rewrite.md` source, survives any rerun), this fix can't
live upstream — the mega-block only exists as a single quote-run *because* v10 assembly and
relocate both, independently, failed to separate it; there's no earlier pipeline stage to fix
it at. **Action required when the corpus-wide push reaches Meilah 8**: reapply this exact
mapping to the final promoted output, sequenced the same as the Hullin-88-class hand-patches
— last, immediately before `promote_to_final.py`, after every other step has already run for
this daf. Treat it as a second, one-entry version of that same post-run checklist.

**A narrow, evidence-gated fix was investigated and tested against real data 2026-08-07 —
it does not work, closed.** The natural candidate: reuse the existing zero-cost local
word-overlap scoring (`content_words`/`normalize`/`phonetic_key`, the same machinery
`prototype_text_first.py`'s own `score_overlap` and `check_pass2_coverage.py` already use) as
a cheap pre-filter — only offer the LLM an expanded multi-way FORM when local scoring already
shows strong evidence of genuine multi-target spread (≥3 distinct per-item best-matches).
Tested corpus-wide-style across all 18 reviewed dafim's runs with ≥4 items and ≥3 candidates
(22 such runs found): the gate flagged 3 runs, and **Meilah 8's own motivating case was not
one of them.** Root cause, found by inspecting the actual per-item scores directly: this
Mishnah's seven clauses share heavy templatic boilerplate ("mo'alin," "huchsharu l'hipasel
bitvul yom uvimechusar kippurim," "chayavin mishum piggul nosar ve-tamei" — the very
repetition that makes it "a list of parallel cases" in the first place), so raw word-overlap
scoring gets swamped by shared vocabulary and picks the longest/most-detailed candidate
("Shtei Halechem" itself) as the top match for literally every item, missing the actual
distinguishing nouns entirely (parim, olah, chatas, menachos...). Tried a TF-IDF-style
refinement next — downweighting words that repeat across more than half the run's own items,
keeping only each item's "distinctive" vocabulary. Better (2-3 of 8 items got a correct
unambiguous top match) but still not reliable enough to gate on: several items still scored
ties or wrong winners. **Conclusion: no cheap, local, structural signal reliably discriminates
this case from an ordinary large single-heading run** — unlike FORM 3's marker gate (a literal
`MISHNA:`/`GEMARA:` string is unambiguous), there's no comparably cheap tell here.

The only fix that would actually work reliably requires asking the LLM directly, per item
("which candidate does this specific item belong to?" — a per-item independent assignment
naturally handles the non-monotonic case too, no split-point math needed). That's not more
complex to specify than the current FORM 2, but it means rewriting the schema every relocate
call goes through today, not adding a narrow, opt-in extra path the way the starved-heading
rescue and FORM 3 both did — a materially bigger blast-radius change than anything shipped
this session, touching the already-validated common path rather than sitting beside it.

**Disposition, per direct user discussion 2026-08-07: accepted as a known, rare, documented
limitation — same status as Berakhot 31b and Hullin 88's Rashi & Tosafot case, not pursued
further.** Grounds: exactly 1 occurrence in 18 dafim reviewed, and even that one is an extreme
case (a single Mishnah enumerating seven parallel cases in one breath — most Mishnayot aren't
this shape); the investigated narrow fix was tested against the real motivating case and
concretely failed, so there is no available fix that doesn't mean rewriting the core relocate
schema; and review quality across the corpus sample to date has been uniformly excellent
without it. Revisit only if a future review batch surfaces this shape more than a couple more
times — the per-item independent-assignment schema above is the concrete path if that happens,
not something to build speculatively now.

#### Pass 2 duplicates substantial content into a "brief return-visit" macro (Shabbat 11 "Gov't Complexity"/"Kings' Hearts" class, found+scanned 2026-08-07, corpus-wide, not yet fixed)

Found on Shabbat 11: `### Gov't Complexity` (under macro `## Governance`, 08:03 in the
transcript) has a full, substantive paragraph on the "if all seas were ink" statement and its
Proverbs proof-text — but the user checked the transcript directly and confirmed the lecturer
says nothing about this at 08:03. The real, correctly-sourced content (an actual quoted
blockquote, not just prose) sits 9 minutes later at `### Kings' Hearts` (macro `## Governance
(II)`), with two unrelated macro topics (`Political Authority`, `Afflictions`) in between.

**Root cause, confirmed via segmentation's own data**: `01_segmentation.json`'s raw `title`
for the second macro is literally `"...Difficulty of Royal Administration (continued)"` —
Pass 1 itself recorded that the lecturer briefly touched this topic at 08:03 (one single
micro-segment — a genuinely short mention) and returned to give it full treatment at 17:32.
Pass 2, when writing the brief 08:03 section, wrote the FULL explanation anyway — duplicating
content that only actually belongs, with its source quote, at the later occurrence. **Pure
Pass 2 defect**: confirmed byte-identical in the original `02_rewrite.md`, predating
wall-of-text/v10/relocate entirely — none of this session's other fixes touch it.

**Corpus-wide scan, three narrowing passes (all zero API cost — static/local only):**
1. Any segmentation macro with `(continued)` in its raw title: **1,210 hits** — far too broad,
   mostly ordinary same-topic continuations sitting immediately adjacent to each other (split
   only for length), not this bug.
2. Narrowed to Shabbat 11's actual shape — the *first* occurrence has exactly one
   micro-segment (a brief mention) AND at least one *other*, unrelated macro sits between the
   two occurrences (a genuine return-to-topic-later pattern, not just adjacent chunking):
   **330 structural candidates**.
3. Content-confirmed via word-overlap (jaccard) similarity between the first occurrence's
   prose and the second occurrence's prose — using the same `content_words`/`normalize`
   machinery already used elsewhere in this codebase (`prototype_text_first.py`'s
   `score_overlap`, `check_pass2_coverage.py`). Threshold calibrated directly against Shabbat
   11's own confirmed case (jaccard 0.238) rather than picked arbitrarily; used 0.20 to leave
   margin: **32 dafim confirmed** — `nedarim_16`, `sotah_2`, `bava_batra_11`, `shevuot_49`,
   `temurah_21`, `temurah_6`, `yevamot_23b` (x2 — two separate pairs), `bekhorot_23`,
   `nedarim_88`, `bava_metzia_13`, `yoma_16` (x2), `avodah_zarah_23`, `sanhedrin_27`,
   `shabbat_11`, `kiddushin_15`, `shekalim_6`, `bava_kamma_112`, `pesachim_6`,
   `rosh_hashanah_24`, `hullin_78`, `shekalim_4`, `menachot_26`, `chagigah_24b`, `horayot_13`,
   `meilah_3`, `shabbat_90`, `nazir_44`, `gittin_87`. **This is a lower bound, not the final
   count** — 0.20 was chosen to sit safely below the one confirmed calibration point (0.238),
   but there's real margin for true cases scoring even lower that this threshold misses.

**Not fixed. Fix mechanism, proposed but not yet built** — a two-stage tool mirroring
`fix_wall_of_text.py`'s already-proven architecture, operating on `02_rewrite.md` directly (a
source-level fix, so — unlike the Hullin-88-class hand-patches — it's durable by construction
and needs no reapply-after-rerun tracking):
- **Stage A (verify, cheap model)**: per candidate, feed the transcript segment covering the
  first occurrence's time window, the essay's current prose there, and the second
  occurrence's prose. Ask whether the transcript actually supports this content at the first
  point. This is exactly the check the user did by hand for Shabbat 11, at scale.
- **Stage B (patch, confirmed duplicates only)**: trim the first occurrence to whatever the
  transcript actually shows there (often nothing) — never touch the second, correctly-sourced
  occurrence. Unlike the "see above" placeholder bug (safe to mechanically delete outright,
  since that content was provably empty filler), this needs the verify step first — the jaccard
  scan finds *candidates*, not proof; a legitimately distinct discussion that happens to share
  vocabulary with a later topic is a possible false positive this class doesn't rule out on its
  own.

**Does not need to wait for the corpus-wide v10 push** — only needs `01_segmentation.json` +
`02_rewrite.md`, both already present for nearly the whole corpus (pass 1+2 already ran on
~all of it). Same standalone-prepass category as the lecturer-removal/truncated-title cleanups
under "Corpus text cleanups applied 2026-07-29" — could run independently, any time, ahead of
or alongside the v10 push rather than gated by it.

#### `apply_display_titles.py` matches POSITIONALLY — two flags exist to contain that

It zips headings against segments by index, so on any daf whose counts differ it silently
mislabels every heading after the first divergence. Added 2026-07-29:

- `--only FILE` — restrict to daf directory names listed in `FILE`, one per line.
- `--rewrite-only` — touch `02_rewrite.md` and leave `03_final.md` alone.

`--rewrite-only` is not a nicety. Counting `02_rewrite.md` alone, **2,251 of 2,363** dafim are
aligned; counting `03_final.md` too, only **1,458** are. The ~900 difference is *legitimate* —
pass 3 split and merged sections, so the final's heading count is supposed to differ. Since
step 3 above regenerates `03_final.md` anyway, its alignment is irrelevant and touching it
would corrupt those 900. Regenerate the aligned list rather than trusting a stale one; 4
dafim (`arakhin_3`, `bava_batra_128`, `bekhorot_25`, `zevachim_36`) have unreadable
segmentation JSON and drop out of every count.

The two lists are checked in as `daf-processor/title_pass_aligned.txt` (2,251) and
`daf-processor/title_pass_mismatched.txt` (108, with each daf's counts). They are a snapshot
— regenerate if `02_rewrite.md` or the segmentation changes.

Applied 2026-07-29 to the 2,251 aligned set (863 changed, backups `.bak_before_titles`).
Truncated headings in `02_rewrite.md`: **739 → 31**. Of the remaining 31, 30 are in the
108-daf count-mismatched set and need a title-*string* pass, not a positional one;
`sukkah_54` is the lone aligned holdout, carrying `Yom Tov & Shabbat… (II)` in the
segmentation itself — the relabel job appears to skip rank-suffixed duplicates.

### `title_string_pass.py` — the title-string pass for the 108-daf mismatched set (built and run, 2026-08-02)

Found live: `wall_of_text2.py` silently reported **zero prose for every section** on
Berakhot 31b — its essay headings are independently-written full sentences, never derived
from `display_title` at all (`h2 10/10  h3 32/33` per `title_pass_mismatched.txt` — one
segmentation micro-topic evidently got folded into a neighbor's heading with no separate
label). Neither existing header tool fit: `apply_display_titles.py` is positional (unsafe
here by definition — the count differs); `sync_md_headers.py` only handles a stale
`"(II)"`-suffix rename via exact-string search, not a fully reworded heading with nothing
to search for.

`title_string_pass.py` aligns the two ordered label sequences (segmentation
`display_title`s, essay `##`/`###` headings, per level) by content-word overlap — exact,
`phonetic_key`-folded, and shared-prefix (≥4 chars) tiers, reusing
`check_pass2_coverage.py`'s `normalize`/`content_words`/`phonetic_key` — via a monotonic DP
allowing skips on either side (a segmentation topic with no separate heading; a stray
essay heading with no segmentation counterpart), same structural shape as
`align_constrained()` in `prototype_text_first_v10.py` one level up (labels instead of
text). Dry-run by default; matches scoring below `MIN_CONFIDENCE=2` are flagged and never
auto-applied, since a wrong rewrite here is exactly the silent-mislabeling failure mode
`apply_display_titles.py`'s own positional-matching gotcha warns about. Backs up to
`.bak_before_title_string_pass` before writing.

**Run across the full 108-daf mismatched set 2026-08-02 — a genuine but partial fix, not a
full resolution.** The set is not homogeneous like Berakhot: many entries are a single
already-short-label heading that's simply orphaned (segmentation was renamed/regenerated
after the essay was written, so the heading's own words no longer overlap with *any*
current `display_title` — no content-matching approach can safely reconnect these; correctly
left as `[unmatched]`, not guessed at). Across all 108: **134 headings had no scoring
candidate at all** (left untouched), **92 had a candidate** (39 confident enough to apply,
53 flagged low-confidence and left untouched). Berakhot 31b itself: 19 of 32 fixed. The
residual — both the 134 unmatched and the 53 low-confidence — will keep silently misreporting
`prose=0` in `wall_of_text2.py` for those specific sections (not the whole daf) until
resolved some other way (manual correction, or a stronger matching signal). Reusable:
`python title_string_pass.py --mismatched-file title_pass_mismatched.txt --apply`.

### Corpus text cleanups applied 2026-07-29 (local, no reprocessing)

All reversible via the noted backup files; all operate on `02_rewrite.md`, which is the
point of departure for any future rerun.

| Cleanup | Scope | Backup |
|---|---|---|
| Third-person "the lecturer" removed | 116 occurrences, 78 dafim — 44 regex deletions, 69 Haiku rewrites, 23 hand-corrections where Haiku produced stilted first person ("as I candidly note") | `.bak_before_lecturer_fix` |
| Truncated `display_title`s regenerated | 2,131 across 752 dafim; now **0** ellipsis labels and **0** over 25 chars | `.bak_before_relabel` |
| Pure page-navigation sentences deleted | 55 ("Today's daf is 174, and we pick up at the bottom of 173b at the two dots.") + 2 later stragglers, `niddah_60` and `bava_batra_103` | `.bak_before_nav_strip` |

**Deliberately NOT removed: ~1,400 *embedded* location clauses** ("The Gemara, two lines
from the top of 22a, asks:"). The author wants these — they orient a reader to where the
passage sits. Only sentences that are *purely* a pointer were removed, since the inserted
Gemara already anchors the reader. Three successive filter tightenings were needed to stop
the script destroying content-bearing sentences like "The Gemara turns to a *baraita* at the
top of 48a" — **if you rerun this, verify the match list before applying.**

**`upload_to_supabase.py` timestamp bug (fixed).** Section headers are `display_title`, but
the timestamp lookup keyed on the segmentation's `title` — matching **0 of 19,378 macros and
0 of 79,507 micros**. Macros survived on a positional fallback; micros had none, so *every*
micro row would have uploaded with a NULL timestamp. Now indexes both labels and gives
micros the same positional fallback. Only affects `--sections` (AskAnyDaf), which has not
been bulk-loaded yet.

**Known corpus identity defects (not fixed):**
- `output/pesachim_19` contains a segmentation labelled **Gittin 18b** — content and
  directory disagree. Uploads under Pesachim 19.0, so no key collision, but the content is
  wrong. Not in the documented "19 severe" list.
- `eiruvin_33`/`eruvin_33` and `eiruvin_82`/`eruvin_82` are byte-identical duplicates from
  the spelling migration and collide on the upload key. Harmless (same content) but the
  `eruvin_*` copies are dead and can be deleted.
- The `X`/`Xb` directory pairs (~27) do **not** collide: `parse_dir_name()` reads the amud
  from the directory suffix, giving 40.0 vs 40.5. Do not "fix" this by reading the
  segmentation's `amud` field — that field is the unreliable one (see `find_amud_b.py`).

### Menachot 79 — the one SRT with zero Hebrew (re-transcribed, verified 2026-08-07 — needs pass 1+2 rerun)

**Resolved:** the author supplied a new `srt/processed/Menachot 79.srt` (on disk as of
2026-08-03, confirmed containing real Hebrew 2026-08-07 — `grep -c '[֐-׿]'` finds Hebrew on
170 of 7,060 lines, opens "עין ט' עמוד ב'"). No longer the 0%-Hebrew singleton described
below. **Still needs pass 1 + pass 2 rerun** (both API calls, requires authorization) before
it can join the corpus-wide v10 pass, same as any daf whose SRT changed — the old
`01_segmentation.json`/`02_rewrite.md` were both derived from the broken transcript and are
stale. Once reprocessed, remove it from the corpus-wide exclusion list.

Original finding, kept for reference:

`srt/processed/Menachot 79.srt` contains **0 Hebrew characters**. Scanning all 2,363 SRTs
confirms it is a true singleton, not the tail of a distribution:

| Hebrew density | Files |
|---|---|
| 0.00% | 1 — `Menachot 79.srt` |
| 0.01–4.90% | **0** |
| 4.91% (next lowest) | `Bava Batra 102.srt` |
| median | 9.94% |

The transcript is otherwise complete — 1,752 entries, 58 min, ends "Alright, we finished the
daf." Transcription simply emitted Latin script throughout, including the Gemara
recitations: it opens `Yes, it is Ayin-Tet, starting with some things on the bottom of
Ayin-Tet Amud Bet.` Most likely a language-detection flip on this one file.

The healthy pattern, for comparison (`Menachot 80.srt`, entry 43): conversational Hebrew
terms stay transliterated (`einah teunah lechem`, `shene'emar`) and only the **recitation**
switches to Hebrew script (`הקריב על זבח התודה...`). `best_match_times()` consumes only the
recitations, so restoring those is what matters — terminology inside the English is invisible
to it.

**Consequences, all three passes affected:**
- `01_segmentation.json` and `02_rewrite.md` are also at 0 Hebrew, and the rewrite lost the
  italic transliteration convention (bare `Toda`, `Pasul` where other dafim have `*arevim*`).
- v9 reports **`matched 0 segs`** and falls back to the full-daf span: the first two sections
  get no Gemara and all 74 segments dump under one unrelated heading. Completeness still
  holds (26/26, 74/74) — nothing is lost, it is only misplaced.

**Fix path:** re-transcribe the audio, then rerun pass 1 + pass 2 + v9 for that daf.
Repairing the SRT alone does *not* avoid the pass 1/2 API cost, since both ran on the
Hebrew-free transcript. **After re-transcribing, verify Hebrew is actually present**
(`grep -c '[֐-׿]' "Menachot 79.srt"`) — the same settings may reproduce the fault.

Fallback if re-transcription fails: substitute the recitation runs by hand against
`sefaria.md` (grounded in the real text, not invented), preserving each entry's timestamps.
Success is measurable — `matched` should go 0 → ~20–30. Pilot on the first ten minutes before
committing to all 1,752 entries. A wrong Hebrew word fails to match rather than mismatching,
so the downside is bounded.

### Daf processing procedure — pass 2.5 → pass 3 → audit → fix → upload (SUPERSEDED by Approach B/v10 — kept for historical/forensic reference only)

**Superseded, 2026-07-29 onward.** Approach B (v10 assembly) fully replaces passes 2.5 and 3
— see "Approach B — Sefaria-first assembly" above. `prototype_text_first_v10.py` reads
`02_rewrite.md` directly and never touches `025_cleanup.md`/`03_final.md`; the live
"Corpus-wide run order" and "Corpus-wide push checklist" sections above are the current
procedure. Do not run pass 2.5 or pass 3 on anything going forward — the steps below describe
the pre-v10 pipeline that produced the corpus's existing `025_cleanup.md`/`03_final.md` files
(inert leftovers now, unread by the current pipeline) and are kept only because they're
occasionally useful for forensics (e.g. confirming whether a defect predates a given fix by
checking if an older pass's output already had it).

The old end-to-end procedure for bringing a daf (or batch of dafs) up to *then*-current quality, whether processing fresh or reprocessing older output:

1. **Pass 2.5** (if `025_cleanup.md` doesn't already exist — check first, most of the corpus predates it): `python main.py --passes 2.5 --resume <srt files>`. Safe to run even if you're not sure — cheap, and `--resume` only touches dafs missing the file.
2. **Pass 3**: `python main.py --passes 3 --resume <srt files>`. If redoing a daf that already has a `03_final.md` you want replaced, back it up and delete it first — `--resume` skips any pass whose output file already exists, so a stale `03_final.md` silently blocks a rerun otherwise.
3. **Audit**: `check_anchor_section_mismatch.py` runs automatically after step 2 for every daf (wired into `pipeline.py`), logging clean/flagged status. Can also be run manually — `python check_anchor_section_mismatch.py [output/some_daf ...]` (defaults to the whole corpus) — to re-check without reprocessing.
4. **Review and fix flagged dafs** (currently a Claude-driven manual step, not automated): for each flag, read the actual content (blockquote text, headers) against the source files before deciding it's real — see the checker's own docstring and the "known false-positive mode" notes below for what to expect. Two fix strategies depending on what's actually wrong:
   - **Mechanical edit** (safe, no API cost) — appropriate only when the defect is a single, isolable structural element (e.g. one clearly-fabricated heading *line*, confirmed absent from `025_cleanup.md` in its entirety) and the surrounding prose is otherwise correct.
   - **Fresh pass-3 rerun** (back up + delete `03_final.md`, redo step 2 for just that daf) — the safer default whenever the defect involves actual content (fabricated blockquote text, duplicated passages, dropped headings, anything where prose itself might be affected) or when you're not fully certain a mechanical edit is safe.

   **A mechanical-edit mistake made 2026-07-22, worth learning from:** a heading that appears once in `03_final.md` but is "missing" from a naive positional diff against `025_cleanup.md` is not necessarily fabricated — it can be a heading that's *present in both files but reordered*, which a simple line-by-line diff misrepresents as a pure insertion (and, symmetrically, a pure deletion at the position it "should" have been). Deleting it as "fabricated" in that case destroys the only copy of a real heading. **Before deleting anything as fabricated, verify the full header list matches `025_cleanup.md` exactly (same text, same order) after the edit — not just that the count now matches** — that check catches a reordering being misdiagnosed as insertion/deletion immediately (mismatched count-but-still-False on the full-list comparison is the tell). This exact mistake happened on `Hullin_27` and `hullin_68`; both needed a fresh pass-3 rerun to recover since the mid-edit state was never committed to git.
5. **Re-audit** the fixed dafs to confirm clean (or at least no new issues).
6. **Upload**: `python upload_to_supabase.py --tractates "<Tractate>"` (or `--dir output/<daf>` for a single one).

**Session strategy for corpus-wide reprocessing**: do this tractate-by-tractate (or similarly-sized batch), not the whole ~2,362-daf corpus in one run — each batch needs the manual review step above, and doing it in bounded chunks keeps that tractable. Prefer the manual audit-and-fix workflow above (a Claude Code session doing steps 3-5 interactively) over a fully-scripted/API-automated fixer — slower and costs Claude Code usage rather than nothing, but produces more careful, accurate fixes; today's Hullin batch (114 dafs) needed real judgment calls (see the mistake noted above) that a blind script would likely have gotten wrong. **Start a fresh conversation per tractate/batch rather than continuing in one long-running one** — the practical knowledge needed (false-positive patterns, fix strategies, the procedure itself) is captured here in CLAUDE.md, so a new conversation gets full context for a fixed, small cost (reading this file) instead of resending an ever-growing transcript of unrelated prior work every turn. Compaction (`/compact` or automatic) is the right tool for continuing deep in the *same* task past a context limit when relevant state hasn't been externalized yet; it's not a substitute for starting fresh on genuinely separate work once the state that matters is written down here.

### Corpus reprocessing status (as of 2026-07-21) — what's done, what still needs pass 2.5+3

**Key finding: pass 2.5 has never been run on any of the original 2,363 processed dafs.** It's recent infrastructure — every sampled daf across many different tractates this session (not just old/problematic ones) was missing `025_cleanup.md` entirely. Since pass 3 strongly prefers HTML-comment anchors (which only pass 2.5 produces) over its weaker inline-text fallback, a full-corpus rerun almost certainly needs to be **pass 2.5 + pass 3 together**, not pass 3 alone, for nearly the whole corpus.

**28 dafs fully reprocessed under the current (final) prompt — confirmed clean, safe to skip on a future full-corpus rerun:**
- 10-daf bold-markup test batch: `avodah_zarah_18`, `avodah_zarah_27`, `avodah_zarah_37`, `avodah_zarah_8`, `bava_kamma_56`, `bava_metzia_4`, `bava_metzia_40`, `bava_metzia_55`, `gittin_61`, `gittin_71`
- 18-daf unbiased random sample: `bava_batra_116`, `bava_batra_62`, `bava_kamma_12`, `bava_metzia_105`, `bekhorot_53`, `berakhot_49`, `ketubot_8`, `nazir_28`, `nedarim_68`, `pesachim_116`, `shabbat_119`, `shabbat_131`, `shabbat_153`, `sotah_33`, `sotah_37`, `sotah_47`, `yevamot_97`, `zevachim_25`
- 114 of 116 Hullin dafs (all except `hullin_70`/`hullin_136`, held out — see below): pass 2.5 + pass 3 complete, uploaded to Supabase (2026-07-22). Fully audited and hand-fixed daf-by-daf (not just spot-checked) with the rewritten `check_anchor_section_mismatch.py`: final state is 113 checked, 31 flagged, 44 total flags, of which 42 are `OUT OF ORDER` (the checker's known residual false-positive category — see below) and 2 are confirmed non-issues (`hullin_81`: pass 2.5's own duplicated block, self-corrected by pass 3, `03_final.md` is clean; `hullin_129`: a chapter-ending liturgical phrase with no real content to bold-mark, same pattern as an earlier Yevamot 97 false positive). Real defects found and fixed: `hullin_126` (same passage duplicated under two headers — the "shared indivisible segment" rule not applied; removed the duplicate blockquote, kept the prose), `hullin_135`/`hullin_29b` (fabricated blockquote text not present in any Sefaria source — reprocessed via fresh pass 3), `hullin_103`/`hullin_50` (a heading silently dropped — `hullin_50` needed a second, mechanical fix after a fresh pass-3 rerun still dropped the same heading; inserted it back by hand at the correct content boundary), `hullin_15`/`hullin_46`/`hullin_74`/`hullin_101` (a fabricated extra heading — removed mechanically, verified full header list then matched `025_cleanup.md` exactly), `hullin_27`/`hullin_68` (see the mechanical-edit mistake note above — these were misdiagnosed as fabricated when actually reordered, wrongly deleted, then recovered via fresh pass-3 rerun), `hullin_53` (a heading's spelling drifted from "Amemar" to "Ameimar" between the two files — corrected to match the source exactly). `hullin_101`'s `01_segmentation.json` separately had a leftover markdown code fence wrapping otherwise-valid JSON (fixed by stripping it, no reprocessing needed — check for this pattern if `find_amud_b`/JSON parsing ever crashes on a daf that otherwise looks processed).
  - **Process note for next time:** the first attempt at this batch ran via direct API (`--no-batch`) as a local background process; the underlying Claude Code session died overnight (machine sleep/app restart) and killed it mid-run with no completion record, after only 5/114 dafs. Restarting the remaining 109 via the Batch API worked correctly and is resilient to local process death (batch runs server-side; `--resume` reattaches to the saved `batch_id` in `output/.batch_phaseN.json` rather than resubmitting) — another concrete reason batch is the required default per the policy above, beyond just cost.

**12 dafs that only got a mechanical text-surgery fix, NOT a real pass-3 rerun — still need one:** `avodah_zarah_2`, `avodah_zarah_58`, `avodah_zarah_67`, `avodah_zarah_70`, `bava_batra_111`, `bava_kamma_76`, `ketubot_18`, `ketubot_29`, `ketubot_55`, `nedarim_53`, `sukkah_13`, `sukkah_36`. These were the ones caught leaking their own "STEP 1/2/3" reasoning as literal output text — the leaked preamble was stripped directly from `03_final.md` without regenerating the underlying content, so they predate the bold-markup-preservation fix. Confirmed still-real issues on re-check: `ketubot_55` has a genuine missing-bold-markup blockquote, `bava_kamma_76` has a real header-count mismatch, `sukkah_13` has two swapped header titles. Do not count these as done.

**19 "severe" dafs — wrong audio filed under the wrong daf label. Reprocessing does NOT fix these; they need the correct source recording identified first, upstream of the Claude pipeline entirely:**
- 3 are duplicates of an adjacent daf's real content (the neighbor itself is fine): `nazir_36` (contains `nazir_35`'s content), `megillah_30` (contains `megillah_31`'s content), `nazir_33` (contains `nazir_32`'s content) — each needs its own correct source audio located.
- 1 pair are mutual duplicates of each other: `nedarim_86` / `nedarim_86b` — can't tell from text alone which (if either) is correctly labeled; needs manual knowledge of whether a genuine separate "86b" episode exists.
- 14 have no match anywhere in the 2,363-daf corpus (content is for some daf/tractate not in the corpus, or from outside it): `hullin_136`, `ketubot_35`, `megillah_24`, `nedarim_3`, `pesachim_15`, `rosh_hashanah_14`, `shabbat_91`, `sukkah_54`, `moed_katan_27`, `hullin_70`, `shabbat_90`, `avodah_zarah_7`, `moed_katan_28`, `yevamot_59b`.
- **`hullin_70` and `hullin_136`** are being held out of the current Hullin reprocessing batch for exactly this reason — do not run pass 3 on them until their correct source is found, or the daily Hullin reviewer will hit a polished-looking essay about the wrong topic.

**271 dafs flagged in an earlier corpus-wide scan** (before pass 2.5 existed) as legitimate Claude-quality issues on otherwise-correct source material — 102 with dropped/merged headers, 24 with silently reordered topics, 161 with mislabeled "(II)"-style part numbers. These are a real reprocessing target, though likely substantially explained/fixed by the "everyone needs pass 2.5" finding above rather than needing separate handling. The exact list of 271 daf names was not preserved in current notes — rerun the corpus-wide `check_anchor_section_mismatch.py` scan before the full rerun to get a fresh, current list rather than relying on this stale count.

**Everything else in the ~2,362-daf corpus** (roughly 2,362 − 28 − 12 − 19 ≈ 2,303 dafs) has not been touched by any of this session's fixes and, per the finding above, most likely lacks `025_cleanup.md` entirely.

### upload_to_supabase.py

Uploads to two Supabase tables. **Always uploads `shiur_content`; only uploads `shiur_sections` when `--sections` is passed.**

```
python upload_to_supabase.py                              # shiur_content for all output/
python upload_to_supabase.py --dir output/menachot_80    # single daf, shiur_content only
python upload_to_supabase.py --sections                  # all dafs, both tables
python upload_to_supabase.py --dir output/berakhot_11 --sections
python upload_to_supabase.py --dry-run --sections        # preview, no writes
python upload_to_supabase.py --tractates "Berakhot,Shabbat"  # filter by tractate
```

#### shiur_content table

One row per daf. Fields uploaded: `tractate`, `daf` (float), `segmentation` (full JSON from `01_segmentation.json`), `rewrite` (text of `02_rewrite.md`), `final` (text of `03_final.md`). Upserted on `(tractate, daf)` conflict.

#### shiur_sections table (--sections only)

**What is stored:** only `talmudic` and `mishnah` segments — rows where a Sefaria blockquote exists after the `##` header in `03_final.md`. `shiur_discussion` segments (pure rabbi commentary with no blockquote) are **skipped entirely** — their text lives in `shiur_content.final`.

**What is NOT stored:** the shiur lecture text (`content`) is not included in uploaded rows. No embeddings — the embedding column was dropped from this table.

**How sectioning works (`split_final_into_sections`):**
1. Reads `03_final.md` (falls back to `025_cleanup.md`, then `02_rewrite.md` if final doesn't exist)
2. Splits on `## ` (macro) and `### ` (micro) headers; skips top-level `# ` daf title
3. For each section, extracts:
   - `talmudic_text`: the blockquote at the top of the section if it contains `**Hebrew/Aramaic:**` — this is the verbatim Sefaria text (Hebrew/Aramaic + English translation)
   - `content`: the remaining lecture text after the blockquote (extracted but not uploaded)
   - `source_type`: `mishnah` (title matches "mishnah"), `talmudic` (has blockquote), `shiur_discussion` (no blockquote)
4. Timestamps (`timestamp_mm_ss`, `timestamp_secs`) are pulled from `01_segmentation.json` by title match; micro-segment timestamps come from the parent macro's `micro_segments` array
5. `segment_index` is a sequential counter across all sections (including skipped `shiur_discussion` ones, so indices stay aligned with the segmentation JSON)
6. `parent_segment_index` is null for macro rows; for micro rows it's the `segment_index` of the parent macro
7. Rows are deleted for `(tractate, daf)` before re-upserting (delete+insert, not pure upsert), in chunks of 50

**Known issue in filter:** the final content-filter check (`r.get("content")`) always evaluates to None because `content` was removed from the row dict in a refactor. The filter effectively only checks `talmudic_text`, which is fine since `shiur_discussion` rows (no talmudic_text) are already skipped above.

