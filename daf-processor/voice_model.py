#!/usr/bin/env python3
"""Speaker / role colors for the Gemara, by a model reading the Hebrew with Davidson's English.

Davidson's translation adds his own (unbolded) words that say what each part of a line does ("The Gemara asks",
"It is taught in a baraita", "Rather, the case must be ..."), and the model reads those together with the Hebrew,
whose words are numbered (split at whitespace, as the site counts them). It returns, per line, the spans of words
and their roles; words left out are the Gemara's own connecting words (grey on the site).

One Batch API request per amud (Sonnet 5). Output: outline/voices/<Tractate>_<amud>.json, the same format
voice_rules.py wrote ({line: [[from_word, to_word, role], ...]}); the rules version is kept in outline/voices_rules/.

    venv/bin/python -u voice_model.py --test [--dry-run]
    venv/bin/python -u voice_model.py "Bava Kamma" 10b "Gittin" 56a ...
    venv/bin/python -u voice_model.py --test --merge-only
"""
import argparse
import json
import re
import shutil
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from voice_rules import TEST, TEXT, OUT, NIKUD, MARK, review

load_dotenv(Path(__file__).parent / ".env", override=True)

HERE = Path(__file__).parent
RAW = HERE / "outline" / "voices_raw"
RULES = HERE / "outline" / "voices_rules"
STATE = HERE / "outline" / ".voice_batch.json"
ROLES = ["mishnah", "source", "verse", "question", "challenge", "answer", "statement", "story", "conclusion"]

SYSTEM_PROMPT = """You are marking who is speaking, and what each part does, in one amud of the Babylonian Talmud, so a study site can color the Hebrew text the way Mercava's color-coded Talmud does.

You get each line of the amud twice: the Hebrew/Aramaic cut into small numbered units (at its punctuation: . ? ! ; and the colon that introduces speech), and the William Davidson English translation of the whole line. In Davidson's English, the bold words translate the Talmud's own words; the unbolded words are Davidson's additions, and they say what each part of the line is doing ("The Gemara asks:", "The Gemara answers:", "Rav Pappa objects to this:", "It is taught in a baraita:", "Rather, the case must be ..."). Use them: they are the best guide to where each move begins and ends. Give every unit its own role; units of one move get the same role, and a unit can start a new move.

Roles:
- mishnah: the text of the Mishnah itself (Davidson marks it MISHNA: ... until GEMARA:).
- source: a tannaitic source quoted in the Gemara: a baraita, a Tosefta, a quoted mishna, "Rabbi X says" inside a baraita. It runs to the end of the quotation, including the tannaim's own questions and disputes inside it. The words introducing it (תנו רבנן, תניא, דתנן) belong to it.
- verse: a verse of Tanakh quoted in the text (usually in ״…״). Only the verse's own words.
- question: the Gemara or a sage asks something: a request for a source, a reason, a case or a ruling (מנא הני מילי, מאי טעמא, היכי דמי, איבעיא להו).
- challenge: an objection or difficulty raised against a statement (מיתיבי, איתיביה, מתקיף לה, והא ..., ורמינהו, פשיטא!, a rhetorical "?!" such as ולא?!). When a challenge quotes a baraita, the introducing words are challenge and the quoted text is source.
- answer: the response to a question or challenge, including the Gemara's working-out of it. A second answer (ואיבעית אימא) is also an answer. When the Gemara answers by testing readings one after the other (אילימא ... פשיטא; אלא ... מאי קא עביד?), the whole sequence is one move with one role: if it answers a question, all of it is answer.
- statement: a named amora's teaching or ruling that is not an answer to a question just asked (אמר רב פפא: ..., אתמר: X אמר ... Y אמר ...).
- story: a narrative (הוה עובדא, ההוא גברא, מעשה, and the dialogue within it).
- conclusion: the Gemara's verdict on the discussion: תיובתא, תיקו, שמע מינה, הלכתא, קשיא (as a final word).

Mark function, not grammar, and keep the moves apart:
- A unit ending with "?" is not a question if it is rhetorical: "ולא?!" and "והא ...!" press an objection, so they are challenge, even in the middle of an answer; the answer resumes after them.
- A challenge that quotes a baraita: the words introducing it ("מתקיף לה רב פפא, והא איכא הא דתניא:", "מיתיבי:") are challenge, the quoted text is source.
- "היכי דמי?" asks for the case: question. The tries that follow ("אילימא ... פשיטא." "אלא ... מאי קא עביד?") are one move answering it: both answer, even though the second ends with "?".
- The Gemara quoting a phrase of the Mishnah to discuss it, or reasoning in its own voice, with no question, answer or speaker, is "stam".
Lines given only as context (before and after the amud) are not marked.

Return only JSON, no prose: {"lines": {"<line number>": ["role or stam", ...], ...}} with one entry per unit, in order, for every line of the amud. Roles: mishnah, source, verse, question, challenge, answer, statement, story, conclusion, stam."""


def units(he):
    """The line's whitespace words cut after . ? ! ; or : -> [(from, to)]; a ״…״ verse stays whole."""
    ws, out, start, inq = he.split(), [], 0, False
    for i, w in enumerate(ws):
        inq ^= (w.count("״") % 2 == 1)
        if (re.search(r"[.?!;:](?=[״\"'”’)\]]*$)", w) and not inq) or i == len(ws) - 1:
            out.append((start, i + 1)); start = i + 1
    return out


def amud_lines(book, amud):
    am = json.loads((TEXT / f"{book}.json").read_text())["amudim"]
    key = lambda k: (int(re.match(r"\d+", k).group()), k[-1])
    order = sorted(am, key=key)
    i = order.index(amud)
    seg = lambda k: am[k].get("segments", []) if k else []
    prev = seg(order[i - 1]) if i else []
    nxt = seg(order[i + 1]) if i + 1 < len(order) else []
    return seg(amud), prev[-3:], nxt[:2]


def user_prompt(book, amud):
    lines, prev, nxt = amud_lines(book, amud)
    bare = lambda w: NIKUD.sub("", w)
    out = [f"# {book} {amud}\n", "## Context: the end of the previous amud (do not mark)"]
    out += [f"{bare(s['he'])}\n  EN: {s['en']}" for s in prev] or ["(none)"]
    out.append("\n## The amud: mark every line")
    for s in lines:
        ws = s["he"].split()
        us = units(s["he"])
        out.append(f"### Line {s['n']} ({len(us)} units)\n" + "\n".join(f"  ({k + 1}) " + bare(" ".join(ws[a:b])) for k, (a, b) in enumerate(us))
                   + f"\n  EN: {s['en']}")
    out.append("\n## Context: the start of the next amud (do not mark)")
    out += [f"{bare(s['he'])}\n  EN: {s['en']}" for s in nxt] or ["(none)"]
    return "\n".join(out)


def cid(book, amud):
    return re.sub(r"[^A-Za-z0-9_-]", "_", f"{book}_{amud}")


def check(book, amud, data):
    lines, _, _ = amud_lines(book, amud)
    got, out, probs = data.get("lines") or {}, {}, []
    for s in lines:
        n, us = str(s["n"]), units(s["he"])
        rs = got.get(n)
        if not isinstance(rs, list):
            probs.append(f"line {n}: missing"); out[n] = []; continue
        if len(rs) != len(us):
            probs.append(f"line {n}: {len(rs)} roles for {len(us)} units")
        spans = []
        for (a, b), r in zip(us, rs):
            if r not in ROLES:
                continue
            if spans and spans[-1][2] == r and spans[-1][1] == a:
                spans[-1][1] = b
            else:
                spans.append([a, b, r])
        out[n] = spans
    return out, probs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="*")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--model", default="claude-sonnet-5")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    a = ap.parse_args()
    pairs = TEST if a.test else list(zip(a.pairs[0::2], a.pairs[1::2]))
    RAW.mkdir(parents=True, exist_ok=True)
    if not a.merge_only:
        chars = sum(len(user_prompt(b, am)) for b, am in pairs)
        print(f"{len(pairs)} requests, {chars:,} prompt chars (+ {len(SYSTEM_PROMPT):,} system) with {a.model}")
        if a.dry_run:
            print(user_prompt(*pairs[0])[:1500]); return
        client = anthropic.Anthropic()
        if STATE.exists():
            bid = json.loads(STATE.read_text())["batch_id"]; print(f"Resuming batch {bid}")
        else:
            reqs = [{"custom_id": cid(b, am),
                     "params": {"model": a.model, "max_tokens": 16000, "thinking": {"type": "adaptive"},
                                "output_config": {"effort": a.effort},
                                "system": [{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
                                "messages": [{"role": "user", "content": user_prompt(b, am)}]}} for b, am in pairs]
            bid = client.messages.batches.create(requests=reqs).id
            STATE.write_text(json.dumps({"batch_id": bid})); print(f"Submitted batch {bid}", flush=True)
        while True:
            bt = client.messages.batches.retrieve(bid); c = bt.request_counts
            print(f"  {bt.processing_status}: succeeded={c.succeeded} processing={c.processing} errored={c.errored}", flush=True)
            if bt.processing_status == "ended":
                break
            time.sleep(60)
        tin = tout = cr = cw = 0
        for r in client.messages.batches.results(bid):
            if r.result.type != "succeeded":
                print(f"  {r.custom_id}: {r.result.type}"); continue
            m = r.result.message; u = m.usage
            tin += u.input_tokens; tout += u.output_tokens; cr += u.cache_read_input_tokens or 0; cw += u.cache_creation_input_tokens or 0
            (RAW / f"{r.custom_id}.txt").write_text(next((x.text for x in m.content if x.type == "text"), ""), encoding="utf-8")
        STATE.unlink()
        print(f"usage: in {tin:,} cache_write {cw:,} cache_read {cr:,} out {tout:,}  "
              f"~${(tin * 1.5 + cw * 1.875 + cr * 0.15 + tout * 7.5) / 1e6:.2f}")
    RULES.mkdir(parents=True, exist_ok=True)
    for b, am in pairs:
        raw = RAW / f"{cid(b, am)}.txt"
        if not raw.exists():
            print(f"  {b} {am}: no result"); continue
        t = raw.read_text(encoding="utf-8")
        res, probs = check(b, am, json.loads(t[t.find("{"): t.rfind("}") + 1]))
        f = OUT / f"{b.replace(' ', '_')}_{am}.json"
        if f.exists() and not (RULES / f.name).exists():
            shutil.copy2(f, RULES / f.name)          # keep the rules version for comparison
        f.write_text(json.dumps(res, ensure_ascii=False))
        lines, _, _ = amud_lines(b, am)
        print(f"  {b} {am}: {sum(len(v) for v in res.values())} spans" + "".join(f"\n      ! {p}" for p in probs))
        review(b, am, [(s["n"], s["he"], s.get("en", "")) for s in lines], {int(k): v for k, v in res.items()})


if __name__ == "__main__":
    main()
