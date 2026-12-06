#!/usr/bin/env python3
"""Say, for each box in a sugya diagram's column, which earlier box of that column it responds to, so the site can
draw the column as a thread (each reply indented under the box it answers). The renderer otherwise guesses from
the kinds (a deflection answers the nearest proof above it, a defense the nearest challenge, the rest the head),
and that guess is wrong where a challenge attacks a deflection, or a "defense" defends against no challenge.

Columns: the tries of search / answers / contradiction (head = the try's answer) and the positions of contest
(head = the position). One Batch request per diagram file; Sonnet reads each column and answers, per box, the
box it responds to and, only where the kind is plainly wrong, a better kind from the existing list.
Writes "re": <index of the target in its column, 0 = the head> into each step (and "kind" where changed, the old
one kept as "kind_was"); the file is kept first as *.before_targets.

    venv/bin/python diagram_target_pass.py [--run sample1] [--dry-run] [--merge-only]
"""
import argparse
import json
import re
import time
from pathlib import Path

HERE = Path(__file__).parent
DIAG = HERE / "outline" / "diagrams"
MODEL, PRICE = "claude-sonnet-5-5", (1.5, 7.5)      # batch $/M in, out
POLL = 30
KINDS = ["proof", "reasoning", "challenge", "defense", "deflection", "answer", "question", "statement", "assumption", "shift", "refuted"]


def files(run):
    return sorted((DIAG / "results" / run).glob("*__*.json")) + sorted((DIAG / "examples").glob("*.json"))


def columns(d):
    """[(column id, [head, step, step...]), ...] for one diagram."""
    if d.get("shape") in ("search", "answers", "contradiction"):
        return [(i, [t.get("answer")] + list(t.get("steps") or [])) for i, t in enumerate(d.get("tries") or d.get("answers") or [])]
    if d.get("shape") == "contest":
        return [(i, [p.get("position")] + list(p.get("steps") or [])) for i, p in enumerate(d.get("positions") or [])]
    return []


def boxtxt(b):
    who = f" ({b['who']})" if b.get("who") else ""
    src = f" [from a {b['source']}]" if b.get("source") in ("mishnah", "baraita", "verse") else ""
    return f"{b.get('kind', 'statement')}{who}{src}: {b.get('text', '')}"


def prompt(dd):
    out = []
    for di, d in enumerate(dd, 1):
        cols = [(ci, bs) for ci, bs in columns(d) if len(bs) > 1 and bs[0]]
        if not cols:
            continue
        out.append(f"\nDIAGRAM d{di}: {d.get('title', '')}")
        if d.get("context"):
            out.append(f"  context: {d['context'].get('text', '')}")
        q = d.get("question") or d.get("source")
        if q:
            out.append(f"  {q.get('kind', 'question')}: {q.get('text', '')}")
        for ci, bs in cols:
            out.append(f"  column d{di}c{ci + 1}")
            for bi, b in enumerate(bs):
                out.append(f"    d{di}c{ci + 1}b{bi} {'(HEAD) ' if bi == 0 else ''}{boxtxt(b)}")
    return "\n".join(out)


SYSTEM = f"""You read diagrams of Talmudic arguments. Each column starts with a HEAD (an answer to the sugya's question, or a
position) and then lists, in the Gemara's order, the steps that test it: proofs, challenges, defenses, deflections,
answers. For every step after the head, say which earlier box IN THE SAME COLUMN it responds to:
- a proof or challenge is usually aimed at the head, but may target a later box (a challenge to a deflection, a
  proof for a defense);
- a deflection turns aside a proof; a defense answers a challenge; an answer answers a question or challenge;
- give the box it actually engages, judged from the content, not just the nearest one above.
Also, only where a step's kind is plainly wrong for what it does, give a better kind from: {", ".join(KINDS)}.
Kinds: "proof" is support from a source (a Mishnah, baraita, verse or a sage's teaching); "reasoning" is a logical
argument backing a claim with no source ("if he meant X he would not need to say so, so he means Y"); "defense"
only answers a challenge. So a "defense" or "proof" that is really an argument from logic, with no challenge before
it, is "reasoning".
Reply with JSON only: {{"d1c1b2": {{"re": "d1c1b1"}}, "d1c1b3": {{"re": "d1c1b0", "kind": "proof"}}, ...}} with an entry
for every step (not the heads)."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="sample1")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    a = ap.parse_args()
    out_dir = DIAG / "targets" / a.run
    raw, state = out_dir / "raw", out_dir / ".batch.json"
    T = {}
    for f in files(a.run):
        d = json.loads(f.read_text(encoding="utf-8"))
        p = prompt(d.get("diagrams", []))
        if p.strip():
            T[re.sub(r"[^A-Za-z0-9_-]", "_", f"{f.parent.name}__{f.stem}")[:64]] = (f, p)
    print(f"{len(T)} files with columns to thread")
    if a.dry_run:
        print(next(iter(T.values()))[1][:3000])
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
                     "messages": [{"role": "user", "content": p}]}}
                    for cid, (f, p) in T.items() if not (raw / f"{cid}.txt").exists()]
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

    n_re = n_head = n_kind = bad = 0
    for cid, (f, _) in T.items():
        rp = raw / f"{cid}.txt"
        if not rp.exists():
            continue
        txt = rp.read_text(encoding="utf-8")
        m = re.search(r"\{.*\}", txt, re.S)
        try:
            ans = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            print("  unreadable:", cid)
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for di, dg in enumerate(d.get("diagrams", []), 1):
            for ci, bs in columns(dg):
                for bi, b in enumerate(bs):
                    if bi == 0 or not isinstance(b, dict):
                        continue
                    b.pop("re", None)
                    if "kind_was" in b:
                        b["kind"] = b.pop("kind_was")
                    v = ans.get(f"d{di}c{ci + 1}b{bi}")
                    if not isinstance(v, dict):
                        continue
                    t = re.fullmatch(rf"d{di}c{ci + 1}b(\d+)", str(v.get("re", "")))
                    if t and int(t.group(1)) < bi:
                        b["re"] = int(t.group(1))
                        n_re += 1
                        n_head += b["re"] == 0
                    else:
                        bad += 1
                    k = v.get("kind")
                    if k in KINDS and k != b.get("kind"):
                        b["kind_was"] = b.get("kind", "statement")
                        b["kind"] = k
                        n_kind += 1
        bak = f.with_name(f.name + ".before_targets")
        if not bak.exists():
            bak.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{n_re} steps tied to a target ({n_head} to the head, {n_re - n_head} to another step), {n_kind} kinds changed, {bad} unusable")


if __name__ == "__main__":
    main()
