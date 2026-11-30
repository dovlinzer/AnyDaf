#!/usr/bin/env python3
"""More terms for a daf: every legal term on it beyond the outline's key terms, for the site's
"Terms: Key terms only / All terms on the daf" setting.

One Batch API request per outline file (Sonnet 5). The model sees the outline, the daf text and the key
terms the outline already has, and returns the OTHER terms a learner meets on the daf, each in one group:
  legal       a legal category, institution or principle that comes up more than in passing
  background  a case, institution or idea from elsewhere that the daf assumes the reader knows
  realia      an object, practice or institution of daily or Temple life the daf needs explained
Hermeneutic rules (kal va'chomer, gezerah shavah ...), measures and coins (the Measures tool covers
them), people, places and Gemara idioms are left out.

Writes outline/results/<daf>/05_more_terms_<tag>.json; build_prototype.py adds them to the daf's terms,
marked `more` with their group.

    venv/bin/python -u more_terms_pass.py --files bava_metzia_3:opus55_medium_v2 ... [--dry-run]
    venv/bin/python -u more_terms_pass.py --files ... --merge-only
"""
import argparse
import json
import re
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from key_terms_pass import SYSTEM_PROMPT as KEY_PROMPT, compact_outline, sefaria_bilingual
from outline_pass import RESULTS, STATE_DIR

load_dotenv(Path(__file__).parent / ".env", override=True)

HERE = Path(__file__).parent
OUTPUT = HERE / "output"
POLL_INTERVAL = 60
GROUPS = ["legal", "background", "realia"]

# the key-terms rules for the fields and the one-entry-per-sense rule, so the two lists read alike
_fields = re.search(r"## Fields\n(.*?)\n\n## Output", KEY_PROMPT, re.S).group(1)
_sense = "\n".join(l for l in KEY_PROMPT.splitlines() if l.startswith("- One entry per sense") or l.startswith("- Opposites"))

SYSTEM_PROMPT = f"""You are adding the rest of the terms for one daf of Talmud in the AnyDaf study app. The daf's outline already has a short list of key terms, the few the sugya turns on. Readers who choose "All terms on the daf" also see every other term a learner meets here and may not know, so they can look it up in one place.

## What to add
Every term on this daf, beyond the key terms you are given, that a learner may need defined, in one of three groups:
- "legal": a legal category, institution, principle or presumption the daf uses (*mamon ha'mutal be'safek*, *derara de'mamona*, *shevu'ah de'rabbanan*, *chenvani al pinkaso*). Include a term the daf uses in passing when a reader would stop at it; leave out ones any learner knows (mitzvah, Shabbat, beit din).
- "background": a case, ruling or idea from elsewhere in the Talmud that the daf assumes the reader knows, named as the Gemara names it (*shenayim she'hifkidu*, the case of two depositors). Say in "definition" what it is and where it comes from in a few words.
- "realia": an object, practice or institution of daily, agricultural or Temple life that the daf needs explained (*lishkat ha'tela'im*, the Chamber of the Lambs).

Leave out: the key terms already listed (and other spellings of them); the hermeneutic rules (kal va'chomer, gezerah shavah, mah ha'tzad, binyan av, kelal u'ferat and the like, which the app covers separately); measures, weights and coins (maneh, zuz, amah: the app's Measures tool covers them); people, including biblical figures; places; books; and the Gemara's idioms (teiku, kashya, ibaya lehu, mai beinaihu, ve'ha tanya). Usually 4-12 terms; fewer is fine, and a daf may have none.

{_sense}

## Fields
The same fields as the key terms, plus "group":
{_fields}
- "group": "legal", "background" or "realia".
"aliases" may be empty when the outline never writes the term; the term still shows in the list.

## Output
Return only a JSON object, no prose before or after:
{{"daf": "<name>", "terms": [ {{"term", "hebrew", "sense", "definition", "on_this_daf", "aliases", "sections", "group"}} ]}}"""


def outline_path(key, tag):
    return RESULTS / key / f"04_outline_{tag}.json"


def out_path(key, tag):
    return RESULTS / key / f"05_more_terms_{tag}.json"


def user_prompt(key, outline):
    d = OUTPUT / key
    text = "\n".join(f"[{lab}] {heb}\n       {eng}" for lab, heb, eng in sefaria_bilingual(d / "sefaria.md"))
    have = "\n".join(f"- {t['term']} ({t.get('hebrew', '')})" for t in outline.get("key_terms") or [])
    return (f"# Daf: {key}\n\n## Key terms the outline already has\n{have or '(none)'}\n\n"
            f"## Study outline\n{compact_outline(outline)}\n\n"
            f"## Gemara text (Hebrew/Aramaic, then Sefaria's English)\n{text}\n\nNow return the other terms.")


def outline_text(outline):
    return compact_outline(outline).lower()


def check(outline, data):
    ids, txt, out, probs = set(), outline_text(outline), [], []

    def walk(ns):
        for n in ns or []:
            ids.add(n["id"]); walk(n.get("children"))
    walk(outline.get("sections"))
    have = {re.sub(r"\W", "", t["term"].lower()) for t in outline.get("key_terms") or []}
    for t in data.get("terms") or []:
        if not t.get("term") or not t.get("definition"):
            probs.append(f"incomplete: {t}"); continue
        if re.sub(r"\W", "", t["term"].lower()) in have:
            probs.append(f"already a key term: {t['term']}"); continue
        t["group"] = t.get("group") if t.get("group") in GROUPS else "legal"
        t["aliases"] = [a for a in t.get("aliases") or [] if a and a.lower() in txt]
        t["sections"] = [s for s in t.get("sections") or [] if s in ids]
        out.append(t)
    return out, probs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="*", default=[], help="key:tag")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    args = ap.parse_args()
    files = [tuple(f.split(":")) for f in args.files]
    files = [(k, t) for k, t in files if outline_path(k, t).exists()]
    load = lambda k, t: json.loads(outline_path(k, t).read_text(encoding="utf-8"))

    if not args.merge_only:
        chars = sum(len(user_prompt(k, load(k, t))) for k, t in files)
        print(f"{len(files)} requests, {chars:,} prompt chars (+ {len(SYSTEM_PROMPT):,} system) with {args.model}")
        if args.dry_run:
            return
        client = anthropic.Anthropic()
        state = STATE_DIR / ".more_terms_batch.json"
        if state.exists():
            bid = json.loads(state.read_text())["batch_id"]
            print(f"Resuming batch {bid}")
        else:
            reqs = [{"custom_id": f"{k}__{t}",
                     "params": {"model": args.model, "max_tokens": 16000, "thinking": {"type": "adaptive"},
                                "output_config": {"effort": args.effort},
                                "system": [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
                                "messages": [{"role": "user", "content": user_prompt(k, load(k, t))}]}}
                    for k, t in files]
            bid = client.messages.batches.create(requests=reqs).id
            state.write_text(json.dumps({"batch_id": bid}))
            print(f"Submitted batch {bid}", flush=True)
        while True:
            b = client.messages.batches.retrieve(bid)
            c = b.request_counts
            print(f"  {b.processing_status}: succeeded={c.succeeded} processing={c.processing} errored={c.errored}",
                  flush=True)
            if b.processing_status == "ended":
                break
            time.sleep(POLL_INTERVAL)
        tin = tout = cr = cw = 0
        for r in client.messages.batches.results(bid):
            key, tag = r.custom_id.split("__")
            if r.result.type != "succeeded":
                print(f"  {r.custom_id}: {r.result.type}"); continue
            msg = r.result.message
            u = msg.usage
            tin += u.input_tokens; tout += u.output_tokens
            cr += u.cache_read_input_tokens or 0; cw += u.cache_creation_input_tokens or 0
            text = next((blk.text for blk in msg.content if blk.type == "text"), "")
            out_path(key, tag).with_suffix(".raw.txt").write_text(text, encoding="utf-8")
        state.unlink()
        print(f"usage: in {tin:,} cache_write {cw:,} cache_read {cr:,} out {tout:,}  "
              f"~${(tin * 1.5 + cw * 1.875 + cr * 0.15 + tout * 7.5) / 1e6:.2f}")

    for k, t in files:
        raw = out_path(k, t).with_suffix(".raw.txt")
        if not raw.exists():
            print(f"  {k} {t}: no result"); continue
        text = raw.read_text(encoding="utf-8")
        terms, probs = check(load(k, t), json.loads(text[text.find("{"): text.rfind("}") + 1]))
        out_path(k, t).write_text(json.dumps(terms, ensure_ascii=False, indent=1), encoding="utf-8")
        g = {x: sum(1 for y in terms if y["group"] == x) for x in GROUPS}
        print(f"  {k:16s} {t:18s} {len(terms)} terms {g}" + "".join(f"\n      ! {p}" for p in probs))


if __name__ == "__main__":
    main()
