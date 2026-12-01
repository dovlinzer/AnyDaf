#!/usr/bin/env python3
"""The argument map for an existing outline: one box per section and the arrows between them.

For each section the model returns
  box    a phrase of at most ~7 words: the section's point, for its box on the map
  move   what the section does in the sugya (MOVES below)
  links  0-2 arrows to EARLIER sections: {"to": id, "kind": one of KINDS}
Nesting (a subsection inside its parent) is drawn by the map itself and needs no link.

One Batch API request per outline (Sonnet 5: it reads the outline, not the Gemara). Results go to
outline/results/<daf>/05_map_<tag>.json (the outline itself is not changed); build_prototype.py
attaches them to the outline as `map`. Hebrew outlines share the English Medium outline's section ids
and use its map.

    venv/bin/python -u map_pass.py --files bava_metzia_3:example kiddushin_2:opus55_medium [--dry-run]
    venv/bin/python -u map_pass.py --site            # every English outline on the preview site
    venv/bin/python -u map_pass.py --site --merge-only
"""
import argparse
import json
import re
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from outline_pass import RESULTS, STATE_DIR

load_dotenv(Path(__file__).parent / ".env", override=True)

HERE = Path(__file__).parent
SITE_DATA = HERE.parent / "AnyDafWeb" / "site" / "data"
POLL_INTERVAL = 60
SUFFIX_TAG = {"M": "opus55_medium", "H": "opus55_high", "V2": "opus55_medium_v2", "Example": "example"}

MOVES = ["mishnah", "baraita", "statement", "explanation", "question", "answer", "challenge", "resolution", "proof",
         "dispute", "ruling", "story", "aside"]
KINDS = ["answers", "challenges", "supports", "qualifies", "continues", "returns_to"]

SYSTEM_PROMPT = f"""You are drawing the argument map for an existing study outline of one daf of Talmud. The outline is already written; the map shows its sections as boxes, nested as the outline nests them, so a reader sees the shape of the sugya at a glance: what is asked and what answers it. Keep it plain: the nesting already shows that a subsection answers or develops its parent, so most of the work is a short, clear phrase in each box.

For every section return:

- `box`: the section's point in at most seven words, for a small box. A statement or a question, not a topic ("Even Sumkhos requires the oath", "Why does R. Yosi rule differently?", not "Sumkhos and the oath"). Keep the outline's terms and its transliteration, italicized with *...*. It may be the section's own title when the title is already that short.
- `answer`: only when the section asks a question (or raises a challenge) and its answer is given inside this same section rather than in a subsection of its own: that answer in at most eight words ("Each can say: I didn't rely on you"). The map shows it as its own ANSWER box under the question, so then `box` is the question alone and `move` is "question" or "challenge". Otherwise null. When the answers are the section's subsections, leave it null: the subsections are the answer.
- `move`: what the section does, one of: {", ".join(MOVES)}. `mishnah` and `baraita` are the sources themselves; `statement` is an amora's teaching; `explanation` clarifies a source, a term or a case (what the Mishnah means, how a verse is read, what the case is) without answering a question just asked; `answer` responds to a question or challenge; `resolution` closes a question or a dispute; `ruling` gives the halakha; `aside` is a tangent.
- `links`: arrows, and very few of them. Give an arrow ONLY where the nesting and the order of the boxes cannot show the connection: the Gemara comes back to an earlier point after discussing something else ("returns_to"), or a challenge or proof aims at a section that is not its parent and not the box just before it ("challenges", "supports"). Never draw an arrow from a subsection to its parent or to a sibling just above it, and never to say a section continues or answers what precedes it: the layout already says that. Most dafim need no arrows at all; a long sugya might need one to three. Each arrow is {{"to": "<earlier section id>", "kind": one of {", ".join(KINDS)}}}. Where the outline already gives `returns_to`, keep it.

Return only JSON, no prose: {{"sections": {{"<id>": {{"box": "...", "answer": null or "...", "move": "...", "links": [...]}}, ...}}}} with every section id you were given."""


def site_files():
    out = []
    for p in sorted(SITE_DATA.glob("*.json")):
        m = re.match(r"(.+?)(?:_(M|H|HE|V2|Example))?$", p.stem)
        key, suf = m.group(1), m.group(2)
        if suf == "HE":
            continue
        out.append((key, SUFFIX_TAG.get(suf, "opus55")))
    return out


def outline_path(key, tag):
    if key == "chagigah_6":
        return HERE / "outline" / "example_chagigah_6.json"
    return RESULTS / key / f"04_outline_{tag}.json"


def map_path(key, tag):
    return (HERE / "outline" / "example_chagigah_6.map.json") if key == "chagigah_6" \
        else RESULTS / key / f"05_map_{tag}.json"


def sections(outline):
    out = []

    def walk(ns, depth, parent):
        for n in ns or []:
            out.append((n, depth, parent))
            walk(n.get("children"), depth + 1, n["id"])

    walk(outline.get("sections"), 0, None)
    return out


def user_prompt(key, outline):
    parts = [f"Daf: {key}\n"]
    for n, depth, parent in sections(outline):
        bullets = []
        for b in (n.get("bullets") or [])[:4]:
            bullets.append(b.get("text") if isinstance(b, dict) else str(b))
        parts.append(json.dumps({"id": n["id"], "depth": depth, "parent": parent, "title": n.get("title"),
                                 "summary": n.get("gist"), "bullets": bullets,
                                 "returns_to": [r.get("id") for r in n.get("returns_to") or []] or None},
                                ensure_ascii=False))
    return "\n".join(parts)


def build_request(key, tag, outline, model, effort):
    return {"custom_id": f"{key}__{tag}",
            "params": {"model": model, "max_tokens": 16000, "thinking": {"type": "adaptive"},
                       "output_config": {"effort": effort},
                       "system": [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
                       "messages": [{"role": "user", "content": user_prompt(key, outline)}]}}


def check(key, tag, outline, data):
    """Keep only well-formed entries; links must point to an earlier section."""
    order = {n["id"]: i for i, (n, _, _) in enumerate(sections(outline))}
    got, out, probs = data.get("sections") or {}, {}, []
    for sid, i in order.items():
        e = got.get(sid)
        if not isinstance(e, dict) or not e.get("box"):
            probs.append(f"{sid}: missing"); continue
        mv = e.get("move") if e.get("move") in MOVES else None
        links = []
        for l in e.get("links") or []:
            if isinstance(l, dict) and l.get("to") in order and order[l["to"]] < i and l.get("kind") in KINDS:
                links.append({"to": l["to"], "kind": l["kind"]})
            else:
                probs.append(f"{sid}: dropped link {l}")
        out[sid] = {"box": e["box"].strip(), "answer": (e.get("answer") or "").strip() or None, "move": mv, "links": links[:2]}
    return out, probs


def parse(text):
    """The whole reply as JSON, or else line by line (one section per line), so a malformed entry
    loses only its own arrows."""
    try:
        return json.loads(text[text.find("{"): text.rfind("}") + 1])
    except json.JSONDecodeError:
        pass
    secs = {}
    for line in text.splitlines():
        m = re.match(r'\s*"(s[\w-]+)"\s*:\s*(\{.*\})\s*,?\s*$', line)
        if not m:
            continue
        try:
            secs[m.group(1)] = json.loads(m.group(2))
        except json.JSONDecodeError:
            b = re.search(r'"box"\s*:\s*"((?:[^"\\]|\\.)*)"', line)
            mv = re.search(r'"move"\s*:\s*"(\w+)"', line)
            if b:
                secs[m.group(1)] = {"box": json.loads(f'"{b.group(1)}"'), "move": mv and mv.group(1), "links": []}
    return {"sections": secs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", action="store_true")
    ap.add_argument("--files", nargs="*", default=[], help="key:tag")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    args = ap.parse_args()

    files = site_files() if args.site else [tuple(f.split(":")) for f in args.files]
    files = [(k, t) for k, t in files if outline_path(k, t).exists()]
    load = lambda k, t: json.loads(outline_path(k, t).read_text(encoding="utf-8"))

    if not args.merge_only:
        chars = sum(len(user_prompt(k, load(k, t))) for k, t in files)
        print(f"{len(files)} requests, {chars:,} prompt chars (+ {len(SYSTEM_PROMPT):,} system) "
              f"with {args.model} (effort {args.effort})")
        if args.dry_run:
            return
        client = anthropic.Anthropic()
        state = STATE_DIR / ".map_batch.json"
        if state.exists():
            bid = json.loads(state.read_text())["batch_id"]
            print(f"Resuming batch {bid}")
        else:
            bid = client.messages.batches.create(
                requests=[build_request(k, t, load(k, t), args.model, args.effort) for k, t in files]).id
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
        usage = []
        for r in client.messages.batches.results(bid):
            key, tag = r.custom_id.split("__")
            if r.result.type != "succeeded":
                print(f"  {r.custom_id}: {r.result.type}")
                continue
            msg = r.result.message
            u = msg.usage
            usage.append({"id": r.custom_id, "in": u.input_tokens, "cache_read": u.cache_read_input_tokens,
                          "cache_write": u.cache_creation_input_tokens, "out": u.output_tokens, "stop": msg.stop_reason})
            text = next((blk.text for blk in msg.content if blk.type == "text"), "")
            map_path(key, tag).with_suffix(".raw.txt").write_text(text, encoding="utf-8")
        state.unlink()
        tin = sum(x["in"] for x in usage); tout = sum(x["out"] for x in usage)
        cr = sum(x["cache_read"] or 0 for x in usage); cw = sum(x["cache_write"] or 0 for x in usage)
        cost = (tin * 1.5 + cw * 1.875 + cr * 0.15 + tout * 7.5) / 1e6   # Sonnet batch: half of $3 / $15
        print(f"usage: in {tin:,} cache_write {cw:,} cache_read {cr:,} out {tout:,}  ~${cost:.2f}")

    for k, t in files:
        raw = map_path(k, t).with_suffix(".raw.txt")
        if not raw.exists():
            print(f"  {k} {t}: no result"); continue
        data = parse(raw.read_text(encoding="utf-8"))
        m, probs = check(k, t, load(k, t), data)
        map_path(k, t).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        nl = sum(len(v["links"]) for v in m.values())
        print(f"  {k:16s} {t:18s} {len(m)} boxes, {nl} arrows" + "".join(f"\n      ! {p}" for p in probs))


if __name__ == "__main__":
    main()
