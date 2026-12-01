#!/usr/bin/env python3
"""A small page of colour/label options for the argument diagrams, on a few pilot diagrams (no API).
    python3 build_diagram_options.py  ->  outline/diagrams/options.html
"""
import copy
import json
from pathlib import Path

import build_diagram_review as R

HERE = Path(__file__).parent
D = HERE / "outline" / "diagrams"


def first(path, shape):
    j = json.loads(path.read_text())
    ds = j["diagrams"] if "diagrams" in j else [j]
    return [d for d in ds if d.get("shape") == shape][-1 if "shabbat" in path.name else 0]


sh38 = first(D / "results/pilot/shabbat_38__opus55.json", "dispute")
h88 = first(D / "examples/hullin_88.json", "dispute")
bm21 = json.loads((D / "results/pilot/bava_metzia_21__span.json").read_text())["diagrams"][0]

# BM 21 trimmed to one column each, with what each proof is (set by hand for this page)
SRC = ["mishnah", "mishnah", "baraita", "baraita", "baraita", "baraita", "mishnah", "verse"]


def bm21_col(side, with_rule):
    d = copy.deepcopy(bm21)
    ctx, = d["tree"]
    pos = ctx["then"][side]
    for n, s in zip(pos["then"], SRC[4 * side: 4 * side + 4]):
        n["box"]["_src"] = s
    ctx["then"] = [pos]
    d["title"] = f"Yeush that the owner doesn't yet know of: {pos['box']['who']}'s column"
    d.pop("proposed", None)
    if not with_rule:
        d.pop("rule", None)
    d["key_point"] = None
    return d


def walk(d):
    for k in ("positions",):
        for p in d.get(k) or []:
            yield p
    def tw(ns):
        for n in ns or []:
            yield n.get("box", n)
            yield from tw(n.get("then"))
    yield from tw(d.get("tree"))


ERA = {"hullin_88": "baraita"}   # whose positions are tanna'im; the rest here are amora'im


def colour_variant(d, v, daf):
    d = copy.deepcopy(d)
    for b in walk(d):
        kind = b.get("kind") or "position"
        if b in (d.get("positions") or []) or kind == "position":
            if v == "neutral":
                b["source"] = "neutral"
            elif v == "era":
                b["source"] = ERA.get(daf, "statement")
        elif kind == "proof" and v != "now":
            b["source"] = b.get("_src")
    return d


def label_variant(d, v):
    d = copy.deepcopy(d)
    for b in walk(d):
        if v != "now" and b.get("kind") == "answer":
            b["kind"] = "deflection"
    return d


Q1 = [("now", "A · As now", "Every position and every proof is purple, the baraita colour."),
      ("neutral", "B · Neutral sides", "Positions are grey: the sage's name says who holds the view. Proofs take the colour of what they are: Mishnah, baraita or verse."),
      ("era", "C · By era", "Positions of tanna'im are purple, of amora'im amber. Proofs take the colour of what they are.")]
Q2 = [("now", "Answer", "green, as now"), ("Deflection", "Deflection", "teal"), ("Pushback", "Pushback", "teal"),
      ("Counterargument", "Counterargument", "teal")]

ex1 = [("Shabbat 38 · amora'im disagree", "shabbat_38", sh38), ("Hullin 88 · tanna'im disagree", "hullin_88", h88),
       ("Bava Metzia 21 · Rava's column (proofs from a Mishnah, baraitot and a verse)", "bava_metzia_21", bm21_col(1, False))]
ex2 = [("Bava Metzia 21 · Abaye's column: each source brought against him, and how it is turned aside", bm21_col(0, False))]

items1 = {v: [colour_variant(d, v, daf) for _, daf, d in ex1] for v, _, _ in Q1}
items2 = {v: [label_variant(d, v) for _, d in ex2] for v, _, _ in Q2}

PAGE = r"""<title>Diagram options: colours and labels</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:wght@500;600&family=Public+Sans:wght@400;500;600;700&family=Frank+Ruhl+Libre:wght@400;500&display=swap">
<style>
:root{--bg:#F4F5F9;--panel:#fff;--ink:#1A1F2E;--muted:#5B6478;--line:#D6DBE6;--blue:#1B3A8A;__VCL__}
@media (prefers-color-scheme:dark){:root{--bg:#10131B;--panel:#181C27;--ink:#E6E9F2;--muted:#9AA3B8;--line:#2E3446;--blue:#8FA8EC;__VCD__;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 "Public Sans",system-ui,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:24px 16px 60px}
h1{font:600 1.7rem/1.2 Newsreader,Georgia,serif;color:var(--blue);margin:0 0 6px}
h2{font:600 1.3rem/1.3 Newsreader,Georgia,serif;margin:34px 0 4px}
p.q{margin:0 0 12px;max-width:70ch;color:var(--muted)}
.opts{position:sticky;top:0;z-index:3;background:var(--bg);display:flex;flex-wrap:wrap;gap:8px;padding:8px 0 10px}
.opts button{font:600 13.5px "Public Sans",sans-serif;padding:7px 14px;border-radius:999px;border:1px solid var(--line);background:var(--panel);color:var(--ink);cursor:pointer}
.opts button[aria-pressed=true]{background:var(--blue);border-color:var(--blue);color:var(--panel)}
.desc{margin:0 0 14px;padding:10px 14px;border-inline-start:3px solid var(--blue);background:var(--panel);border-radius:0 8px 8px 0}
.ex{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:0 0 18px}
.ex>b{display:block;font:700 11.5px "Public Sans";letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-bottom:2px}
__RCSS__
</style>
<div class="wrap">
<h1>Diagram options</h1>
<p class="q">Two questions. For each, tap an option to see the same diagrams redrawn.</p>
<h2>1. Which boxes are purple?</h2>
<p class="q">Today every position in a dispute and every proof is purple, the colour of a baraita, even when the view is an amora's or the proof is a verse.</p>
<div class="opts" id="o1"></div><p class="desc" id="d1"></p><div id="x1"></div>
<h2>2. What do we call a reply that turns a proof aside?</h2>
<p class="q">In Bava Metzia 21, the boxes under each proof don't answer a question; they show why the proof doesn't work. Which label, and should they keep the green of an answer?</p>
<div class="opts" id="o2"></div><p class="desc" id="d2"></p><div id="x2"></div>
</div>
<script>__RJS__</script>
<script>
const Q1=__Q1__,Q2=__Q2__,I1=__I1__,I2=__I2__,T1=__T1__,T2=__T2__;
function setup(n,Q,I,T,word){const o=document.getElementById('o'+n),d=document.getElementById('d'+n),x=document.getElementById('x'+n);
 const show=v=>{o.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===v));const q=Q.find(z=>z[0]===v);d.textContent=word?`Label “${q[1]}”, ${q[2]}.`:q[2];
  x.innerHTML=I[v].map((it,i)=>{let h=AnyDafOutline.diagram(it,0,'en');if(word&&v!=='now')h=h.replace(/Deflection/g,v);return `<div class="ex"><b></b><div class="ado">${h}</div></div>`}).join('');
  x.querySelectorAll('.ex>b').forEach((b,i)=>b.textContent=T[i])};
 o.innerHTML=Q.map(q=>`<button data-v="${q[0]}">${q[1]}</button>`).join('');o.onclick=e=>{const b=e.target.closest('button');if(b)show(b.dataset.v)};show(Q[0][0])}
setup(1,Q1,I1,T1,false);setup(2,Q2,I2,T2,true);
</script>
"""


def main():
    j = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
    page = (PAGE.replace("__VCL__", R.VC_LIGHT).replace("__VCD__", R.VC_DARK)
            .replace("__RCSS__", (R.REND / "outline-renderer.css").read_text())
            .replace("__RJS__", (R.REND / "outline-renderer.js").read_text().replace("</script", "<\\/script"))
            .replace("__Q1__", j(Q1)).replace("__Q2__", j(Q2)).replace("__I1__", j(items1)).replace("__I2__", j(items2))
            .replace("__T1__", j([t for t, _, _ in ex1])).replace("__T2__", j([t for t, _ in ex2])))
    out = D / "options.html"
    out.write_text(page, encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()
