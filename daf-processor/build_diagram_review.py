#!/usr/bin/env python3
"""Review page for argument diagrams: every diagram drawn by the shared renderer, beside its shape,
any shape the model proposed, the Gemara lines it covers, and a form for the author's verdict.

    python3 build_diagram_review.py [--examples] [--tag TAG] [--out PATH] [--no-review]

--examples draws the hand-written worked examples (outline/diagrams/examples/). Without it the page
holds the pilot's results (outline/diagrams/results/<tag>/*.json) and, with them, the examples.
"""
import argparse
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
REND = HERE.parent / "AnyDafWeb" / "renderer"
EXAMPLES = HERE / "outline" / "diagrams" / "examples"
RESULTS = HERE / "outline" / "diagrams" / "results"
TEXT_DIR = HERE / "daf_text"

# the site's speaker colors (AnyDafWeb/prototype/app.html), light and dark
VC_LIGHT = "--vc-mishnah:#6B2FA0;--vc-source:#9A6BC9;--vc-verse:#1F5FC4;--vc-question:#D9636E;--vc-challenge:#D01F1F;--vc-answer:#2E8B3A;--vc-statement:#B7791F;--vc-story:#5F7C8A;--vc-conclusion:#1E6B2A;--vc-ruling:#3A4352"
VC_DARK = "--vc-mishnah:#C9A2F5;--vc-source:#E0C8FA;--vc-verse:#8DB7FF;--vc-question:#FFA3A8;--vc-challenge:#FF6B6B;--vc-answer:#7FD08A;--vc-statement:#F0B85A;--vc-story:#A9C1CC;--vc-conclusion:#5FBF6E;--vc-ruling:#C3CAD6"


def book_of(daf):
    m = re.match(r"(.+?)_(\d+)b?$", daf)
    return " ".join(w.capitalize() for w in m.group(1).split("_"))


def lab_key(l):
    a, n = l.split(".")
    return (int(a[:-1]), a[-1], int(n))


def gemara_lines(daf, lines):
    """Davidson's English for the lines a diagram covers, for checking it against the text."""
    if not lines or not lines.get("from"):
        return []
    f = TEXT_DIR / f"{book_of(daf)}.json"
    if not f.exists():
        return []
    am = json.loads(f.read_text(encoding="utf-8"))["amudim"]
    lo, hi = lab_key(lines["from"]), lab_key(lines.get("to") or lines["from"])
    out = []
    for a in sorted(am, key=lambda a: (int(a[:-1]), a[-1])):
        if not (lo[:2] <= (int(a[:-1]), a[-1]) <= hi[:2]):
            continue
        for sg in am[a].get("segments", []):
            lab = f"{a}.{sg['n']}"
            if lo <= lab_key(lab) <= hi:
                out.append([lab, re.sub(r"<[^>]+>", "", sg["en"])])
    return out


def load(args):
    items = []
    for p in sorted(EXAMPLES.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        d["_group"] = "Worked example (hand-written, in the prompt)"
        items.append(d)
    if not args.examples:
        for p in sorted((RESULTS / args.tag).glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            for d in data.get("diagrams", []):
                d.setdefault("daf", data["daf"])
                d["_group"] = data["daf"]
                items.append(d)
            for s in data.get("skipped", []):
                items.append({"daf": data["daf"], "_group": data["daf"], "_skip": s})
    for d in items:
        if "_skip" not in d:
            d["_gemara"] = gemara_lines(d["daf"], d.get("lines"))
    return items


PAGE = r"""<title>__TITLE__</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;1,6..72,500&family=Public+Sans:wght@400;500;600;700&family=Frank+Ruhl+Libre:wght@400;500&display=swap">
<style>
:root{--bg:#F4F5F9;--panel:#fff;--ink:#1A1F2E;--muted:#5B6478;--line:#D6DBE6;--blue:#1B3A8A;__VCL__}
:root[data-theme=dark]{--bg:#10131B;--panel:#181C27;--ink:#E6E9F2;--muted:#9AA3B8;--line:#2E3446;--blue:#8FA8EC;--mat:#202533;__VCD__;color-scheme:dark}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#10131B;--panel:#181C27;--ink:#E6E9F2;--muted:#9AA3B8;--line:#2E3446;--blue:#8FA8EC;__VCD__;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 "Public Sans",system-ui,sans-serif}
[hidden]{display:none!important}
.wrap{max-width:1000px;margin:0 auto;padding-block:24px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font:600 1.8rem/1.2 Newsreader,Georgia,serif;color:var(--blue);margin:0 0 6px}
.lede{color:var(--muted);max-width:70ch;margin:0 0 14px}
.bar{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--bg);display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 0 10px;border-bottom:1px solid var(--line);margin-bottom:18px}
.bar button,.bar select{font:500 13px inherit;font-family:inherit;padding:5px 10px;border-radius:999px;border:1px solid var(--line);background:var(--panel);color:var(--ink);cursor:pointer}
.bar button[aria-pressed=true]{background:var(--blue);color:var(--panel);border-color:var(--blue)}
.bar .sp{flex:1}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 16px 12px;margin:0 0 22px}
.meta{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:baseline;font-size:12.5px;color:var(--muted)}
.meta b{font:700 11px "Public Sans";letter-spacing:.07em;text-transform:uppercase;color:var(--ink)}
.shape{font:600 11px "Public Sans";letter-spacing:.06em;text-transform:uppercase;padding:2px 8px;border-radius:999px;background:color-mix(in srgb,var(--blue) 12%,var(--panel));color:var(--blue)}
.shape.other{background:color-mix(in srgb,#B7791F 18%,var(--panel));color:#8a5a12}
.prop{margin:10px 0 0;padding:10px 12px;border:1.5px dashed #B7791F;border-radius:8px;font-size:14px}
.prop b{display:block;font:700 11px "Public Sans";letter-spacing:.07em;text-transform:uppercase;color:#B7791F}
.stage{margin:4px 0 0}
.stage.phone{max-width:375px;margin-inline:auto;border:8px solid var(--line);border-radius:22px;padding:0 4px}
details.gem{margin-top:10px;font-size:13.5px}
details.gem summary{cursor:pointer;color:var(--muted);font-weight:600}
details.gem p{margin:6px 0;max-width:80ch}details.gem code{color:var(--muted);font-size:12px;margin-inline-end:6px}
.skip{color:var(--muted);font-style:italic}
form.rv{margin-top:12px;padding-top:10px;border-top:1px solid var(--line);display:grid;gap:8px}
form.rv .opts{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13.5px}
form.rv textarea{width:100%;box-sizing:border-box;min-height:54px;font:14px/1.4 inherit;font-family:inherit;padding:8px;border-radius:8px;border:1px solid var(--line);background:var(--panel);color:var(--ink)}
form.rv .row{display:flex;gap:10px;align-items:center}form.rv button{font:600 13px inherit;font-family:inherit;padding:6px 14px;border-radius:8px;border:0;background:var(--blue);color:var(--panel);cursor:pointer}
form.rv .st{font-size:12.5px;color:var(--muted)}
h2.grp{font:600 1.15rem Newsreader,Georgia,serif;margin:28px 0 10px;color:var(--muted)}
__RCSS__
</style>
<div class="wrap">
<h1>__TITLE__</h1>
<p class="lede">__LEDE__</p>
<div class="bar">
 <span>Theme</span><button data-theme="light" aria-pressed="true">Light</button><button data-theme="dark" aria-pressed="false">Dark</button>
 <span>Width</span><button data-w="wide" aria-pressed="true">Desktop</button><button data-w="phone" aria-pressed="false">Phone</button>
 <span class="sp"></span><select id="jump"></select>
</div>
<div id="list"></div>
</div>
<script>__RJS__</script>
<script>
const ITEMS=__ITEMS__;const REVIEW=__REVIEW__;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const SHAPES={search:'A search with a dead end',answers:'Answers side by side',dispute:'A dispute over one source',sources:'Several sources for one rule',contradiction:'Contradiction and resolution',contest:'Positions tested by sources',other:'Proposed new shape'};
const list=document.getElementById('list'),jump=document.getElementById('jump');let grp=null,html='';
ITEMS.forEach((d,i)=>{
 if(d._group!==grp){grp=d._group;html+=`<h2 class="grp" id="g${i}">${esc(grp)}</h2>`;jump.insertAdjacentHTML('beforeend',`<option value="g${i}">${esc(grp)}</option>`)}
 if(d._skip){html+=`<div class="card"><div class="meta"><b>No diagram</b> <span>${esc(d._skip.lines?d._skip.lines.from+'–'+d._skip.lines.to:'')}</span></div><p class="skip">${esc(d._skip.title||'')}: ${esc(d._skip.reason||'')}</p>${REVIEW?form('skip_'+d.daf+'_'+i,true):''}</div>`;return}
 const sh=d.shape||'other',rid=(d.daf+'_'+(d.id||i)).replace(/[^\w.-]/g,'_');
 const gem=(d._gemara||[]).map(([l,t])=>`<p><code>${esc(l)}</code>${esc(t).replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/\*([^*]+)\*/g,'<i>$1</i>')}</p>`).join('');
 html+=`<div class="card" id="c${i}"><div class="meta"><span class="shape ${sh==='other'?'other':''}">${esc(SHAPES[sh]||sh)}</span><b>${esc(d.daf)}</b><span>${esc(d.lines?d.lines.from+'–'+d.lines.to:'')}</span>${d.section?`<span>section ${esc(d.section)}</span>`:''}</div>
  ${d.proposed?`<div class="prop"><b>Proposed shape: ${esc(d.proposed.name||'')}</b>${esc(d.proposed.description||'')}</div>`:''}
  <div class="stage ado" data-i="${i}"></div>
  ${gem?`<details class="gem"><summary>The Gemara (${(d._gemara||[]).length} lines)</summary>${gem}</details>`:''}
  ${REVIEW?form(rid,false):''}</div>`;
});
list.innerHTML=html;
document.querySelectorAll('.stage').forEach(el=>{el.innerHTML=AnyDafOutline.diagram(ITEMS[+el.dataset.i],0,'en')});
jump.onchange=()=>document.getElementById(jump.value).scrollIntoView({behavior:'smooth'});
document.querySelectorAll('[data-theme]').forEach(b=>b.onclick=()=>{document.documentElement.dataset.theme=b.dataset.theme;document.querySelectorAll('[data-theme]').forEach(x=>x.setAttribute('aria-pressed',x===b))});
document.querySelectorAll('[data-w]').forEach(b=>b.onclick=()=>{document.querySelectorAll('.stage').forEach(s=>s.classList.toggle('phone',b.dataset.w==='phone'));document.querySelectorAll('[data-w]').forEach(x=>x.setAttribute('aria-pressed',x===b))});
function form(id,skip){const o=skip?['Right: no diagram','Should have one']:['Good as is','Small fixes','Wrong shape','Should have no diagram'];
 return `<form class="rv" data-id="${id}"><div class="opts">${o.map(x=>`<label><input type="radio" name="v" value="${esc(x)}"> ${esc(x)}</label>`).join('')}</div><textarea name="note" placeholder="Notes: wording, missing steps, a better shape…"></textarea><div class="row"><button>Save</button><span class="st"></span></div></form>`}

</script>
__REVIEWJS__
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--examples", action="store_true")
    ap.add_argument("--tag", default="pilot")
    ap.add_argument("--out", default=str(HERE / "outline" / "diagrams" / "review.html"))
    ap.add_argument("--no-review", action="store_true")
    args = ap.parse_args()
    items = load(args)
    title = "Argument diagrams: worked examples" if args.examples else "Argument diagrams: pilot review"
    lede = ("The four shapes drawn by the site's shared renderer from the diagram format. Switch light/dark and desktop/phone above."
            if args.examples else
            "One diagram per sugya, drawn by the site from the model's choice of shape and its boxes. For each: is the shape right, "
            "are the boxes accurate and in plain terms, is anything missing? Sugyot the model left without a diagram are listed too.")
    review_js = "" if args.no_review or args.examples else (HERE / "outline" / "diagrams" / "review_store.js").read_text() \
        if (HERE / "outline" / "diagrams" / "review_store.js").exists() else ""
    page = (PAGE.replace("__TITLE__", html.escape(title)).replace("__LEDE__", html.escape(lede))
            .replace("__VCL__", VC_LIGHT).replace("__VCD__", VC_DARK)
            .replace("__RCSS__", (REND / "outline-renderer.css").read_text())
            .replace("__RJS__", (REND / "outline-renderer.js").read_text().replace("</script", "<\\/script"))
            .replace("__ITEMS__", json.dumps(items, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__REVIEW__", "false" if (args.no_review or args.examples) else "true")
            .replace("__REVIEWJS__", f"<script>{review_js}</script>" if review_js else ""))
    Path(args.out).write_text(page, encoding="utf-8")
    print(f"{len(items)} items -> {args.out}")


if __name__ == "__main__":
    main()
