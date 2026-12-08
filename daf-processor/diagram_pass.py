#!/usr/bin/env python3
"""Argument diagrams: one picture per sugya showing the shape of its argument.

The model reads a daf's Gemara (Hebrew + Davidson's English, with line labels), the outline and the
shiur where they exist, divides the text into sugyot, and for each one either picks one of our shapes
and fills its slots, proposes a new shape (and fills it as a tree of boxes), or says why the sugya gets
no diagram. The site draws the picture (AnyDafWeb/renderer/outline-renderer.js, diagramHTML), so every
daf looks alike. Worked examples: outline/diagrams/examples/*.json (the four mockups, rewritten in
plain terms).

A diagram belongs to its sugya, not its daf: `lines` may run onto the next daf. Its home is the daf
(and outline section) where the sugya starts; other dafim link to it.

    venv/bin/python -u diagram_pass.py --pilot --dry-run          # the pilot: request count, tokens, cost estimate
    venv/bin/python -u diagram_pass.py --pilot                    # run it (Batch API)
    venv/bin/python -u diagram_pass.py --pilot --merge-only       # re-check saved raw replies
    venv/bin/python -u diagram_pass.py --specs kiddushin_2:opus55_medium bava_metzia_21:span=21a.20-22b.10

A spec is daf:TAG (an outline, results/<daf>/04_outline_TAG.json; "example" = outline/example_<daf>.json)
or daf:span=FROM-TO (no outline: the Gemara and shiur of that span alone).
Results: outline/diagrams/results/<run tag>/<daf>__<spec tag>.json (+ .raw.txt).
"""
from american_spelling import RULE as AMERICAN_RULE, british
import argparse
import json
import re
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env", override=True)

HERE = Path(__file__).parent
OUTPUT = HERE / "output"
OUTLINE = HERE / "outline"
RESULTS_IN = OUTLINE / "results"
TEXT_DIR = HERE / "daf_text"
EXAMPLES = OUTLINE / "diagrams" / "examples"
RESULTS = OUTLINE / "diagrams" / "results"
POLL_INTERVAL = 60

PILOT = ["bava_metzia_3:example", "bava_metzia_11:opus55_medium", "bekhorot_13:example",
         "kiddushin_2:opus55_medium", "shabbat_38:opus55", "bava_metzia_21:span=21a.19-22b.10"]

SHAPES = ["search", "answers", "dispute", "sources", "contradiction", "contest", "other"]
KINDS = ["context", "mishnah", "baraita", "verse", "statement", "question", "challenge", "answer", "defense",
         "rule", "note", "proof", "position", "refuted", "deflection", "assumption", "shift", "reasoning"]
OUTCOMES = ["stands", "rejected", "open"]
from outline_pass import OUTCOME_TAGS  # the charts' closed outcome list

# Batch prices per million tokens (half the standard rate): input, output
PRICES = {"claude-opus-5-5": (2.5, 12.5), "claude-sonnet-5": (1.5, 7.5)}

def chart_tag_rules() -> str:
    """The outline prompt's own outcome-tag list and family rule, spliced in so the two never drift."""
    src = (HERE / "outline_pass.py").read_text()
    lines = src.splitlines()
    i = next(n for n, l in enumerate(lines) if l.startswith("  `pays`, `exempt`"))
    return "\n".join(l.strip() for l in lines[i:i + 2])


SYSTEM_PROMPT = """You are drawing argument diagrams for an illustrated Talmud study site. A diagram is one picture of one sugya: it shows the shape of the argument (what is asked, what answers it, what knocks an answer out, how two readings or sources line up) so a learner sees the structure at a glance before or after reading the Gemara. The site draws the picture itself from a small set of shapes; your job is to divide the text into sugyot, choose the shape for each, and write the boxes.

You are given the Gemara (Hebrew/Aramaic and the William Davidson English, each line labeled like 21b.4; in the English, **bold** marks the Talmud's own words and plain text is the translator's explanation), and, where they exist, the daf's study outline (its sections, with ids and line ranges) and the written shiur (a teacher's lecture on the daf). The Gemara decides every fact; the outline and shiur help you see the structure and the teacher's emphasis.

## Step 1: divide the text into sugyot

A sugya is one self-contained discussion: a question and the attempts to answer it, a dispute and its proofs, a contradiction and its resolution. Go through the text in order and list every sugya, including the small ones. A sugya may run onto the next daf; follow it to its real end within the text you are given. Give each its line range (`lines`: first and last line label) and, when there is an outline, the id of the outline section where it starts (`section`: the deepest section whose range contains the sugya's first line and most of the sugya; a top-level section if the sugya fills it).

## Step 2: for each sugya, choose

- **A shape from our list**, when the sugya's argument has that shape. Most sugyot that deserve a picture fit one.
- **A new shape**, when the argument has a clear shape that none of ours draws well (for example a long chain of proofs and counter-proofs for two positions). Set `shape` to "other", describe the shape you would need in `proposed` (a name and two or three sentences on what it shows and how it would be laid out), and fill the diagram as best you can as a tree of boxes (`tree`). We add new shapes from these proposals, so describe the general shape, not this sugya.
- **No diagram**, when the sugya has no clear shape (a single statement, a story told straight through, a list of rulings, a short clarification, a digression) or is too small to need a picture. Say so briefly in `reason`. A daf typically has one to four diagrams; never force one. Do not draw two diagrams for one sugya.

## The shapes and their slots

Every box is {"kind": ..., "text": ..., "who": optional sage or group, "he": optional short Hebrew quote, "ref": optional verse or source reference, "line": the line label it comes from, "see": optional {"from": label, "to": label} for a source the step cites or rests on that is not itself a step of the argument (background, a parallel), which the site shows as a small "Source" chip}. Never write line labels like (3b.8) in a box's text: readers don't know them; use "see". Kinds: context, mishnah, baraita, verse, statement (an amora's teaching), question, challenge, answer, defense (an answer to a challenge on an answer; only after a challenge), reasoning (a logical argument backing a claim, with no source and no challenge before it: "if it meant X, it would not need to say so; so it means Y"), rule (a halakhic ruling: what the law is), note, proof (a source brought in support of a position or claim; add "source": "mishnah" | "baraita" | "verse" | "statement" for what it is; a challenge drawn from a source gets the same `source`), deflection (a reply that shows a proof does not prove the point: "here we are dealing with...", "that is a special rule"), position (one side's view in a dispute; add "era": "tanna" or "amora" for who holds it), assumption (a working assumption the Gemara starts from, often unstated as an answer: "the Mishnah is like R. Chiyya's first teaching"), shift (the new understanding the Gemara moves to once a challenge knocks its assumption out: "rather, it is like his other teaching"), refuted (the end of a position the Gemara refutes outright: one short sentence saying what knocked it out; in a tree it closes that position's branch). Keep the two endings apart: "refuted" says how the argument ended, "rule" says what the law is. The site colors each kind; a sage's name goes in `who`, never in the text's opening words.

1. **search**: one question, two or three attempts to answer it; at least one attempt is knocked out (a dead end) or the question is left open.
   {"shape": "search", "question": box, "tries": [try, ...]}
   A try is {"answer": box, "steps": [boxes: the challenges on this answer and the defenses of it, in order], "outcome": "stands" | "rejected" | "open"}. When the Gemara is working from an assumption rather than answering a question, and a challenge makes it shift ("…but there…! Rather, …"), the first try's box is an "assumption" (outcome "rejected") and the next try's box is a "shift". "rejected": a challenge defeats it and the Gemara leaves it so. "open": the Gemara leaves it undecided (teiku).
2. **answers**: one question and several answers that stand side by side (often from different amoraim), some perhaps challenged and defended.
   {"shape": "answers", "question": box, "tries": [try, ...]} (two to four tries)
3. **dispute**: one source (a verse, a Mishnah's word, a term) read two to four ways, and what each reading means for one or two cases.
   {"shape": "dispute", "source": box, "positions": [{"who": ..., "text": ..., "line": ..., "kind": optional}], "cases": [{"label": the case, "outcomes": [{"text": ..., "tag": optional, "line": the line where this position's ruling for this case is stated (often a later line than the position itself)}, one per position, in the same order]}]}
   `cases` is optional (0-2). Each outcome is that position's ruling for the case. `tag` marks it from the outcome list below, so the site can color the ruling words; in a tagged outcome wrap the ruling words in double asterisks ("**Forbidden**", "**the kohen gets nothing**"). Leave `tag` out when no tag fits (liable to a punishment, obligated, pure or impure, doubtful): never stretch one to fit.
4. **sources**: several sources (usually verses, from different amoraim) for one rule, often with the Gemara's explanation of why all are needed.
   {"shape": "sources", "sources": [box, ...] (two to four), "rule": box (kind "rule"), "why_all": optional text}
5. **contradiction**: two sources the Gemara itself sets against each other (*rami*, "this baraita contradicts that one", "R. Meir contradicts himself"), and the attempts to resolve them. Not for a source raised against an amora's statement (*meitivei*, "come and hear… this is a difficulty for X"): that is a challenge to the statement, in a search or answers shape (the statement as the context or the answer, the source as the challenge), following the Gemara's own order.
   {"shape": "contradiction", "sides": [box, box], "clash": the contradiction in one sentence, "clash_line": optional, "tries": [try, ...]}
   A resolving answer may add "assign": [what source 1 speaks of, what source 2 speaks of].
6. **contest**: one to four positions (or readings of one statement) side by side, each tested by sources brought against it or for it, in order, until it stands or falls. With one position it is a single statement, ruling or answer tested by a series of challenges (each answered by a defense) or proofs (each turned aside by a deflection): give that box its own kind (statement, answer) and its "era"; when it answers a question, the question is the `source`. Use this rather than proposing a new shape for "a ruling under challenge".
   {"shape": "contest", "source": optional box (the statement the positions read, when they are readings of one text), "positions": [{"position": box (kind "position", or "statement"/"answer" for a single tested statement, with "who" and "era"), "steps": [boxes, in the Gemara's order], "outcome": "stands" | "refuted" | "open"}]}
   Follow the Gemara's own framing of each source. A source raised as a difficulty for a position (*meitivei*, *ta shma* followed by a rhetorical "but here...!", "this is difficult for X") is a "challenge" under that position, followed by the "defense" that answers it. A source brought to support a position (*leima mesayei lei*, "come and hear, this supports X") is a "proof" under that position, followed by the "deflection" that turns it aside. A sugya may mix the two; each source keeps its own framing. Give challenges from a source a `source` too. The site draws everything for a column's position green and everything against it red, so each column shows whether its position held. End a refuted column with a "refuted" box saying what knocked it out; give the ruling, if the Gemara states one, in the diagram's `rule`. A challenge may be answered more than once: when the Gemara says "alternatively" (*davar acher*), or offers a second answer after the first, each answer is its own "defense" box, in order, all answering the same challenge, and anything raised against the second answer (including its rejection, "this works for a found item, but what of two buyers who both paid?") is its own "challenge" box after it. Never fold an alternative answer, or the reason it is rejected, into one box, and never label either a "note". The Gemara's own line of reasoning (its answers, objections, rejections) is not a source: a box cites a line as a source (`see`) only when the line is a tannaitic text, a verse or a sage's statement the step brings. Never write a line label like (3a.9) in a box's text. Merge minor steps so a column stays readable (about four sources a column; more only when the Gemara brings more).
7. **other** (a proposed shape): {"shape": "other", "proposed": {"name": ..., "description": ...}, "tree": [node, ...]}, where a node is {"box": box, "then": [nodes that respond to it]}. One node in `then` draws a chain downward; several draw side-by-side branches.

Every diagram also has:
- `title`: the question the sugya answers, or its point, in at most ten words ("Why doesn't R. Yosi hold back the garment?").
- `context`: a box of kind "context" (or "mishnah"/"baraita" when it simply restates that source) that sets up the case and the earlier dispute or ruling the sugya builds on, so a reader who opens the diagram cold knows what is going on. Leave it out (null) only when the sugya's own first box already does this, for example when the sugya opens on the Mishnah that states the case.
- `lead`: optional, a list of boxes for a short exchange the Gemara has before the sugya's own question (a challenge on the source and its answer), drawn in a chain between the context and the shape. Keep that exchange out of the context box, which only sets up the case or states the source: when the Gemara challenges the baraita and answers before asking the sugya's question, that challenge and answer are two lead boxes (challenge, answer), not sentences in the context. Never write line labels like (13b.8) into a box's text; a box's `line` says where it is.
- `rule`: optional, a box of kind "rule" for the halakhic ruling the sugya ends in, when the Gemara states one (for example "the *halakha* follows Abaye"). It is drawn below the diagram, apart from the argument. Do not put it inside a tree or a try. (The sources shape has its own `rule` slot; use that.)
- `key_point`: one sentence a learner should take away: the principle or distinction the sugya turns on.

## Outcome tags

The same closed list the site's charts use:
{OUTCOME_TAGS_RULES}
Within one case, tag every outcome for the same issue, so the reader compares like with like.

## Line labels

Each box's `line` is the line where the Gemara says that step: the question where it is asked, the challenge where it is raised, the answer where it is given, not where an earlier premise was stated or where the passage began. Check every box against the text. A conditional step ("this works out according to X; but according to Y, why is the verse needed?") puts the question on the "but according to Y" line; the "works out according to X" part is context, not an answer.

## How to write a box

Give every number its noun, above all at the start of a heading, row label or sentence: "Two people holding a garment", never "Two holding a garment"; "One who says *heilakh*" is fine, a bare "Two riding" is not. A listener hears a leading number as the start of a list, and a reader needs the noun too. Likewise set a participial phrase off with a comma when a verb follows it, so it doesn't read as one noun phrase: "the Mishnah has two people holding a garment, swear and split it" (or recast: "the Mishnah has two people swear and split a garment they both hold"), not "two people holding a garment swear and split it". Charts and diagrams are read aloud, so write cells and boxes to be heard. 

The boxes are short (one to three sentences), but they must stand on their own. Say what each side holds in plain terms, with the numbers and the facts of the case, and give the context the argument needs. Do not echo the Gemara's idiom or rhetorical form ("All the more so...!", "Granted... but...", "What is there to say?", "Come and hear", "If so", rhetorical questions that only make sense against the Aramaic). State the claim and the reason.

{AMERICAN}

Not: "R. Yosi holds back even the 100 that each man surely owns. All the more, he should hold back a garment that may belong wholly to one!"
But: "According to R. Yosi the entire 300 is held back, including each person's 100 that is definitely his. If so, the garment, which may be only one person's, should certainly be held back."

- A question says what is puzzling and why. A challenge says what case or source the answer fails on, and how. An answer says what it holds and why that removes the problem.
- Use concrete numbers and facts from the case (100 and 200, an ox worth 100 with a carcass worth 30) instead of abstractions.
- Name sages as the outline does (R. Yosi, Rav Pappa, Rabban Shimon b. Gamliel). Write Hebrew and Aramaic terms transliterated and italicized only when they are terms of art (*yeush*, *migo*), with a short gloss at their first use in the diagram; ordinary things in English. Never legalese where a Talmudic term exists: write *shomer* (a guardian of another's property), *shomer chinam* / *shomer sachar*, *shemirah*, never "bailee" or "bailment" (nor "tortfeasor", "chattel", "lessee"); where there is no technical term, plain English a general reader knows. Kaf without dagesh is kh, chet ch, final he -ah (*halakha* is spelled so).
- `he`: a short quote (under ten words) only where the exact words matter: the verse being read, the word in dispute. Copy it from the Gemara text, with the vowels if the text has them; otherwise leave it out.
- Say "challenge" or "question", not "dilemma"; "forbidden", not "prohibited".
- Do not add anything the Gemara does not say. If the shiur adds an explanation, use it only to make a box clearer, not to add a step.
- Keep a diagram to about nine boxes; a long sugya may need more, but merge minor steps (a clarifying question and its one-line answer can be one box).

## Output

Return only JSON, no prose:
{"sugyot": [ {"lines": {"from": "21b.1", "to": "22b.7"}, "section": "<outline section id or null>", "title": ..., "shape": one of search | answers | dispute | sources | contradiction | other | none, ...the shape's slots, "context": ..., "key_point": ...}, ... ]}
For a sugya with no diagram: {"lines": ..., "section": ..., "title": ..., "shape": "none", "reason": "..."}.
List the sugyot in text order, covering the whole text you were given.

## Worked examples

These are four finished diagrams (only the diagram entries, not whole replies). Match their length and their plain way of saying things.
"""

SYSTEM_PROMPT = SYSTEM_PROMPT.replace("{OUTCOME_TAGS_RULES}", chart_tag_rules())
SYSTEM_PROMPT = SYSTEM_PROMPT.replace("{AMERICAN}", AMERICAN_RULE)   # American spelling (american_spelling.py)


def example_block():
    out = []
    for p in sorted(EXAMPLES.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        daf = d.pop("daf")
        for k in ("id", "section"):
            d.pop(k, None)
        out.append(f"### {daf.replace('_', ' ').title()}\n{json.dumps(d, ensure_ascii=False, indent=1)}")
    return "\n\n".join(out)


# ---------------------------------------------------------------- inputs

def book_of(daf):
    m = re.match(r"(.+?)_(\d+)b?$", daf)
    return " ".join(w.capitalize() for w in m.group(1).split("_"))


def lab_key(l):
    a, n = l.split(".")
    return (int(a[:-1]), a[-1], int(n))


def outline_file(daf, tag):
    if tag == "example":
        return OUTLINE / f"example_{daf}.json"
    return RESULTS_IN / daf / f"04_outline_{tag}.json"


def walk(ns, depth=0, parent=None, out=None):
    out = [] if out is None else out
    for n in ns or []:
        out.append((n, depth, parent))
        walk(n.get("children"), depth + 1, n["id"], out)
    return out


def parse_spec(spec):
    daf, rest = spec.split(":", 1)
    if rest.startswith("span="):
        lo, hi = rest[5:].split("-")
        return daf, "span", None, (lo, hi)
    outline = json.loads(outline_file(daf, rest).read_text(encoding="utf-8"))
    labs = [x for n, _, _ in walk(outline.get("sections")) for x in ((n.get("text") or {}).get("from"), (n.get("text") or {}).get("to"))]
    labs = [l for l in labs if l and re.match(r"\d+[ab]\.\d+$", l)]
    return daf, rest, outline, (min(labs, key=lab_key), max(labs, key=lab_key))


def gemara(daf, lo, hi):
    am = json.loads((TEXT_DIR / f"{book_of(daf)}.json").read_text(encoding="utf-8"))["amudim"]
    out = []
    for a in sorted(am, key=lambda a: (int(a[:-1]), a[-1])):
        if not (lab_key(lo)[:2] <= (int(a[:-1]), a[-1]) <= lab_key(hi)[:2]):
            continue
        for sg in am[a].get("segments", []):
            lab = f"{a}.{sg['n']}"
            if lab_key(lo) <= lab_key(lab) <= lab_key(hi):
                he = re.sub(r"<[^>]+>", "", sg.get("he", ""))
                en = re.sub(r"<[^>]+>", "", sg.get("en", ""))
                out.append(f"[{lab}]\n{he}\n{en}")
    return out


def shiur(daf, lo, hi):
    """The written shiur (essay only, without the Gemara blockquotes) for every daf the span touches."""
    m = re.match(r"(.+?)_(\d+)b?$", daf)
    first, last = int(lo.split(".")[0][:-1]), int(hi.split(".")[0][:-1])
    parts = []
    for n in range(first, last + 1):
        d = OUTPUT / f"{m.group(1)}_{n}"
        f = d / "02_rewrite_wall_patched.md"
        f = f if f.exists() else d / "02_rewrite.md"
        if f.exists():
            parts.append(f"### Shiur on daf {n}\n" + f.read_text(encoding="utf-8"))
    return "\n\n".join(parts)


def user_prompt(spec):
    daf, tag, outline, (lo, hi) = parse_spec(spec)
    p = [f"Daf: {book_of(daf)} {re.search(r'_(\d+b?)$', daf).group(1)}. Text: {lo} through {hi}."]
    if outline:
        rows = [json.dumps({"id": n["id"], "depth": dp, "title": n.get("title"), "summary": n.get("gist"),
                            "lines": n.get("text")}, ensure_ascii=False) for n, dp, _ in walk(outline.get("sections"))]
        p.append("## The study outline's sections\n" + "\n".join(rows))
    else:
        p.append("There is no outline for this text: set `section` to null.")
    p.append("## The Gemara\n" + "\n\n".join(gemara(daf, lo, hi)))
    s = shiur(daf, lo, hi)
    if s:
        p.append("## The written shiur\n" + s)
    else:
        p.append("There is no shiur for this daf.")
    return "\n\n".join(p)


def summary_variant(prompt):
    """The other way to handle an exchange before the sugya's question: summed up in the context box, not drawn."""
    i = prompt.index("- `lead`:")
    j = prompt.index("\n", i)
    return prompt[:i] + ("- When the Gemara has a short exchange before the sugya's own question (a challenge on the source and its "
        "answer, a proof and its deflection), do not draw it as boxes. Sum it up in the context box in a sentence or two, saying where "
        "it leaves things (\"The Gemara reads the baraita as a sale under Jewish law, where pulling acquires even after payment.\"), "
        "and give the context box a `see` for the lines of the source it rests on. Never write line labels in a box's text.") + prompt[j:]


def build_request(spec, model, effort):
    daf, tag = spec.split(":", 1)
    tag = "span" if tag.startswith("span=") else tag
    return {"custom_id": f"{daf}__{tag}",
            "params": {"model": model, "max_tokens": 64000, "thinking": {"type": "adaptive"},
                       "output_config": {"effort": effort},
                       "system": [{"type": "text", "text": SYSTEM_PROMPT + "\n" + example_block(),
                                   "cache_control": {"type": "ephemeral"}}],
                       "messages": [{"role": "user", "content": user_prompt(spec)}]}}


# ---------------------------------------------------------------- checks

IDIOM = re.compile(r"\b(all the more|come and hear|granted,|what is there to say|if so,|dilemma|prohibited)\b", re.I)


def check_box(b, where, labels, probs, kinds=KINDS):
    if not isinstance(b, dict) or not str(b.get("text", "")).strip():
        probs.append(f"{where}: empty box"); return
    if b.get("kind") not in kinds:
        probs.append(f"{where}: kind {b.get('kind')!r}")
    if b.get("kind") == "proof" and b.get("source") not in ("mishnah", "baraita", "verse", "statement"):
        probs.append(f"{where}: proof source {b.get('source')!r}")
    if b.get("line") and b["line"] not in labels:
        probs.append(f"{where}: line {b['line']} not in the text")
    if IDIOM.search(b["text"]):
        probs.append(f"{where}: Gemara idiom or banned word: {IDIOM.search(b['text']).group(0)!r}")
    if re.search(r"\(\d+[ab]\.\d+", b["text"]):
        probs.append(f"{where}: a line reference in the text (it becomes a source chip, typed by the line's text: a Gemara line is no source)")
    if b.get("kind") == "note":
        probs.append(f"{where}: kind 'note' (a second answer is a defense, an objection to it a challenge)")
    if len(b["text"]) > 420:
        probs.append(f"{where}: long box ({len(b['text'])} chars)")


def count_boxes(d):
    n = 1 if d.get("context") else 0
    for t in d.get("tries") or []:
        n += 1 + len(t.get("steps") or [])
    n += sum(1 for k in ("question", "source", "rule") if d.get(k))
    n += len(d.get("positions") or []) + len(d.get("sources") or []) + len(d.get("sides") or [])
    n += sum(len(p.get("steps") or []) for p in d.get("positions") or [] if isinstance(p, dict) and "steps" in p)

    def tw(ns):
        return sum(1 + tw(x.get("then")) for x in ns or [])
    return n + tw(d.get("tree"))


def check(spec, data):
    daf, tag, outline, (lo, hi) = parse_spec(spec)
    labels = {g.split("]")[0][1:] for g in gemara(daf, lo, hi)}
    # a sugya may legitimately run past the outline's last line onto the next amud
    am = json.loads((TEXT_DIR / f"{book_of(daf)}.json").read_text(encoding="utf-8"))["amudim"]
    all_labels = {f"{a}.{sg['n']}" for a in am for sg in am[a].get("segments", [])}
    ids = {n["id"] for n, _, _ in walk((outline or {}).get("sections"))}
    diagrams, skipped, probs = [], [], []
    for i, s in enumerate(data.get("sugyot") or []):
        w = f"#{i + 1} {s.get('title', '')[:40]}"
        ln = s.get("lines") or {}
        for k in ("from", "to"):
            if ln.get(k) not in all_labels:
                probs.append(f"{w}: lines.{k} {ln.get(k)!r} not a line")
        if outline and s.get("section") not in ids:
            probs.append(f"{w}: section {s.get('section')!r} not in the outline")
        sh = s.get("shape")
        if sh == "none":
            skipped.append({"title": s.get("title"), "lines": ln, "section": s.get("section"), "reason": s.get("reason")})
            continue
        if sh not in SHAPES:
            probs.append(f"{w}: shape {sh!r}"); continue
        labs = all_labels
        if s.get("context"):
            check_box(s["context"], f"{w} context", labs, probs, ["context", "mishnah", "baraita", "verse"])
            # the context sets up the case; an exchange inside the sugya's own lines belongs in `lead`
            if re.search(r"\bThe Gemara (answers|replies|responds|rejects|explains)\b|\b(first|second) answer\b", s["context"].get("text", "")):
                probs.append(f"{w}: context carries the Gemara's back-and-forth (move it to lead)")
        elif not (sh in ("search", "answers") and (s.get("question") or {}).get("kind") in ("mishnah", "baraita")):
            probs.append(f"{w}: no context box")
        for nm, b in [("context", s.get("context"))] + [(f"lead {i + 1}", b) for i, b in enumerate(s.get("lead") or [])]:
            if isinstance(b, dict) and re.search(r"\(\d+[ab]\.\d+", b.get("text", "")):
                probs.append(f"{w} {nm}: a line reference in the text (it becomes a source chip)")
        for i, b in enumerate(s.get("lead") or []):
            check_box(b, f"{w} lead {i + 1}", labs, probs)
        for k in ("question", "source", "rule"):
            if s.get(k):
                check_box(s[k], f"{w} {k}", labs, probs)
        for j, b in enumerate(s.get("sources") or s.get("sides") or []):
            check_box(b, f"{w} source {j + 1}", labs, probs)
        for j, p in enumerate(s.get("positions") or [] if sh == "contest" else []):
            check_box(p.get("position"), f"{w} column {j + 1}", labs, probs, ["position"])
            if (p.get("position") or {}).get("era") not in ("tanna", "amora"):
                probs.append(f"{w} column {j + 1}: era {(p.get('position') or {}).get('era')!r}")
            for st in p.get("steps") or []:
                check_box(st, f"{w} column {j + 1} step", labs, probs, ["challenge", "defense", "proof", "reasoning", "deflection", "refuted", "statement", "note"])
            if p.get("outcome") not in ("stands", "refuted", "open"):
                probs.append(f"{w} column {j + 1}: outcome {p.get('outcome')!r}")
        for j, p in enumerate(s.get("positions") or [] if sh != "contest" else []):
            if p.get("era") not in ("tanna", "amora"):
                probs.append(f"{w} position {j + 1}: era {p.get('era')!r}")
            check_box({"kind": p.get("kind") or "position", **p}, f"{w} position {j + 1}", labs, probs)
        for c in s.get("cases") or []:
            for o in c.get("outcomes") or []:
                bad = [x for x in str(o.get("tag") or "").split("+") if x and x.split(":")[0].strip() not in OUTCOME_TAGS]
                if bad:
                    probs.append(f"{w}: case {c.get('label')!r} tag not on the list {bad}")
            if len(c.get("outcomes") or []) != len(s.get("positions") or []):
                probs.append(f"{w}: case {c.get('label')!r} has {len(c.get('outcomes') or [])} outcomes for {len(s.get('positions') or [])} positions")
        for j, t in enumerate(s.get("tries") or []):
            check_box(t.get("answer"), f"{w} try {j + 1}", labs, probs)
            for st in t.get("steps") or []:
                check_box(st, f"{w} try {j + 1} step", labs, probs)
            if t.get("outcome") not in OUTCOMES:
                probs.append(f"{w} try {j + 1}: outcome {t.get('outcome')!r}")
        if sh == "other":
            if not (s.get("proposed") or {}).get("description"):
                probs.append(f"{w}: other with no proposal")

            def tw(ns, d=0):
                for x in ns or []:
                    check_box(x.get("box"), f"{w} tree", labs, probs)
                    tw(x.get("then"), d + 1)
            tw(s.get("tree"))
        need = {"search": ["question", "tries"], "answers": ["question", "tries"], "dispute": ["source", "positions"],
                "sources": ["sources", "rule"], "contradiction": ["sides", "clash", "tries"], "contest": ["positions"], "other": ["tree"]}[sh]
        for k in need:
            if not s.get(k):
                probs.append(f"{w}: {sh} missing {k}")
        nb = count_boxes(s)
        if nb > (20 if sh == "contest" else 12):
            probs.append(f"{w}: {nb} boxes")
        if not s.get("key_point"):
            probs.append(f"{w}: no key point")
        d = {k: v for k, v in s.items() if k != "reason"}
        d["id"] = f"{daf}-d{len(diagrams) + 1}"
        diagrams.append(d)
    br = british(json.dumps(data, ensure_ascii=False))   # American spelling in every box, title and rule
    if br:
        probs.append("British spelling: " + ", ".join(br) + " (american_spelling.americanize fixes it)")
    return {"daf": daf, "spec": spec, "diagrams": diagrams, "skipped": skipped, "problems": probs}


def parse(text):
    t = text[text.find("{"): text.rfind("}") + 1]
    return json.loads(t)


# ---------------------------------------------------------------- run

def out_path(run, spec):
    daf, tag = spec.split(":", 1)
    tag = "span" if tag.startswith("span=") else tag
    return RESULTS / run / f"{daf}__{tag}.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--specs", nargs="*", default=[])
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--run", default="pilot", help="results folder name")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--merge-only", action="store_true")
    ap.add_argument("--variant", choices=["lead", "summary"], default="lead",
                    help="lead: the Gemara's exchange before the question as lead boxes; summary: summed up in the context box with a see chip")
    args = ap.parse_args()
    if args.variant == "summary":
        global SYSTEM_PROMPT
        SYSTEM_PROMPT = summary_variant(SYSTEM_PROMPT)
    specs = PILOT if args.pilot else args.specs
    (RESULTS / args.run).mkdir(parents=True, exist_ok=True)

    if not args.merge_only:
        client = anthropic.Anthropic()
        reqs = [build_request(s, args.model, args.effort) for s in specs]
        sys_tok = client.messages.count_tokens(model=args.model, system=reqs[0]["params"]["system"],
                                               messages=[{"role": "user", "content": "x"}]).input_tokens
        tot = 0
        for s, r in zip(specs, reqs):
            n = client.messages.count_tokens(model=args.model, system=r["params"]["system"],
                                             messages=r["params"]["messages"]).input_tokens
            tot += n
            print(f"  {s:42s} {n:7,} input tokens")
        pin, pout = PRICES[args.model]
        est_out = 25000 * len(specs)        # thinking + JSON; measured ~20-30K per daf on outline-sized jobs
        cost = (tot * pin + est_out * pout) / 1e6
        print(f"{len(specs)} requests, {tot:,} input tokens (system {sys_tok:,} each), ~{est_out:,} output: "
              f"~${cost:.2f} with {args.model} batch (effort {args.effort}); less if the system prompt is cache-read")
        if args.dry_run:
            return
        state = RESULTS / args.run / ".batch.json"
        if state.exists():
            bid = json.loads(state.read_text())["batch_id"]
            print(f"Resuming batch {bid}")
        else:
            bid = client.messages.batches.create(requests=reqs).id
            state.write_text(json.dumps({"batch_id": bid}))
            print(f"Submitted batch {bid}", flush=True)
        while True:
            b = client.messages.batches.retrieve(bid)
            c = b.request_counts
            print(f"  {b.processing_status}: succeeded={c.succeeded} processing={c.processing} errored={c.errored}", flush=True)
            if b.processing_status == "ended":
                break
            time.sleep(POLL_INTERVAL)
        tin = tout = cr = cw = 0
        by_id = {build_request(s, args.model, args.effort)["custom_id"]: s for s in specs}
        for r in client.messages.batches.results(bid):
            if r.result.type != "succeeded":
                print(f"  {r.custom_id}: {r.result.type}"); continue
            msg = r.result.message
            u = msg.usage
            tin += u.input_tokens; tout += u.output_tokens
            cr += u.cache_read_input_tokens or 0; cw += u.cache_creation_input_tokens or 0
            text = next((blk.text for blk in msg.content if blk.type == "text"), "")
            out_path(args.run, by_id[r.custom_id]).with_suffix(".raw.txt").write_text(text, encoding="utf-8")
            print(f"  {r.custom_id}: out {u.output_tokens:,} stop {msg.stop_reason}")
        state.unlink()
        pin, pout = PRICES[args.model]
        cost = (tin * pin + cw * pin * 1.25 + cr * pin * 0.1 + tout * pout) / 1e6
        print(f"usage: in {tin:,} cache_write {cw:,} cache_read {cr:,} out {tout:,}  ~${cost:.2f}")

    for s in specs:
        raw = out_path(args.run, s).with_suffix(".raw.txt")
        if not raw.exists():
            print(f"  {s}: no result"); continue
        try:
            data = parse(raw.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"  {s}: bad JSON ({e})"); continue
        res = check(s, data)
        out_path(args.run, s).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        shapes = ", ".join(d["shape"] for d in res["diagrams"])
        print(f"  {s:42s} {len(res['diagrams'])} diagrams ({shapes}), {len(res['skipped'])} without"
              + "".join(f"\n      ! {p}" for p in res["problems"]))


if __name__ == "__main__":
    main()
