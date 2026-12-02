#!/usr/bin/env python3
"""The Hebrew/Aramaic forms each glossary term takes in its daf's text, so the site can underline the term in the
Hebrew and on the daf page (Settings → Text → Links in the text). A term's own Hebrew (קנין חצר) is often a name for a
concept the Gemara never writes as such (it says חצרו של אדם קונה לו), so for each daf the model lists, per term, the
words of this text that express it, copied as they stand. Forms not found in the text are dropped locally.

One Batch request per daf (Sonnet 5, effort low); the input is the daf's Hebrew lines and its terms (key terms and the
"all terms" list, from every outline version on the site). Output: outline/term_forms/<daf>.json {term: [forms]}.

    venv/bin/python -u term_forms_pass.py --site [--dry-run]     # every daf with an outline on the preview site
    venv/bin/python -u term_forms_pass.py --site --merge-only    # re-read saved replies
"""
import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env", override=True)

HERE = Path(__file__).parent
SITE = HERE.parent / "AnyDafWeb" / "site"
OUT = HERE / "outline" / "term_forms"
STATE = OUT / ".batch.json"
MODEL = "claude-sonnet-5"
PRICE = (1.5, 7.5)            # batch, per million input / output tokens
POLL = 30

SYSTEM = """You help link a Talmud study site's glossary to the Gemara text. You get one daf's Hebrew/Aramaic text, line by line, and its glossary terms (a transliterated name, the term's Hebrew, and a short definition).

For each term, list the words of this text that express that term, so a reader tapping them sees the term's entry. Copy each form exactly as it stands in the text, letters only (no vowel points), one to four words long. Include:
- the term's own Hebrew where it appears (שכחה), with any prefix or suffix it carries here (בשכחה, שכחתו);
- the words the Gemara uses for the concept when it doesn't use the term's name: for "kinyan chatzer" (קנין חצר), the forms of חצר that speak of a courtyard acquiring (חצרו, חצירה, חצר קונה), not every courtyard mentioned in passing.
List each distinct form once. Leave out forms that are only an ordinary use of a common word with no link to the term. If the term never appears in this text, give an empty list.

Return only JSON, no prose: {"<term exactly as given>": ["form", ...], ...} with every term you were given."""


def plain(t):
    return re.sub(r"[֑-ׇ]", "", t or "")


def site_dafim():
    """{base daf key: {"items": the main version's lines, "terms": union of terms across versions}}"""
    idx = json.loads((SITE / ".dafim.json").read_text(encoding="utf-8"))
    by = defaultdict(list)
    for x in idx:
        m = x.get("mark")
        by[x["key"][: -len(m) - 1] if m else x["key"]].append(x["key"])
    out = {}
    for base, keys in sorted(by.items()):
        terms, items = {}, None
        for k in keys:
            if k.endswith("_HE"):
                continue
            d = json.loads((SITE / "data" / f"{k}.json").read_text(encoding="utf-8"))
            if items is None or k == base or k.endswith("_M"):
                items = d.get("items") or items
            for t in d.get("keyTerms") or []:
                if t.get("from") or not t.get("hebrew"):
                    continue
                terms.setdefault(t["term"], {"term": t["term"], "hebrew": plain(t["hebrew"]), "definition": (t.get("definition") or "")[:200]})
        if items and terms:
            out[base] = {"items": items, "terms": list(terms.values())}
    return out


def prompt(d):
    lines = "\n".join(f"{it['l']}: {plain(it['he'])}" for it in d["items"])
    terms = "\n".join(json.dumps(t, ensure_ascii=False) for t in d["terms"])
    return f"The text:\n{lines}\n\nThe terms:\n{terms}"


def merge(base, d, text):
    j = json.loads(text[text.find("{"): text.rfind("}") + 1])
    corpus = " ".join(plain(it["he"]) for it in d["items"])
    corpus = re.sub(r"[^א-ת'\"\s]", " ", corpus)
    corpus = " " + re.sub(r"\s+", " ", corpus) + " "
    known = {t["term"] for t in d["terms"]}
    out, dropped = {}, 0
    for term, forms in j.items():
        if term not in known or not isinstance(forms, list):
            continue
        keep = []
        for f in forms:
            f = re.sub(r"\s+", " ", plain(str(f))).strip()
            if f and f not in keep and f" {f} " in corpus:
                keep.append(f)
            elif f:
                dropped += 1
        if keep:
            out[term] = keep
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{base}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(out), sum(len(v) for v in out.values()), dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    a = ap.parse_args()
    dafim = site_dafim()
    chars = sum(len(prompt(d)) for d in dafim.values())
    print(f"{len(dafim)} dafim, {sum(len(d['terms']) for d in dafim.values())} terms, ~{chars // 3:,} input tokens")
    if a.dry_run:
        return
    raw = OUT / "raw"
    if not a.merge_only:
        client = anthropic.Anthropic()
        if STATE.exists():
            bid = json.loads(STATE.read_text())["id"]
        else:
            # thinking off: a listing task, and with it on the model spent its whole budget thinking and wrote nothing
            # (first run, 2026-12-02: 36 of 41 empty replies, $1.53)
            todo = {b: d for b, d in dafim.items() if not (raw / f"{b}.txt").exists() or not (raw / f"{b}.txt").read_text().strip()}
            print(f"{len(todo)} dafim to (re)run", flush=True)
            reqs = [{"custom_id": base, "params": {"model": MODEL, "max_tokens": 8000, "thinking": {"type": "disabled"},
                     "system": SYSTEM, "messages": [{"role": "user", "content": prompt(d)}]}} for base, d in todo.items()]
            bid = client.messages.batches.create(requests=reqs).id
            OUT.mkdir(parents=True, exist_ok=True)
            STATE.write_text(json.dumps({"id": bid}))
            print("submitted", bid, flush=True)
        while True:
            b = client.messages.batches.retrieve(bid)
            c = b.request_counts
            print(f"  {b.processing_status}: succeeded={c.succeeded} processing={c.processing} errored={c.errored}", flush=True)
            if b.processing_status == "ended":
                break
            time.sleep(POLL)
        raw.mkdir(parents=True, exist_ok=True)
        tin = tout = 0
        for r in client.messages.batches.results(bid):
            if r.result.type != "succeeded":
                print("  failed:", r.custom_id, r.result.type)
                continue
            m = r.result.message
            tin += m.usage.input_tokens
            tout += m.usage.output_tokens
            if m.stop_reason == "max_tokens":
                print("  cut off:", r.custom_id)
            (raw / f"{r.custom_id}.txt").write_text(next((x.text for x in m.content if x.type == "text"), ""), encoding="utf-8")
        STATE.unlink()
        print(f"usage: in {tin:,} out {tout:,}  ~${(tin * PRICE[0] + tout * PRICE[1]) / 1e6:.2f}")
    for base, d in dafim.items():
        f = raw / f"{base}.txt"
        if not f.exists():
            continue
        try:
            n, k, dr = merge(base, d, f.read_text(encoding="utf-8"))
            print(f"  {base:18s} {n:2d} terms found, {k:3d} forms" + (f", {dr} not in the text" if dr else ""))
        except Exception as e:
            print(f"  {base}: {e}")


if __name__ == "__main__":
    main()
