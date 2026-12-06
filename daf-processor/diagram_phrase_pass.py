#!/usr/bin/env python3
"""Tie each sugya-diagram box to the phrase of its Gemara line it stands for, so a click on the box marks
that phrase (not the whole line) in the Gemara, the shiur and on the daf page. Many lines hold both a
question and its answer, and two boxes share them.

The phrases are the flip cards' (flip_phrases_pass.py: each line split at Davidson's Hebrew punctuation).
One Batch request per diagram file; Sonnet reads each box beside its line's numbered phrases and gives the
phrase numbers it covers. Writes "ph": [first, last] (1-based) into each box whose answer is less than the
whole line; the file is kept first as *.before_phrases.

    venv/bin/python diagram_phrase_pass.py [--run sample1] [--dry-run] [--merge-only]
"""
import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
DIAG = HERE / "outline" / "diagrams"
PHRASES = HERE / "outline" / "flip_phrases" / "sonnet"
MODEL, PRICE = "claude-sonnet-5-5", (1.5, 7.5)      # batch $/M in, out
POLL = 30


def phrase_index():
    """{tractate prefix: {line label: [(he, en), ...]}} from every daf's phrase file."""
    idx = defaultdict(dict)
    for f in PHRASES.glob("*.json"):
        if f.stem == "usage":
            continue
        pre = f.stem.rsplit("_", 1)[0]
        for l, ph in json.loads(f.read_text(encoding="utf-8")).items():
            if ph:
                idx[pre][l] = [(p["he"], p["en"]) for p in ph]
    return idx


def boxes(o):
    """Every box (a dict with text and a line), in document order."""
    if isinstance(o, dict):
        if isinstance(o.get("line"), str) and o.get("text"):
            yield o
        for v in o.values():
            yield from boxes(v)
    elif isinstance(o, list):
        for v in o:
            yield from boxes(v)


def files(run):
    out = [f for f in sorted((DIAG / "results" / run).glob("*__*.json"))]
    return out + sorted((DIAG / "examples").glob("*.json"))


def daf_of(f, d):
    return d.get("daf") or f.name.split("__")[0].removesuffix(".json")


def todo(run, idx):
    """{custom_id: (file, [(box id, box)], {line: phrases})} for boxes whose line has 2+ phrases."""
    out = {}
    for f in files(run):
        d = json.loads(f.read_text(encoding="utf-8"))
        ph = idx.get(daf_of(f, d).rsplit("_", 1)[0], {})
        bs, lines = [], {}
        for di, dg in enumerate(d.get("diagrams", [])):
            for bi, b in enumerate(boxes(dg)):
                p = ph.get(b["line"])
                if p and len(p) > 1:
                    bs.append((f"d{di + 1}b{bi + 1}", b))
                    lines[b["line"]] = p
        if bs:
            cid = re.sub(r"[^A-Za-z0-9_-]", "_", f"{f.parent.name}__{f.stem}")[:64]
            out[cid] = (f, bs, lines)
    return out


SYSTEM = """You match the boxes of a diagram of a Talmud passage to the words of the Gemara each box stands for.
Each box summarizes one step of the argument (a question, a challenge, an answer, a ruling...) and names the
Gemara line where that step is said. The line is split into numbered phrases (Hebrew, with Davidson's English;
bold = the literal translation). Give, for each box, the run of consecutive phrases where its step is said: a
question box gets the question, the answer box the answer, even when both are on one line.
Give each box its WHOLE step, from the phrase where it begins to the phrase where it ends: an argument, a
reason or a proof is all of its phrases (premise, comparison and conclusion), not only its conclusion; a ruling
attributed to a sage includes the phrase naming him and what he holds. Leave out only phrases that are another
box's step, or that are no part of this one (a framing word like "the Gemara answers" may go with the step it
introduces). When boxes share a line, together they usually cover it with no phrase left over.
Use the whole line when the box covers all of it. Phrase numbers start again at 1 on every line. Reply with JSON
only, two phrase numbers of the box's own line per box and nothing else in the lists, e.g.
{"d1b1": [1, 1], "d1b2": [2, 4], "d2b1": [1, 3]}"""


def prompt(bs, lines):
    out = ["LINES"]
    for l, ph in lines.items():
        out.append(f"\n{l}")
        out += [f"  {i}. {he}  |  {en}" for i, (he, en) in enumerate(ph, 1)]
    out.append("\nBOXES")
    for bid, b in bs:
        who = f" ({b['who']})" if b.get("who") else ""
        he = f"  [quotes: {b['he']}]" if b.get("he") else ""
        out.append(f"{bid}  line {b['line']}  {b.get('kind', '')}{who}: {b['text']}{he}")
    return "\n".join(out)


def parse(raw):
    """{box id: [first, last]}. Read leniently: some replies put the line label in the list unquoted
    ("d1b2": [10b.16, 1, 2]) or give one phrase number; the last one or two whole numbers are the answer."""
    out = {}
    for bid, body in re.findall(r'"(d\d+b\d+)"\s*:\s*\[([^\]]*)\]', raw):
        nums = [int(x) for x in re.findall(r"(?<![\d.a-z])\d+(?![\d.a-z])", body)]
        if nums:
            out[bid] = nums[-2:] if len(nums) >= 2 else [nums[0], nums[0]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="sample1")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    ap.add_argument("--redo", nargs="*", default=[], help="custom ids (or parts of them) to ask again")
    a = ap.parse_args()
    T = todo(a.run, phrase_index())
    out_dir = DIAG / "phrases" / a.run
    raw, state = out_dir / "raw", out_dir / ".batch.json"
    nb = sum(len(bs) for _, bs, _ in T.values())
    print(f"{len(T)} files, {nb} boxes on lines with 2+ phrases")
    if a.dry_run:
        cid = next(iter(T))
        print(prompt(*T[cid][1:])[:3000])
        return
    if not a.merge_only:
        import anthropic
        from dotenv import load_dotenv
        load_dotenv(HERE / ".env", override=True)
        client = anthropic.Anthropic()
        if state.exists():
            bid = json.loads(state.read_text())["id"]
        else:
            out_dir.mkdir(parents=True, exist_ok=True)
            reqs = [{"custom_id": cid, "params": {"model": MODEL, "max_tokens": 4000, "system": SYSTEM,
                     "thinking": {"type": "between_tools"},
                     "messages": [{"role": "user", "content": prompt(bs, lines)}]}}
                    for cid, (f, bs, lines) in T.items()
                    if not (raw / f"{cid}.txt").exists() or any(r in cid for r in a.redo)]
            print(f"submitting {len(reqs)} requests", flush=True)
            bid = client.messages.batches.create(requests=reqs).id
            state.write_text(json.dumps({"id": bid}))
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
            (raw / f"{r.custom_id}.txt").write_text(next((x.text for x in m.content if x.type == "text"), ""), encoding="utf-8")
        state.unlink()
        print(f"usage: in {tin:,} out {tout:,}  ~${(tin * PRICE[0] + tout * PRICE[1]) / 1e6:.2f}")

    part = whole = bad = 0
    for cid, (f, bs, lines) in T.items():
        rp = raw / f"{cid}.txt"
        if not rp.exists():
            continue
        ans = parse(rp.read_text(encoding="utf-8"))
        d = json.loads(f.read_text(encoding="utf-8"))
        # the same boxes, in the same order, in a fresh read of the file
        ph_idx = {b["line"]: len(lines[b["line"]]) for _, b in bs}
        # some replies number the phrases on from line to line (the prompt lists the lines in this order)
        offs, t = {}, 0
        for l, p in lines.items():
            offs[l] = t
            t += len(p)
        # a reply counts on through the lines if its answers fit the line they're on only that way
        fit = lambda v, l, o: 1 <= v[0] - o <= v[1] - o <= len(lines[l])
        plain = sum(fit(ans[i], b["line"], 0) for i, b in bs if i in ans)
        cum = sum(fit(ans[i], b["line"], offs[b["line"]]) for i, b in bs if i in ans) > plain
        k = 0
        for di, dg in enumerate(d.get("diagrams", [])):
            for bi, b in enumerate(boxes(dg)):
                b.pop("ph", None)
                v = ans.get(f"d{di + 1}b{bi + 1}")
                n = ph_idx.get(b["line"])
                if not n or v is None:
                    continue
                if isinstance(v, list) and len(v) == 2:
                    if cum:                               # counted on from the earlier lines
                        o = offs.get(b["line"], 0)
                        v = [v[0] - o, v[1] - o]
                    if 1 <= v[0] <= n < v[1]:
                        v = [v[0], n]                     # runs on into the next line: to this line's end
                if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) for x in v) and 1 <= v[0] <= v[1] <= n):
                    bad += 1
                    continue
                if v == [1, n]:
                    whole += 1
                else:
                    b["ph"] = v
                    part += 1
                k += 1
        bak = f.with_name(f.name + ".before_phrases")
        if not bak.exists():
            bak.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{part} boxes tied to part of their line, {whole} to the whole line, {bad} invalid answers")


if __name__ == "__main__":
    main()
