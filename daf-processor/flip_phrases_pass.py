#!/usr/bin/env python3
"""Phrase-sized flip cards: each Gemara line split into phrases at Davidson's Hebrew punctuation, with the English
divided to match, so a double-click on the daf page can turn over one phrase instead of the whole line.

Hebrew (local, no API): split after , . : ; ? ! and at a dash (– —). A phrase of one or two words joins a neighbor:
the phrase before it when it ends a sentence (. : ? !), else the phrase after it (author, 2026-12-04:
"וּמְעַשְּׂרָן, וְהֵן שֶׁלּוֹ." is one phrase).

English (Batch API): the model gets each line's Hebrew phrases and Davidson's English as numbered words, and returns
the word number where each phrase's English starts. The pieces are cut locally from Davidson's own words, so nothing
can be lost or reworded; **bold** and *italic* are closed and reopened at the cuts. A line the model can't divide in
order (null) keeps the whole-line card.

    venv/bin/python -u flip_phrases_pass.py --dry-run            # counts and a cost estimate
    venv/bin/python -u flip_phrases_pass.py --model sonnet       # pilot on the site's sample dafim
    venv/bin/python -u flip_phrases_pass.py --model haiku
    venv/bin/python -u flip_phrases_pass.py --model sonnet --merge-only

Output: outline/flip_phrases/<model>/<daf>.json {label: [{"he": phrase, "en": piece}, ...]}
"""
import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SITE = HERE.parent / "AnyDafWeb" / "site"
OUT = HERE / "outline" / "flip_phrases"
MODELS = {"sonnet": ("claude-sonnet-5-5", (1.5, 7.5)), "haiku": ("claude-haiku-5-5", (0.5, 2.5))}   # batch $/M in, out
POLL = 30

NIKUD = re.compile(r"[֑-ׇ]")
WORD = re.compile(r"[א-ת]")


def hwords(p):
    return sum(1 for w in p.split() if WORD.search(w))


def split_he(he):
    """Davidson's Hebrew -> phrases, punctuation kept at the end of each."""
    he = re.sub(r"\s+", " ", he).strip()
    parts = re.split(r"(?<=[,.:;?!])\s+|\s+(?=[–—]\s)", he)
    ph = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if re.fullmatch(r"[–—]", p) or (re.match(r"[–—]\s", p) and ph):   # a dash ends the phrase before it
            d, rest = p[0], p[1:].strip()
            ph[-1] += " " + d
            if rest:
                ph.append(rest)
            continue
        ph.append(p)
    # short phrases join a neighbor
    changed = True
    while changed and len(ph) > 1:
        changed = False
        for i, p in enumerate(ph):
            if hwords(p) > 2:
                continue
            ends = re.search(r"[.:?!]\W*$", p)
            if (ends and i > 0) or i == len(ph) - 1:
                ph[i - 1] = ph[i - 1] + " " + p
            else:
                ph[i + 1] = p + " " + ph[i + 1]
            del ph[i]
            changed = True
            break
    return ph


def site_items():
    """{base daf: items of its main English version}"""
    idx = json.loads((SITE / ".dafim.json").read_text(encoding="utf-8"))
    by = defaultdict(list)
    for x in idx:
        m = x.get("mark")
        by[x["key"][: -len(m) - 1] if m else x["key"]].append(x["key"])
    out = {}
    for base, keys in sorted(by.items()):
        keys = [k for k in keys if not k.endswith("_HE")]
        pick = next((k for k in keys if k == base or k.endswith("_M") or k.endswith("_Example")), keys[0] if keys else None)
        if not pick:
            continue
        d = json.loads((SITE / "data" / f"{pick}.json").read_text(encoding="utf-8"))
        out[base] = [it for it in d.get("items") or [] if it.get("he") and it.get("en")]
    return out


SYSTEM = """You align the Babylonian Talmud's Hebrew/Aramaic with its English translation (the William Davidson Koren edition), phrase by phrase, for flip cards on a study site.

For each line you get the Hebrew already divided into numbered phrases, and the English translation as numbered words. In the English, words in **bold** translate the Hebrew literally; plain words are the translator's added explanation.

Divide the English into exactly as many consecutive pieces as there are Hebrew phrases, in order, so that each piece is the English for its phrase. Give the number of the English word where each piece starts: the first is always 0, the numbers rise, and every piece has at least one word.
- Each phrase's piece should contain the bold words that translate it.
- Plain explanatory words go with the phrase they explain: an explanation introducing a phrase goes with that phrase; one that follows and comments on it stays with it.
- A lead-in like "§ The mishna teaches:" or "The Gemara answers:" goes with the first phrase it introduces.
If the English puts the phrases' translations in a different order, so that no division into consecutive pieces in the Hebrew's order is right, give null for that line.

Return only JSON, no prose: for every line you were given, an object mapping each Hebrew phrase number to the English word number where its piece starts, or null for the whole line:
{"<line label>": {"1": 0, "2": <start>, "3": <start>, ...} or null, ...}
Give an entry for every phrase number of the line, and no others."""


def en_words(en):
    return en.split()


def prompt(lines):
    out = []
    for it in lines:
        ph = it["ph"]
        ws = en_words(it["en"])
        out.append(f"Line {it['l']}\nHebrew phrases:\n" + "\n".join(f"{i + 1}. {p}" for i, p in enumerate(ph))
                   + "\nEnglish words:\n" + " ".join(f"{i}:{w}" for i, w in enumerate(ws)))
    return "\n\n".join(out)


def balance(pieces):
    """Close ** and * left open at the end of a piece and reopen them at the start of the next."""
    out, carry = [], ""
    for p in pieces:
        p = carry + p
        carry = ""
        b = len(re.findall(r"\*\*", p)) % 2
        rest = re.sub(r"\*\*", "", p)
        i = len(re.findall(r"\*", rest)) % 2
        if b or i:
            close = ("*" if i else "") + ("**" if b else "")
            # close before trailing punctuation-less end
            p = p + close
            carry = ("**" if b else "") + ("*" if i else "")
        out.append(p)
    return out


def merge_line(it, starts):
    ws = en_words(it["en"])
    n = len(it["ph"])
    if isinstance(starts, dict):
        if sorted(starts) != sorted(str(i + 1) for i in range(n)):
            return None
        starts = [starts[str(i + 1)] for i in range(n)]
    if not isinstance(starts, list) or len(starts) != n or starts[0] != 0:
        return None
    if any(not isinstance(s, int) for s in starts) or any(b <= a for a, b in zip(starts, starts[1:])) or starts[-1] >= len(ws):
        return None
    cuts = starts + [len(ws)]
    pieces = balance([" ".join(ws[a:b]) for a, b in zip(cuts, cuts[1:])])
    assert re.sub(r"\*", "", " ".join(pieces)) == re.sub(r"\*", "", " ".join(ws))   # nothing lost or added
    return [{"he": h, "en": e} for h, e in zip(it["ph"], pieces)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=list(MODELS), default="sonnet")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    ap.add_argument("--every", type=int, default=3, help="pilot on every Nth sample daf (1 = all)")
    a = ap.parse_args()
    model, price = MODELS[a.model]
    out_dir = OUT / a.model
    state = out_dir / ".batch.json"

    dafim = site_items()
    dafim = {k: v for i, (k, v) in enumerate(dafim.items()) if i % a.every == 0}
    reqs, todo = [], {}
    nlines = nmulti = 0
    for base, items in dafim.items():
        by_amud = defaultdict(list)
        for it in items:
            it = dict(it, ph=split_he(it["he"]))
            nlines += 1
            if len(it["ph"]) > 1:
                nmulti += 1
                by_amud[it["l"].split(".")[0]].append(it)
        for amud, lines in by_amud.items():
            cid = f"{base}__{amud}"
            todo[cid] = (base, lines)
            reqs.append({"custom_id": cid, "params": {"model": model, "max_tokens": 6000, "thinking": {"type": "disabled" if a.model == "haiku" else "between_tools"},
                         "system": SYSTEM, "messages": [{"role": "user", "content": prompt(lines)}]}})
    chars = sum(len(r["params"]["messages"][0]["content"]) + len(SYSTEM) for r in reqs)
    est_in = chars // 2.5
    est_out = nmulti * 12
    print(f"{len(dafim)} dafim, {nlines} lines, {nmulti} with 2+ phrases, {len(reqs)} requests; "
          f"~{est_in:,.0f} in / ~{est_out:,} out tokens, ~${(est_in * price[0] + est_out * price[1]) / 1e6:.2f} on {model}")
    if a.dry_run:
        for base in list(dafim)[:1]:
            for it in dafim[base][:6]:
                print(it["l"], split_he(it["he"]))
        return

    raw = out_dir / "raw"
    if not a.merge_only:
        import anthropic
        from dotenv import load_dotenv
        load_dotenv(HERE / ".env", override=True)
        client = anthropic.Anthropic()
        if state.exists():
            bid = json.loads(state.read_text())["id"]
        else:
            out_dir.mkdir(parents=True, exist_ok=True)
            reqs = [r for r in reqs if not (raw / f"{r['custom_id']}.txt").exists()]   # only what isn't done
            print(f"submitting {len(reqs)} requests", flush=True)
            bid = client.messages.batches.create(requests=reqs).id
            state.write_text(json.dumps({"id": bid}))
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
        state.unlink()
        cost = (tin * price[0] + tout * price[1]) / 1e6
        print(f"usage: in {tin:,} out {tout:,}  ~${cost:.2f}")
        uf = out_dir / "usage.json"
        prev = json.loads(uf.read_text()) if uf.exists() else {"in": 0, "out": 0, "usd": 0}
        uf.write_text(json.dumps({"in": prev["in"] + tin, "out": prev["out"] + tout, "usd": round(prev["usd"] + cost, 3), "model": model}))

    res = defaultdict(dict)
    ok = nul = bad = 0
    for cid, (base, lines) in todo.items():
        f = raw / f"{cid}.txt"
        if not f.exists():
            continue
        t = f.read_text(encoding="utf-8")
        try:
            j = json.loads(t[t.find("{"): t.rfind("}") + 1])
        except Exception:
            print("  unreadable:", cid)
            bad += len(lines)
            continue
        for it in lines:
            v = j.get(it["l"])
            if v is None:
                nul += 1
                continue
            m = merge_line(it, v)
            if m:
                res[base][it["l"]] = m
                ok += 1
            else:
                bad += 1
    for base, d in res.items():
        (out_dir / f"{base}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{ok} lines divided, {nul} left whole by the model, {bad} invalid replies")


if __name__ == "__main__":
    main()
