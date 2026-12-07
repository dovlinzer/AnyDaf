# AnyDaf — Project Guide

AnyDaf is a Talmud study project: iOS (Swift/SwiftUI) and Android (Kotlin/Compose) apps that must be kept in sync for
every feature; the shiur-processing pipeline (`daf-processor/`); and the Illustrated Talmud website (`AnyDafWeb/`,
italmud.com), with its study outlines, charts, illustrations and sugya diagrams.

This file is kept short on purpose: it is loaded on every turn. The detail lives in `docs/claude/`. **Before working in
an area, read its file below** (only that one), then go straight to the files it names.

| Area | Read | Covers |
|---|---|---|
| iTalmud website | `docs/claude/italmud-web.md` | app.html, the renderer, layouts and windows, sugya diagrams, print/export, read aloud, help and tour, demo video, measures reference, cross-references, sages chart, games, the preview site |
| Study aids pipeline | `docs/claude/study-aids-pipeline.md` | the outline pass (prompt rules, models, costs, author's review findings), transliteration, key terms, saved Bavli text, page layout (live text), Hebrew outlines, A/B test, sages pilot |
| Shiur pipeline | `docs/claude/pipeline.md` | passes 1–3, v10 Sefaria-first assembly and its bug history, title passes, corpus cleanups, upload_to_supabase |
| Corpus push (2026-08) | `docs/claude/corpus-push.md` | the corpus-wide v10 run log and checklist, hand-patches, amud-b relabeling |
| Apps | `docs/claude/apps.md` | iOS/Android key files, iPad layout, pickers, settings, audio/shiur decoupling, dedications, text navigation, known pitfalls, resources tab, audio tagging |
| AskAnyDaf / AskYCTorah | `docs/claude/ask-projects.md` | the knowledge-base designs (shelved / planned) |

Design docs for the website: `AnyDafWeb/DESIGN.md`, `GAMES.md`, `SAGES.md`, `GLOSSARY.md`, `RESOURCES.md` (future daf
resources, overview charts), `SESSION_LOG.md` (dated index of past sessions). Running checklist: `TODO.md`.
Mishnah site: `AnyMishnahWeb/CLAUDE.md`.
Older notes and code comments that cite "CLAUDE.md" and a section name mean that section, now in one of the
`docs/claude/` files (grep for the heading; every line was moved unchanged on 2026-12-07).

> **Maintenance note for Claude:** after a session that changes how something works, update the right file in
> `docs/claude/` (not this one) before finishing, without being asked. Add here only a rule that applies to every
> session. Keep entries short: what is true now and why, not a running log.

## Standing rules

- **Anthropic API:** never run anything that calls the Anthropic API (main.py, any `*_pass.py`) without the author's
  authorization for that run, stating what runs and roughly how many calls. Jobs under $1 are pre-approved (run and
  report). **Default to the Batch API** (50% cheaper); `--no-batch` only when the author asks for speed and accepts the cost.
- **ElevenLabs credits** (read aloud): report the character count before a large run.
- **Commit, push and deploy without asking** once a change is done and tested: commit, `git push`, then
  `vercel deploy --prod --yes` from `AnyDafWeb/site`. Prune the oldest deployment **by its explicit URL** (never pipe
  `vercel ls` into `vercel rm`); keep the latest two. Check the site loads.
- **Spelling: American everywhere** readers see (color, center, defense, judgment, gray, toward): the site, apps, and
  everything the passes generate; not Sefaria's own text. `daf-processor/american_spelling.py` has the list (`BRITISH`),
  the prompt line (`RULE`, spliced into prompts as `{AMERICAN}`), `british()` to flag and `americanize()` to fix. Any new
  pass that writes English for readers splices in `RULE` and runs `british()` on its output.
- **No "the" before rabbis or works**: "Rambam and Shulchan Arukh", never "the Rambam".
- **Source first:** halakhic and Talmudic content comes from the cited sources, never from memory; flag anything that isn't.
- **Model choice:** the least expensive model that can do the task (Haiku for classification, Sonnet by default, Opus only
  when justified).
- Use `daf-processor/` (never `old-dp/`); run its scripts with `daf-processor/venv/bin/python`.

## Navigating

1. Map the request to an area above and read that file's relevant section; most tasks touch one or two files it names.
2. Read only those files. Targeted grep inside a known file is fine.
3. Search broadly only when the right file isn't clear, and ask the author first before a full scan.
4. Debugging an app crash: ask the author to run it from Xcode with the debugger and share the message.

## Website quick reference (details in `docs/claude/italmud-web.md`)

- Build: from `AnyDafWeb/prototype`, `xargs python build_prototype.py --out ../site --feedback --dafim < site_dafim.txt`
  (daf-processor's venv). `--page-only` rebuilds only the page (~1 s) and reuses the last full build's dafim; data files
  (`site/data/*.json`) change only on a full build. The default daf list is the 12 test dafim: always pass `site_dafim.txt`.
- Local preview: launch config "anydaf-site-local" (port 7830). The browser caches data files; reload with a query string.
- Shared renderer: `AnyDafWeb/renderer/outline-renderer.{js,css}`; games: `renderer/games.{js,css}`; sprite:
  `daf-processor/outline/sprite.svg`; measures and sages kits live in `AnyMishnahWeb/reference-kit/` (edit there only).

## Repository layout

```
AnyDaf/
  AnyDaf/                 iOS app (Swift/SwiftUI)
  android/app/src/main/   Android app (Kotlin/Compose): data/api, data/prefs, model, ui, viewmodel
  daf-processor/          shiur pipeline, outline/diagram/key-term passes, page layout, xrefs, read-aloud audio
    outline/              outlines, diagrams, glossary, sages, overview charts, sprite, results/
  AnyDafWeb/              iTalmud website: prototype/ (app.html, build_prototype.py), renderer/, site/ (built,
                          deployed), guide/, demo-video/
  AnyMishnahWeb/          iMishna website (its own CLAUDE.md)
  docs/claude/            the detailed notes this file points to
  dedication-form.html    admin tool for dedication rows (dedications: docs/claude/apps.md)
```
