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
MODELS = {"opus": ("claude-opus-5-5", (2.5, 12.5)), "sonnet": ("claude-sonnet-5-5", (1.5, 7.5)), "haiku": ("claude-haiku-5-5", (0.5, 2.5))}   # batch $/M in, out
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
            if hwords(p) > 2 or re.search(r";\W*$", p):   # a clause ending in ";" stands on its own (אֲבָל בְּדַקָּה;)
                continue
            ends = re.search(r"[.?!]\W*$", p)   # ends a sentence: joins the one before; ":" introduces what follows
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
- Every piece must contain at least one bold word: each Hebrew phrase is translated by some bold words, and those words belong to its piece. Never give a phrase a piece of plain words only; if the English puts an explanation or connective ("All the more so, if one") before a phrase's bold words, that explanation goes with the phrase it introduces, not with the phrase before it.
- Each piece holds the translation of all of its phrase's words, so it normally has at least as many bold words as the phrase has Hebrew words. A piece with far fewer bold words than its phrase has words is a sign the division is off by a phrase.
- One bold run often covers two or more phrases ("**sold the forelegs he has not sold the head.**" translates מָכַר אֶת הָרַגְלַיִם – and לֹא מָכַר אֶת הָרֹאשׁ.). Cut inside the run, at the word where the next phrase's translation begins ("sold" | "he has not sold"); never shift a phrase's bold words onto its neighbor to keep a run whole.
- When a phrase's Hebrew goes on after a question mark (מִי נִתְאַנָּה? מוֹכֵר.), its piece must also include the English that follows the question (the answer: "**who was exploited?** **The seller.**").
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


# A card explains its phrase, so a piece ends with the phrase's own translation: the translator's explanation after its
# last bold word is dropped (author, 2026-12-04), except a short tail that finishes the sentence ("to take an oath.")
# or one after a dangling word ("administer three oaths to ...").
DANGLE = set("to from of the a an if that this also and or but as in on for with by at say said says when which who whose would will is are was be not his her their its one he she they".split())
def trim(en, maxw=8):
    k = en.rfind('**')
    if k < 0: return en
    keep, tail = en[:k+2], en[k+2:]
    if not tail.strip(): return en
    bare = re.sub(r'\*', '', keep).rstrip()
    last = re.sub(r'\W', '', bare.split()[-1].lower()) if bare.split() else ''
    m0 = re.match(r'\s*,\s*([^,.;?!]{0,25}[?.!])\s*$', tail)
    if m0 and len(m0.group(1).split()) <= 3: return en          # ", mean?"
    if re.search(r'[.?!,;:]["”’]?$', bare) or re.match(r'\s*(,|;|—|–|\(|i\.e\.)', tail):
        return keep
    m = re.search(r'(,\s*i\.e\.|;|\s[–—]\s|[.?!:](?=\s|$)|,\s)', tail)
    part = tail[:m.end()].rstrip() if m else tail
    if m and (m.group(1).startswith(',') or m.group(1).strip() in ('–', '—', ';')): part = tail[:m.start()]
    lim = 15 if last in DANGLE else maxw
    return keep + part if len(part.split()) <= lim else keep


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
    if any("**" not in p for p in pieces):   # every phrase needs its literal translation
        return None
    for h, p in zip(it["ph"], pieces):       # far fewer bold words than Hebrew ones: the piece lacks part of its phrase
        if sum(len(b.split()) for b in re.findall(r"\*\*(.+?)\*\*", p)) < 0.6 * hwords(h):
            return None
        # Hebrew that goes on after a question (מִי נִתְאַנָּה? מוֹכֵר.): its answer must come after the English question too
        if re.search(r"\?\W*\s+\S*[א-ת]", h) and "?" in p and "**" not in p[p.rfind("?"):]:
            return None
    return [{"he": h, "en": trim(e), "full": e} for h, e in zip(it["ph"], pieces)]


def answers(raw, cid):
    """{line: starts} from a request's reply and its retries (later retries win)."""
    out = {}
    for f in sorted(raw.glob(f"{cid}.txt")) + sorted(raw.glob(f"{cid}__r*.txt"), key=lambda f: int(f.stem.rsplit("__r", 1)[1])):
        t = f.read_text(encoding="utf-8")
        objs, dec, i = [], json.JSONDecoder(), 0   # the reply's JSON objects; a reply that corrects itself sends a second
        while (i := t.find("{", i)) >= 0:
            try:
                o, j = dec.raw_decode(t, i)
                objs.append(o)
                i = j
            except ValueError:
                i += 1
        objs = [o for o in objs if isinstance(o, dict)]
        if not objs:
            print("  unreadable:", f.stem)
        for o in objs:
            out.update({re.sub(r"^Line\s+", "", k): v for k, v in o.items()})
    return out


def merge_all(todo, raw):
    res, failed = defaultdict(dict), defaultdict(list)
    ok = nul = bad = 0
    for cid, (base, lines) in todo.items():
        if not (raw / f"{cid}.txt").exists():
            continue
        j = answers(raw, cid)
        for it in lines:
            v = j.get(it["l"])
            m = merge_line(it, v) if v is not None else None
            if m:
                res[base][it["l"]] = m
                ok += 1
            else:
                nul += v is None
                bad += v is not None
                failed[cid].append(it)
    return res, ok, nul, bad, failed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=list(MODELS), default="sonnet")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    ap.add_argument("--retry", action="store_true", help="ask again only for the lines whose answers failed the checks")
    ap.add_argument("--retry-model", choices=list(MODELS), help="with --retry: ask this model instead (answers kept with --model's)")
    ap.add_argument("--every", type=int, default=1, help="pilot on every Nth sample daf (1 = all)")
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
            if a.retry:
                _, _, _, _, failed = merge_all(todo, raw)
                if a.retry_model:
                    model, price = MODELS[a.retry_model]
                n = len(list(raw.glob("*__r*.txt")))
                reqs = [{"custom_id": f"{cid}__r{n + 1}", "params": {**{k: v for k, v in next(r for r in reqs if r["custom_id"] == cid)["params"].items()
                                                                          if not (k == "thinking" and a.retry_model == "opus")},
                         "messages": [{"role": "user", "content": prompt(lines)}], "model": model,
                         **({"max_tokens": 16000} if a.retry_model == "opus" else {})}} for cid, lines in failed.items()]
            else:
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

    res, ok, nul, bad, failed = merge_all(todo, raw)
    for base, d in res.items():
        (out_dir / f"{base}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{ok} lines divided, {nul} left whole by the model, {bad} invalid replies")


if __name__ == "__main__":
    main()
