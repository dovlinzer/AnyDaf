"""Review page for the overview charts (outline/overview_charts/*.json): each chart drawn by the site's own
renderer, with its scope, sources and the questions for the author. No API.

    python build_overview_review.py            # writes outline/overview_charts/review.html
"""
import html, json
from pathlib import Path

DP = Path(__file__).parent
OV = DP / "outline" / "overview_charts"
R = DP.parent / "AnyDafWeb" / "renderer"
ORDER = ["arba_shomrim", "avot_nezikin", "korbanot", "tumah_levels", "lamed_tet_melakhot"]


def main():
    charts = [json.loads((OV / f"{k}.json").read_text()) for k in ORDER if (OV / f"{k}.json").exists()]
    data = json.dumps(charts, ensure_ascii=False).replace("</", "<\\/")
    nav = "".join(f'<a href="#{c["id"].replace("_", "-")}">{html.escape(c["chart"]["title"].replace("*", ""))}</a>' for c in charts)
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Overview charts: drafts</title>
<meta name="claude:search" content="Draft overview charts for Talmud study: the four bailees, the four primary categories of damage, the animal offerings, the levels of ritual impurity and the 39 labors of Shabbat. Each chart is shown as it would appear on the study site, with its sources and open questions for review.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Frank+Ruhl+Libre:wght@400;500;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE: a calm study reference, like a printed yeshiva handbook's appendix.
   IDEA: a bound set of reference tables, each with its sources in the margin.
   PICTURE: the charts themselves, drawn by the site's renderer.
   COLOUR and TYPE: the site's own: navy ink on white, Frank Ruhl Libre for titles, Inter for text.
   LAYOUT: one column, a row of links to each chart, then chart, sources, questions. */
:root{{color-scheme:light;--bg:#fff;--ink:#1d2433;--muted:#5b6478;--line:#dce0ea;--blue:#1B3A8A;--soft:#f4f6fb;--amber:#9a5b00}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
header{{padding:32px max(5vw,16px) 12px;border-bottom:1px solid var(--line)}}
h1{{font:700 clamp(28px,4vw,40px)/1.1 "Frank Ruhl Libre",serif;margin:0 0 8px;color:var(--blue);text-wrap:balance}}
header p{{margin:0;color:var(--muted);max-width:70ch}}
nav{{display:flex;flex-wrap:wrap;gap:6px 14px;padding:12px max(5vw,16px);border-bottom:1px solid var(--line);font-size:14px}}
nav a{{color:var(--blue);text-decoration:none}}nav a:hover{{text-decoration:underline}}
main{{max-width:1240px;margin:0 auto;padding:0 max(5vw,16px) 60px}}
section.ov{{padding:28px 0;border-bottom:1px solid var(--line)}}
.scope{{font-size:14px;color:var(--muted);margin:0 0 10px}}
.scope b{{color:var(--ink);font-weight:600}}
.cols{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px;margin-top:14px}}
@media(max-width:800px){{.cols{{grid-template-columns:minmax(0,1fr)}}}}
.cols h3{{font:600 13px/1.2 Inter,sans-serif;color:var(--muted);margin:0 0 6px}}
.cols ul{{margin:0;padding-inline-start:18px;font-size:14px}}.cols li{{margin:3px 0}}
.rev{{background:#fff8ec;border:1px solid #f0dcb4;border-radius:10px;padding:12px 14px}}
.rev h3{{color:var(--amber)}}
.pt{{margin-inline-start:auto;display:inline-flex;align-items:center;gap:6px;color:var(--ink);font-weight:500;cursor:pointer}}
.draft{{display:inline-block;font:600 11px/1 Inter,sans-serif;padding:4px 8px;border-radius:99px;background:#fff3dc;color:var(--amber);vertical-align:middle;margin-inline-start:8px}}
.ado .ado-node{{border:0}}
.ado-chart caption{{display:none}}
</style>
<style>{(R / "outline-renderer.css").read_text()}</style>
</head><body>
<div hidden>{(DP / "outline" / "sprite.svg").read_text()}</div>
<header><h1>Overview charts <span class="draft">Drafts for review</span></h1>
<p>Reference charts for topics that run through a whole masechet or perek, drawn as they would appear on the site. Pictures and colored row groups show how a chart can look; the switch above turns the pictures off, as a reader could in Settings. Each chart lists its sources and the questions I have for you. The cells were written from the Mishnah, Gemara and Rambam cited beside them.</p></header>
<nav>{nav}<label class="pt"><input type="checkbox" id="picTog" checked> Pictures</label></nav>
<main id="list"></main>
<script>{(R / "outline-renderer.js").read_text()}</script>
<script>
{{
const CH={data};
const O=window.AnyDafOutline, esc=O.esc, md=O.md;
const scope=c=>c.scope.map(s=>'<b>'+esc(s.tractate)+'</b>'+(s.perakim?' ch. '+s.perakim.join(', '):'')+(s.note?' ('+md(s.note)+')':'')).join(' · ');
const main=document.getElementById('list');
main.innerHTML=CH.map(c=>`<section class="ov" id="${{c.id.replace(/_/g,'-')}}"><p class="scope">For: ${{scope(c)}}</p><div class="chart"></div>
<div class="cols"><div><h3>Sources</h3><ul>${{c.sources.map(s=>'<li><b>'+esc(s.ref)+'</b>'+(s.note?': '+md(s.note):'')+'</li>').join('')}}</ul></div>
<div class="rev"><h3>Questions for you</h3><ul>${{(c.review||[]).map(r=>'<li>'+md(r)+'</li>').join('')}}</ul></div></div></section>`).join('');
document.getElementById('picTog').onchange=e=>main.classList.toggle('ado-nopics',!e.target.checked);
CH.forEach((c,i)=>O.render(main.children[i].querySelector('.chart'),{{outline:{{sections:[{{id:c.id,title:c.title,gist:c.intro,chart:c.chart}}]}},glance:false}}));
}}
</script>
</body></html>
"""
    out = OV / "review.html"
    out.write_text(page)
    print("wrote", out, len(page) // 1024, "KB,", len(charts), "charts")


if __name__ == "__main__":
    main()
