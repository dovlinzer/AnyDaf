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

SYSTEM_PROMPT = f"""You are drawing the argument map for an existing study outline of one daf of Talmud. The map shows the sugya as boxes, nested as the outline nests its sections, so a reader sees at a glance what is asked, what answers it, what challenges what, and what is rejected. Each top-level section is a sugya and appears as a heading; everything under it is boxes.

For every section return:

- `box`: the section's own point in at most seven words, for its box: a statement or a question, not a topic ("Why does R. Yosi rule differently?", "No one is surely lying about the garment", not "R. Yosi and the garment"). Keep the outline's terms and transliteration, italicized with *...*.
- `move`: what the section does: {", ".join(MOVES)}. `mishnah`/`baraita` are the sources themselves; `statement` an amora's teaching; `explanation` clarifies a source, term or case without answering a question just asked; `answer` responds to a question or challenge; `resolution` closes a question or dispute; `ruling` gives the halakha; `aside` a tangent.
- `steps`: the further moves made inside this section's own text (not in its subsections), each as its own box under the section's box, in order: the answer to the section's question, a second answer ("or: R. Yosi penalizes only where it forces an admission"), a challenge and its reply. Each step is {{"id": "<section id>.<n>", "move": ..., "box": "<at most eight words>", "rejected": true when a later challenge defeats it and the Gemara does not answer that challenge}}. A section whose answers are its subsections needs no answer step. Most sections have 0-2 steps; don't break one move into several.
- `rejected` on a section: true when a later challenge defeats this section's answer and the Gemara leaves it unanswered.
- `links` on sections and on steps: arrows, each {{"to": "<earlier section or step id>", "kind": one of {", ".join(KINDS)}}}. Draw an arrow whenever the box responds to something OTHER than the box directly above it in the map (its own parent box or the step just before it): an answer that answers the grandparent's question, an answer that answers two questions (link to the one further up), a challenge aimed at an earlier answer or step, the Gemara coming back to an earlier point ("returns_to"). Don't draw an arrow to the box directly above: the layout already shows that. Where the outline already gives `returns_to`, keep it.

Return only JSON, no prose: {{"sections": {{"<id>": {{"box": "...", "move": "...", "steps": [...], "links": [...], "rejected": false}}, ...}}}} with every section id you were given."""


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


TEXT_DIR = HERE / "daf_text"


def gemara(key, outline):
    """The daf's lines that the outline covers, Davidson's English with its line labels, so the model can see the
    individual moves (a second answer, the challenge that rejects it) the outline folds into one section."""
    labs = []
    for n, _, _ in sections(outline):
        t = n.get("text") or {}
        labs += [t.get("from"), t.get("to")]
    labs = [l for l in labs if l and re.match(r"\d+[ab]\.\d+$", l)]
    if not labs:
        return ""
    m = re.match(r"(.+?)_(\d+)b?$", key)
    book = " ".join(w.capitalize() for w in m.group(1).split("_"))
    f = TEXT_DIR / f"{book}.json"
    if not f.exists():
        return ""
    am = json.loads(f.read_text(encoding="utf-8"))["amudim"]
    key2 = lambda l: (int(l.split(".")[0][:-1]), l.split(".")[0][-1], int(l.split(".")[1]))
    lo, hi = min(labs, key=key2), max(labs, key=key2)
    out = []
    for a in sorted({l.split(".")[0] for l in labs}, key=lambda a: (int(a[:-1]), a[-1])):
        for sg in (am.get(a) or {}).get("segments", []):
            lab = f"{a}.{sg['n']}"
            if key2(lo) <= key2(lab) <= key2(hi):
                out.append(f"[{lab}] {sg['en']}")
    return "\n".join(out)


def user_prompt(key, outline):
    parts = [f"Daf: {key}\n"]
    for n, depth, parent in sections(outline):
        bullets = []
        for b in (n.get("bullets") or [])[:4]:
            bullets.append(b.get("text") if isinstance(b, dict) else str(b))
        parts.append(json.dumps({"id": n["id"], "depth": depth, "parent": parent, "title": n.get("title"),
                                 "summary": n.get("gist"), "bullets": bullets, "lines": n.get("text"),
                                 "returns_to": [r.get("id") for r in n.get("returns_to") or []] or None},
                                ensure_ascii=False))
    g = gemara(key, outline)
    if g:
        parts.append("\n## The Gemara these sections cover (William Davidson English; bold = the Talmud's own words). "
                     "Use it to find the moves inside each section: a second answer, a challenge, what is rejected.\n" + g)
    return "\n".join(parts)


def build_request(key, tag, outline, model, effort):
    return {"custom_id": f"{key}__{tag}",
            "params": {"model": model, "max_tokens": 48000, "thinking": {"type": "adaptive"},
                       "output_config": {"effort": effort},
                       "system": [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
                       "messages": [{"role": "user", "content": user_prompt(key, outline)}]}}


def check(key, tag, outline, data):
    """Keep only well-formed entries; links must point to an earlier section or step."""
    order = {n["id"]: i for i, (n, _, _) in enumerate(sections(outline))}
    got, out, probs = data.get("sections") or {}, {}, []
    seen = {}                                  # box id -> position in map order (sections and their steps)
    pos = 0
    def link_ok(l, me):
        return isinstance(l, dict) and l.get("to") in seen and seen[l["to"]] < seen[me] and l.get("kind") in KINDS
    for sid, i in order.items():
        e = got.get(sid)
        if not isinstance(e, dict) or not e.get("box"):
            probs.append(f"{sid}: missing"); continue
        pos += 1; seen[sid] = pos
        steps = []
        for st in e.get("steps") or []:
            if not isinstance(st, dict) or not st.get("box"):
                continue
            sid2 = st.get("id") or f"{sid}.{len(steps) + 1}"
            pos += 1; seen[sid2] = pos
            steps.append({"id": sid2, "box": st["box"].strip(), "move": st.get("move") if st.get("move") in MOVES else None,
                          "rejected": bool(st.get("rejected")), "links": st.get("links") or []})
        out[sid] = {"box": e["box"].strip(), "move": e.get("move") if e.get("move") in MOVES else None,
                    "rejected": bool(e.get("rejected")), "links": e.get("links") or [], "steps": steps}
    for sid, v in out.items():                 # links checked once every id is known
        for b in [v] + v["steps"]:
            me = b.get("id", sid)
            keep = [l for l in b["links"] if link_ok(l, me)]
            probs += [f"{me}: dropped link {l}" for l in b["links"] if l not in keep]
            b["links"] = [{"to": l["to"], "kind": l["kind"]} for l in keep][:3]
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
        nl = sum(len(v["links"]) + sum(len(x["links"]) for x in v["steps"]) for v in m.values())
        ns = sum(len(v["steps"]) for v in m.values())
        print(f"  {k:16s} {t:18s} {len(m)} boxes + {ns} steps, {nl} arrows" + "".join(f"\n      ! {p}" for p in probs))


if __name__ == "__main__":
    main()
