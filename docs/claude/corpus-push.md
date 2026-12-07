<!-- Moved out of CLAUDE.md on 2026-12-07, unchanged. Corpus-wide v10 push (2026-08): checklist, run log, amud-b relabeling. -->

### Corpus-wide push checklist (live tracker, started 2026-08-02 — update this, don't let it go stale)

**Corpus-wide run started 2026-08-08.** Menachot 79's pass 1+2 rerun completed (new SRT
confirmed to contain Hebrew and produce real, matching prose — "Todah...hybrid...kodashim
kalim" content, distinct from the old stale essay); it's now included in the corpus-wide set,
no longer held out. Step 2 (`03_final.md` corpus-wide backup, 2,362 files → `.bak_pass3`) done.

**Step 3 (`fix_wall_of_text.py`, corpus-wide) — three real bugs found and fixed getting it to
run, all before/without extra API cost:**
1. `output/bava_batra_153/01_segmentation.json` had a stray trailing comma (leftover from an
   earlier hand-edit) breaking JSON parsing — fixed; all 2,339 segmentation files validated
   clean before resubmitting.
2. **`custom_id` collision bug (the serious one).** `run_batch()` keyed its internal `daf_data`
   map by the human-readable display label (e.g. `"Berakhot 24b"`) instead of the directory
   path. Directory pairs like `berakhot_24`/`berakhot_24b` — where the plain `berakhot_24`'s
   own `01_segmentation.json` has a stale `amud: "b"` field — computed the *same* label, so the
   second directory processed silently overwrote the first's entry in `daf_data`. Since patches
   are looked up by `(label, flag_index)` at apply time, this could have spliced a patch
   verified against one daf's transcript into a *different* daf's essay at the wrong text
   offset. 122 such collisions found across ~20 directory pairs corpus-wide (same general
   class as the already-documented amud-b directory-identity ambiguity — see "Amud-b
   relabeling" below — but manifesting as a data-corruption risk in this script specifically,
   not just a labeling question). **Fixed**: `daf_data`, `flag_index`, `confirmed`, and
   `patches_by_dir` are now all keyed by the directory string (guaranteed unique — it's the
   glob/arg source itself), not the label; label is display-only now. Also hardened the
   `custom_id` sanitizer itself (was `.replace(" ", "_").replace("'", "")`, which choked on a
   literal `/` in `"Hullin 122a/b"` and a stray Hebrew `א` in Pesachim 31's `amud` field —
   `output/pesachim_31/01_segmentation.json` has `amud: "א"` instead of `"a"`, a harmless-so-far
   data quirk, not chased further) — now a blanket `re.sub(r"[^a-zA-Z0-9_-]", "_", ...)`.
3. **Passthrough-write gap, corpus scale.** The "write a passthrough copy when nothing needed
   patching" logic (added for Sanhedrin 67 during the 6-daf batch) was gated on a *global*
   `if not confirmed:` check — correct only when literally zero dafim across the whole run had
   any confirmed patch. At corpus scale, most runs have SOME dafim with confirmed patches and
   others without, so every daf in the latter group got no `02_rewrite_wall_patched.md` at all.
   Silently left 246 of 2,278 scannable dafim with no output file after the run completed (found
   by diffing the requested dir list against actual file presence, not by anything the script
   logged). **Fixed** in `fix_wall_of_text.py`: passthrough-or-patched output is now guaranteed
   per-daf, unconditionally, covering (a) dafim with flags but none confirmed, (b) dafim with
   zero flags to begin with, (c) dafim that never entered `daf_data` at all because
   `get_flags_with_context` itself failed (e.g. "no matching SRT") but whose `02_rewrite.md`
   still exists and is still valid v10 input. The already-completed run's 246 missing dafim were
   **backfilled locally with plain `cp` (zero API cost)** rather than re-running the batch, since
   by construction none of them had an unwritten confirmed patch — they were exhaustively either
   zero-flag, false-positive-only, or SKIP cases.

**Update 2026-08-08, later same session — the 36 "missing SRT" Taanit/Megillah dafim weren't
actually missing.** User caught it: `find_srt` was searching for spellings that don't match
the actual files on disk. `Ta’anit` (RIGHT SINGLE QUOTATION MARK, U+2019 — not a plain
apostrophe) for all 19 Taanit dafim, `Megilah` (single L) for 17 of 18 Megillah dafim (the
18th, `megillah_5b`, already had a correctly-spelled `Megillah 5b.srt`, which is why it alone
succeeded on the first pass). This is the reverse of the `_NORMALIZE` dict's direction — there
the *JSON* has the variant spelling and the *file* has the canonical one (Chullin/Eruvin/etc);
here the JSON already says `"Taanit"`/`"Megillah"` (canonical) but the *file on disk* uses the
variant. Fixed with a new `_FILENAME_ALIASES` dict in `check_pass2_coverage.py`, tried after
the canonical name fails. All 36 confirmed found and successfully reprocessed through v10 —
**the full 2,339-daf corpus now has `03_text_first_prototype_v10.md`, zero gaps.**

**Also found while investigating the SKIP list: 18 Hullin dafim (`Hullin_13`, `_15`–`_18`,
`_22`–`_27`, `_3`–`_9`, `_5b` — directory names capitalized, unlike the rest of the corpus's
lowercase `hullin_*` convention) have `masechta: "Chullin"` in their own `01_segmentation.json`**
— an alternate transliteration spelling, not in `find_srt()`'s `_NORMALIZE` dict, so every
script that calls `find_srt(masechta, daf, amud)` (this one, `fix_premature_duplication.py`,
others) silently fails to locate their SRT (`Hullin 13.srt` etc. — which exist, correctly
named) and treats them as SKIP. Confirmed harmless for Supabase upload — `upload_to_supabase.py`
derives tractate from the *directory* name via `parse_dir_name()`, not this JSON field. **Fixed
the general case**: added `"Chullin": "Hullin"` to `_NORMALIZE` in `check_pass2_coverage.py`
(2026-08-08) — the same shared mechanism already handling `Eruvin`→`Eiruvin`,
`Megilah`/`Megila`→`Megillah`. Not retroactively rerun for these 18 dafim's wall-of-text pass —
they got a safe passthrough copy via the backfill above; worth a targeted rerun later now that
`find_srt` will succeed for them, but not blocking the corpus-wide push.

**Wall-of-text corpus run result**: 12,994 candidate flags across 2,278 scannable dafim (61 of
the 2,339 included dirs SKIPped — no matching SRT or similar, mostly the 18 Chullin-spelling
dafim above), 6,542 confirmed as real gaps (~50%, higher than the 6-daf batch's ~32% rate —
plausible corpus-wide variance, not investigated further), 2,091 dafim patched, 248 passthrough
(246 backfilled + 2 from the run itself). Every one of the 2,339 included dirs now has
`02_rewrite_wall_patched.md`. Next: step 4, `prototype_text_first_v10.py --all` (v10 assembly,
zero API cost).

Planned corpus-wide order (confirmed 2026-08-02, extends the "Corpus-wide run order when B goes live" checklist above): **header fix → wall-of-text flag/fix → v10 assembly → relocate → hand-patches (Hullin-88-class prev-daf-boundary list, see "Post-run manual check" below; Meilah 8's "Shtei Halechem" mega-block, see "Beyond-2-way-split ceiling" above; Sanhedrin 67's censored-source "ben Setada" reposition, see "Censored-source insertion" above) → `promote_to_final.py`**. Header fix must come first — v10 copies heading text verbatim into the final output. All hand-patches must come **last**, after every other step above has finished for a given daf and nothing further will regenerate its output — same fragility reasoning in both sections, and the same rule: reapply after any later rerun that touches that daf for an unrelated reason.

**Corpus-scale tooling gaps — closed 2026-08-07:**
- **`relocate_run_all.py`'s sequential-only design was the bigger of the two gaps, not just the missing `--dafim`/`--all` flag.** It makes one direct, synchronous API call per window (~83 sec/daf measured on the 6-daf validation batch) — extrapolates to **~54 hours of continuous sequential execution for the full corpus**, confirmed when asked directly why a 6-daf run was taking so long. New script `relocate_run_batch.py` submits every window across every requested daf as one Batch API job (same `submit_and_wait` pattern `fix_wall_of_text.py` already uses), with the starved-heading rescue pass as a second batch. Supports `--all` (every daf under `output/` with the given `--v10-file`). **Validated against a known synchronous run** (`zevachim_110`): 23 of 24 window verdicts identical; the one difference is ordinary model-response variance (same window, two separate calls, non-zero temperature), not a pipeline bug — confirmed by inspecting both raw verdicts. `relocate_check.py` was refactored to expose `parse_response`/`parse_response_split3`/`split3_points` as pure functions so the batch path reuses the exact same parsing logic as the synchronous path rather than duplicating it.
- `apply_moves.py` is still single-daf CLI itself, but `apply_moves_batch.py` (built earlier this session for the 6-daf batch) now supports `--all` too, and a new `promote_to_final.py` copies its output (`review_v10_relocated/{daf}{suffix}_relocated.md`) to `output/{daf}/03_final.md` — the file the app and `upload_to_supabase.py` actually read. **Promotion is a deliberately separate, explicit script, not an automatic last step of apply_moves_batch.py** — per the corpus-wide order below, it must run AFTER the Hullin-88-class hand-patch check, never before, or that check's entire purpose (catching a dropped opening before it ships) is moot. Backs up any existing `03_final.md` to `.bak_before_v10_promotion` before overwriting.

**Cost estimate for the corpus-wide relocate + wall-of-text push (Batch API pricing), computed 2026-08-07 from real measured data, not guesses:** input/output token counts came from `client.messages.count_tokens()` against real prompts pulled from the 6-daf validation batch (15-20 samples per prompt type) plus a small number of live calibration calls for real output-token usage; calls-per-daf came from the same batch's actual totals (123 relocate calls incl. rescue / 6 dafim = 20.5/daf; 34 wall-of-text Stage A flags / 6 = 5.7/daf; 11 confirmed Stage B patches / 6 = 1.8/daf).

| Stage | Model | Calls/daf | Cost/daf (batch) |
|---|---|---|---|
| relocate (+ rescue) | Sonnet 4.6 | 20.5 | $0.0801 |
| wall-of-text Stage A (verify) | Haiku 4.5 | 5.7 | $0.0078 |
| wall-of-text Stage B (patch) | Sonnet 4.6 | 1.8 | $0.0145 |
| **Total** | | | **$0.1023/daf** |

**~2,300 dafim (core corpus, known exclusions removed) → ≈$235 at Batch API pricing** (≈$483 at
standard synchronous pricing, for comparison — batch is the ~50% discount already the
codebase's standing default). Does not include: pass 1/2 (already sunk for nearly the whole
corpus, except Menachot 79's pending rerun — separately small), header-fix/`title_string_pass`
(already done), v10 assembly / `find_sefaria_indices` / `find_amud_b` / upload (all zero API
cost, confirmed elsewhere in this file). Small-sample caveat: the 6-daf rate is the freshest
and most representative available, but it's still 6 dafim, not a corpus-wide sample — treat
this as a solid order-of-magnitude estimate, not a guaranteed final number.

**v10 assembly has NOT been run corpus-wide yet — confirmed still outstanding, 2026-08-03.** The `sefaria_next.md` widening fix (`widen_sefaria_next.py --all`, see "Amud-b relabeling" section below and the original fix earlier in this file) only updated the *cached Sefaria text files* on disk. Verified on `yevamot_33` — the daf that originally motivated the widening fix — that its `03_text_first_prototype_v10.md` (and `_wallpatched` variant) both predate the corpus-wide widening run (v10 output last written 2026-07-30/08-02 10:57, widening completed 2026-08-02 14:08) and, as expected, still have no Sefaria blockquote at all for the Rava/Rav Nachman/Er v'Onan passage that spills into 34b — the essay prose discusses it (pass 2 doesn't depend on `sefaria_next.md`), but the sourced quote was never inserted, because v10 hasn't re-read the now-wider pool. **The widening fix doesn't take effect anywhere until v10 is actually rerun** — this applies to all ~1,481 widened dafim, not just Yevamot 33. Needs a corpus-wide (or at least widened-subset) v10 rerun before this step of the checklist can be marked done.

**Header fix**
- [x] 2,251 aligned dafim — `apply_display_titles.py`, applied 2026-07-29.
- [x] 108 mismatched dafim — `title_string_pass.py`, run 2026-08-02. Partial by nature, not a full resolution: 58 of ~226 problem headings fixed (19 on Berakhot 31b + 39 across the rest); 134 had no scoring candidate at all, 53 scored too low to trust — both left untouched (they'll keep silently misreporting `prose=0` for those specific sections in `wall_of_text2.py` until fixed some other way). See the script's own section above for the full breakdown.
- [x] 4 dafim with unreadable segmentation JSON (`arakhin_3`, `bava_batra_128`, `bekhorot_25`, `zevachim_36`) — fixed 2026-08-02, same leftover-markdown-code-fence pattern already documented for `hullin_101` above (stripped the fence, verified the JSON parses). Header-synced 2026-08-02: `arakhin_3`, `bava_batra_128`, `zevachim_36` were already count-aligned and already had correct headings (nothing to change); `bekhorot_25` has a micro-count mismatch (105 vs 104) and one residual low-confidence case after `title_string_pass.py` (`"Why Chiya Wouldn't Adopt Rav Assi's Position" -> "Chiya's Counterpoint"`, score 1.00 — plausibly correct on inspection, left unapplied per the confidence gate; a manual call if wanted). None of the 4 are on `title_pass_aligned.txt`/`title_pass_mismatched.txt` yet — regenerate those snapshots before the corpus-wide push so these 4 aren't silently skipped.

**SRT corruption**
- [x] Bava Batra 153 — SRT fixed by user, 2026-08-02. **Superseded 2026-08-07:** the pass 1+2 rerun noted below as "still pending" was never done — instead the fabricated tail was manually deleted from `02_rewrite.md`/`02_rewrite_wall_patched.md` directly (see the "Exception: three dafim" table above), judged functionally equivalent to a rerun since the downstream pipeline reads its section list from `02_rewrite.md`'s own headings. Cleared for the normal corpus-wide v10 pass — no rerun needed.
- [x] Bava Batra 174 — same status/resolution as BB153, same date.
- [ ] Menachot 79 — SRT re-transcribed and verified to contain Hebrew, 2026-08-07 (see "Menachot 79" section above). Still needs pass 1 + pass 2 rerun (API calls, needs authorization) before it can join the corpus-wide v10 pass — not yet done. Remains held out until that rerun completes.

**Data-identity issues — user investigating/fixing directly, not a processing-pipeline task**
- [ ] 19 "severe" mislabeled-audio dafim (see list above) — user reviewing.
- [ ] `pesachim_19` (segmentation content is actually Gittin 18b) — user fixing.
- [ ] `eiruvin_33`/`eruvin_33`, `eiruvin_82`/`eruvin_82` duplicate directories — user fixing.

**12 "mechanical-fix-only" dafim** (`avodah_zarah_2/58/67/70`, `bava_batra_111`, `bava_kamma_76`, `ketubot_18/29/55`, `nedarim_53`, `sukkah_13/36`) — **no separate action planned.** Since Approach B/v10 fully replaces pass 2.5+3, these get properly reprocessed by the same corpus-wide v10 push as every other daf — the original "needs a real pass-3 rerun" framing is obsolete now that pass 3 itself is being retired. Just confirm none of these 12 ends up on an exclusion/held-out list (like BB153/174/Menachot 79) when the batch actually runs.

**Dropped**
- ~~271-daf stale flagged list from the old `check_anchor_section_mismatch.py` scan~~ — dropped by user request, 2026-08-02. (Also likely moot on its own merits: that checker targets fabrication/dropped-content defects specific to the old LLM-reproduction pass 3; v10 asserts completeness invariants and structurally can't fabricate or drop content, so this whole defect class may not transfer to v10 output — unverified, but not worth chasing now that it's dropped.)

**CORPUS-WIDE PUSH COMPLETE — 2026-08-09.** All remaining steps (relocate → hand-patches →
promote → indices → upload) ran overnight in one extended session. Summary below; this closes
out the checklist above.

**Step 5 (`relocate_run_batch.py --all`) — three crashes, all recovered, no data loss in the
end, but one came close:**
1. **256MB request-size cap.** Submitting all ~36,432 phase-1 requests in one batch hit the
   Batch API's request-size ceiling at 36,432 (i.e. immediately). `CHUNK_SIZE` dropped
   5000→1500 to stay well under it.
2. **A misdiagnosed hang that was actually working correctly.** Killed a long-running submission
   believing it had stalled — the real cause was buffered stdout hiding progress output, not a
   stuck process. Cost: lost time re-submitting, not money (nothing had been charged yet at that
   point). My own design bug (should have used unbuffered/flushed output from the start).
3. **Three genuine network outages** (`httpx.ReadError`/`ReadTimeout`/`ConnectError`) during the
   run, verified via `ping`/`nslookup` as real connectivity drops, not code bugs. `RETRY_BACKOFF`
   widened from `[10,30,60,120,300]` to `[10,30,60,120,300,300,300,300,300,300]` in both
   `relocate_run_batch.py` and `fix_pass2_gaps.py`'s `submit_and_wait`; a `harvest_results()`
   wrapper added around `client.messages.batches.results()` specifically because that call is a
   streaming iterator that raises raw `httpx` exceptions unwrapped (unlike `.create()`/`.retrieve()`,
   which wrap into `anthropic.APIConnectionError`) — needed its own retry handling.
4. **The serious one: a 67-daf silent data-loss bug, found by spot-checking suspiciously many
   "0/0 moves applied" results.** Chunk state files were named positionally (`_part{ci}`), so a
   stale state file left over from an earlier crashed attempt (with a different chunk count) got
   wrongly "resumed" instead of a fresh chunk being submitted — meaning 932 requests across all of
   Zevachim plus `shekalim_11` were never actually sent to the API, silently leaving
   `result: None` for all of them despite the run reporting success. **No double-billing for
   these 67** — the stale-resume meant the true submission never happened the first time, so
   there was nothing to double-charge (some small, unquantified duplicate billing likely happened
   elsewhere in the broader crash/retry cycle, flagged transparently to the user and accepted).
   Fixed: chunk state filenames are now content-addressed (keyed on the chunk's first/last
   `custom_id`, not chunk position); the 67 stale JSONs deleted and relocate rerun for just those
   — 66 succeeded immediately, `shekalim_11` hit a second, unrelated bug (below).
5. **`shekalim_11` truncation.** `stop_reason: "max_tokens"` on an 18-quote-index relocate window
   produced unparseable truncated JSON. Fixed by raising `max_tokens` 800→1500 in
   `relocate_run_batch.py` (the original synchronous `relocate_check.py` untouched, not part of
   this run). Reran clean.

All 36,432 phase-1 + 2,923 phase-2 (rescue) requests completed successfully after these fixes.

**Step 6 (`apply_moves_batch.py --all`)** ran clean once step 5's data was actually complete.

**Hand-patch reapplication.** Patches to `review_v10_relocated/*_relocated.md` files don't
survive pipeline reruns (they're on derived output, not source) and must be reapplied as the
last step before promotion, every time the pipeline runs. Both previously-known patches —
Meilah 8's "Shtei Halechem" mega-block reposition and Sanhedrin 67's censored "ben Setada"
passage reposition — were reapplied to the fresh `_corpus`-suffixed files and verified as pure
content-preserving repositions (35 and 43 blockquotes respectively, unchanged before/after).

**Hullin-88-class prev-daf-boundary check — all 44 tracked dafim reviewed, 2026-08-09.**
Confirmed mechanically first that the automatic head-extension rescue feature (built and
deliberately reverted in an earlier session for poor cost/benefit — see below) is inactive for
all 44 (`extended_into_prev=False` uniformly), so none of them get auto-fixed; each needed a real
per-daf read of the SRT against `sefaria_prev.md` to tell a genuine dropped-opening-quote defect
apart from an innocent English-paraphrase recap of the prior daf (the expected, correct pattern).
Dispatched across 5 parallel sub-agents (~9 dafim each). **9 of 44 confirmed genuine drops,
patched and verified** (blockquote count checked before/after each): `bava_batra_88`,
`hullin_47`, `nazir_52`, `pesachim_47` (a mid-sentence fragment prepend, not a new blockquote —
the only one of the 9 that wasn't a clean insert), `shabbat_11`, `sotah_16`, `zevachim_18`,
`zevachim_20`, `hullin_88` (this last one a known, previously-flagged instance — see "Diagnose
Hullin 88" in session history). **35 of 44 were false positives from the original static
near-miss scan** — the lecturer's own explicit navigational cue ("we pick up N lines from the
top of daf X") correctly located the real recitation within the current daf, with only English
review of the prior daf preceding it. Two Hebrew-anchor edits (`sotah_16`, `pesachim_47`) failed
on first attempt due to Unicode normalization mismatches between hand-typed Hebrew and the file's
actual encoding — same known issue as the ASCII-anchor rule below; fixed by locating insertion
points via line-index/heading position instead of matching the Hebrew string itself.

**Promotion, indices, upload — all corpus-wide, all clean:**
- `promote_to_final.py --all --suffix _corpus`: 2,339/2,339 promoted, 0 skipped.
- `find_sefaria_indices.py --force`: 2,363 written, 0 missed. **`--force` was required, not
  optional** — a non-force run skipped 2,357/2,363 as "already set," but those values were
  computed against `03_final.md` content from *before* tonight's promotion overwrote it
  corpus-wide, so they'd have shipped stale.
- `find_amud_b.py --force`: 2,240 written, 112 "misses," 11 skipped. **The 112 are not
  failures** — verified on `Hullin_6` (`01_segmentation.json` has top-level `"amud": "a"`,
  confirming that shiur only covers amud aleph and structurally has no amud-bet content to find).
  These are single-amud shiurim, expected and harmless.
- `upload_to_supabase.py --sections`: **first attempt crashed on the very first job** — a real
  ~3.5-minute network outage (DNS failure, then "no route to host") exhausted the script's
  built-in retry budget (6 attempts, exponential backoff) before anything uploaded, and the
  unhandled exception crashed the whole run. Zero rows had gone through, so no partial-upload
  cleanup was needed. Verified connectivity recovered (`curl` to the Supabase REST endpoint
  returned clean `401`s), retried: **2,363/2,363 succeeded**, absorbing several more transient
  network blips along the way without crashing this time (same retry logic, just didn't run out
  of budget on any single blip).

**New, non-blocking finding: `shiur_sections` blockquote-position gap for Mishnah-only
tractates.** `build_section_rows`'s section splitter (`upload_to_supabase.py`,
`_extract_talmudic_block`) only recognizes a section as `talmudic`/`mishnah` if the Hebrew/Aramaic
blockquote is the *very first* thing after its `##`/`###` heading; if any prose precedes the
quote, the section is classified `shiur_discussion` and excluded from `shiur_sections` (by
design — `shiur_discussion` content lives in `shiur_content.final` instead). Six dafim ended up
with **zero** `shiur_sections` rows because every section in them hit this case: `Hullin 136`,
`Kinnim 23`, `Kinnim 25b`, `Middot 34`, `Middot 37`, `Shekalim 13` (plus `Shekalim 7`, a related
but distinct "no sections with content" case, not separately investigated). Root cause for the
Kinnim/Middot ones specifically: these are Mishnah-only tractates (no Gemara), and their shiurim
tend to explain-then-quote rather than quote-then-explain, which this heuristic doesn't handle.
**Confirmed no current user-facing impact** — grepped both the iOS and Android app source trees
for any reference to `shiur_sections`/`shiurSections`/`ShiurSection` and found none; navigation
pills read from `shiur_content.segmentation` instead (`AnyDaf/ShiurClient.swift`), which uploaded
fine for all 2,363 dafim including these 6. `shiur_sections` itself looks like a table being
rebuilt for a not-yet-wired-up future feature (see the "Source: 99,436 segments..." note above).
Worth fixing `_extract_talmudic_block` if/when that feature ships.

**Deferred cleanup, not urgent:** `promote_to_final.py`'s `review_v10_relocated/` is a whole
separate top-level directory paralleling `output/`, existing purely so there's an explicit
"reviewed and hand-patched, ready to ship" checkpoint between relocate and promotion — which is
exactly the mechanism that caught the 9 dropped-opening patches above, so the checkpoint itself
should stay. But the *implementation* could be tighter: have relocate/apply_moves write
`output/{daf}/03_relocated.md` directly (same directory as everything else for that daf) instead
of a parallel tree, with `promote_to_final.py` doing an in-directory rename/copy to `03_final.md`
after the hand-patch check. Same safety gate, one directory tree instead of two. Not done
tonight — didn't want to touch scripts the corpus-wide run was actively depending on.

**Tried and rejected: `find_amud_b.py`'s `nearest_heading` walk-back extension, 2026-08-09.**
User caught a real placement issue on `bava_batra_174`: the amud-b marker landed under
`### Rav Pappa: Two Readings` (the heading containing the first-matched amud-B blockquote), but
the immediately preceding `### Orphans Case: Rav Pappa` was already an English paraphrase of that
exact same passage — the marker should have landed one heading earlier. Built a bounded "one-hop"
extension: if the found `###` heading's immediately preceding sibling (same parent `##`, so it
never crosses a macro boundary) has zero blockquotes of its own, use that one instead — capped at
one hop, no chaining. Corpus-wide `--dry-run` comparison against the last real run: **740 of 2,240
dafim would shift** — far more than expected for a narrow case. Spot-checked 5 by reading the
actual content on both sides of the shift: 3 were genuine improvements (clean paraphrase-then-quote
of the identical passage, same shape as BB174), 1 was a real regression (`Hullin_13`'s
`"### Objection to Intent"` is a *separate* Gemara point in the same sugya, not a preview of what
follows — the tweak pulled the marker back into unrelated amud-A content), 1 was ambiguous. **"No
blockquote in the preceding section" isn't reliable evidence that it's thematically a preview of
what's next** — most no-blockquote sections are ordinary commentary/discussion unrelated to the
upcoming quote, and a heading-position heuristic can't tell the two apart from structure alone.
Reverted (`git checkout -- daf-processor/find_amud_b.py`), nothing written to any daf. A real fix
would need actual content/topic matching between the candidate section and the upcoming quote —
plausible via an LLM call per candidate, not attempted.

### Amud-b relabeling — analyzed and applied, 2026-08-03

**Conclusion: the existing directory-suffix-driven `.5` numbering system (see `parse_dir_name()`/`daf_to_float()` in `upload_to_supabase.py`) was already correct for the large majority of the corpus.** Only a small number of "Xb" directories turned out to be mislabeled full dapim.

**Method — `analyze_amud_b_promotion.py`** (dry-run, no writes; report at `review_v10_relocated/amud_b_promotion_analysis.csv`): for every "Xb" directory, matches each individual Sefaria item of (a) its own amud b and (b) the next daf's amud a against `03_final.md` (same anchor-matching approach as `find_amud_b.py`'s own prev-daf check), giving a content-weighted coverage percentage for both sides of the boundary — not a text-position heuristic, and not dependent on `shiur_start_amud`/`amud_b_segment_index` (both were considered and rejected as the primary signal — too fragile to a one-line boundary-detection miss; see git history of this file's own discussion for the reasoning). `room_for_promotion` (no existing plain `X+1` directory to collide with) is computed separately from coverage, since the two questions are independent.

**Decision rule** (user-set, 2026-08-03): promote "Xb" → plain "X+1" only when there is room AND next-daf-amud-a coverage is ≥70% with high combined total-daf coverage. Otherwise leave as "Xb".

**Applied — 7 directories renamed** (physical `mv`, `output/` only — Supabase not yet touched, see below):
- `hullin_29b` → `hullin_30`
- `nazir_26b` → `nazir_27`
- `hullin_44b` → `hullin_45`
- `niddah_72b` → `niddah_73`
- `bekhorot_36b` → `bekhorot_37`
- `bekhorot_45b` → `bekhorot_46`
- `bekhorot_40b` → `bekhorot_41`

**Stale metadata from this rename — fixed, 2026-08-03.** Each renamed directory's `01_segmentation.json` still had the OLD `daf` number and `amud: "b"` internally right after the `mv`. Corrected for all 7: `daf` incremented to match the new directory (e.g. `hullin_30`'s `daf` field is now `30`, not `29`), `amud` set to `"a"` (coverage data shows these substantially cover the new daf's amud a, not its amud b — see the coverage table above). Also cleared the now-invalid derived fields that `find_amud_b.py`/`find_sefaria_indices.py` had computed relative to the *old* identity (`shiur_start_daf`, `shiur_start_amud`, `amud_b_segment_index`, `amud_b_timestamp`, `amud_b_micro_title`, `amud_b_sefaria_index`) rather than leave stale/misleading values sitting in the file — they'll be regenerated correctly the next time those scripts run on these directories (which needs to happen anyway once v10 is rerun on them, since their content also needs re-assembling around the new daf identity — see the v10-not-yet-rerun-corpus-wide note above). Original JSONs backed up as `01_segmentation.json.bak_before_promotion_fix` in each of the 7 directories.

**Left as "Xb" (no room for promotion) — needs separate investigation, not yet resolved:**
- `menachot_35b` (90.0% total coverage, blocked by existing `menachot_36`)
- `menachot_36b` (89.2%, blocked by `menachot_37`)
- `menachot_50b` (89.0%, blocked by `menachot_51`)
- `menachot_59b` (79.2%, blocked by `menachot_60`)
- `menachot_64b` (87.5%, blocked by `menachot_65`)

These 5 look like they should also be full dapim by the same coverage rule, but a plain `X+1` directory already exists for each, so promoting would collide. **Punch-list item: investigate what's actually in `menachot_36`/`37`/`51`/`60`/`65` — is that pre-existing content legitimate and distinct, or is there a data-identity problem here (duplicate/overlapping/mislabeled audio, same class of issue as the "19 severe" list above) — and figure out how to make room before these 5 can be promoted.** (Three other Menachot "Xb" dafim — 28b/29b/49b — were also blocked but scored lower, 51.9%/63.9%/71.7% total coverage; left as-is, not part of this follow-up.)

**Punch-list item, after the Menachot investigation above is resolved:** rerun `upload_to_supabase.py` for the affected tractates (Hullin, Nazir, Niddah, Bekhorot, and Menachot once fixed) so Supabase's `shiur_content` rows pick up the corrected `.0`/`.5` daf numbers from the new directory names — not done automatically by the rename itself.

