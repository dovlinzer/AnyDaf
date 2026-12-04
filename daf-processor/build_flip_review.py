#!/usr/bin/env python3
"""Review page for the phrase flip cards: each line's Hebrew phrases beside Sonnet's and Haiku's English pieces.

    venv/bin/python build_flip_review.py   -> outline/flip_phrases/review.html
"""
import html
import json
import re
from pathlib import Path

from flip_phrases_pass import OUT, site_items, split_he

MODELS = ["sonnet"]


def md(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
    return s.replace("*", "")


def main():
    res = {m: {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (OUT / m).glob("*.json") if f.stem != "usage"}
           for m in MODELS}
    usage = {m: json.loads((OUT / m / "usage.json").read_text()) for m in MODELS if (OUT / m / "usage.json").exists()}
    dafim = site_items()
    secs, nav = [], []
    tot = {"lines": 0, "multi": 0, **{m: 0 for m in MODELS}, "same": 0}
    for base, items in dafim.items():
        rows = []
        for it in items:
            ph = split_he(it["he"])
            tot["lines"] += 1
            if len(ph) < 2:
                continue
            tot["multi"] += 1
            got = {m: res[m].get(base, {}).get(it["l"]) for m in MODELS}
            for m in MODELS:
                tot[m] += bool(got[m])
            same = False
            tot["same"] += bool(same)
            cells = []
            for i, p in enumerate(ph):
                c = [f'<td class="he" dir="rtl">{html.escape(p)}</td>']
                for m in MODELS:
                    g = got[m]
                    tail = g[i].get("full", g[i]["en"])[len(g[i]["en"]):] if g else ""
                    c.append(f'<td class="en">{md(g[i]["en"])}<span class="cut">{md(tail)}</span></td>' if g else
                             ('<td class="en none" rowspan="%d">Whole line (not divided)</td>' % len(ph) if i == 0 else ""))
                cells.append("<tr>" + "".join(c) + "</tr>")
            rows.append(f'<tbody class="ln{" same" if same else ""}"><tr><th colspan="2">{it["l"]}'
                        f'{" · both models agree" if same else ""}</th></tr>{"".join(cells)}</tbody>')
        name = base.replace("_", " ").title()
        nav.append(f'<a href="#{base}">{name}</a>')
        secs.append(f'<h2 id="{base}">{name}</h2><table>{"".join(rows)}</table>')
    cost = " · ".join(f'{m.title()} ${u["usd"]:.2f}' for m, u in usage.items())
    summary = (f'{len(dafim)} dafim, {tot["lines"]} lines, {tot["multi"]} with two or more phrases. '
               f'Divided: {tot["sonnet"]}. Cost so far: {cost}.')
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Phrase flip cards: pilot review</title><style>
body{{font:15px/1.45 -apple-system,system-ui,sans-serif;margin:0 auto;max-width:1100px;padding:16px;color:#222}}
h1{{font-size:1.4rem;margin:.2em 0}} h2{{margin-top:2em;border-bottom:2px solid #1B3A8A;color:#1B3A8A}}
.nav{{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}} .nav a{{font-size:.8rem;padding:2px 8px;border:1px solid #ccd;border-radius:99px;text-decoration:none;color:#1B3A8A}}
table{{border-collapse:collapse;width:100%}} th{{text-align:left;font-size:.8rem;color:#666;padding:14px 4px 4px;font-weight:600}}
td{{border:1px solid #e3e3ea;padding:6px 8px;vertical-align:top}} td.he{{font-family:"Frank Ruhl Libre","Times New Roman",serif;font-size:1.15rem;width:32%}}
.cut{{color:#b9b9c4;text-decoration:line-through;text-decoration-color:#d6d6de}} .cut b{{color:#b9b9c4}} td.en{{width:68%;color:#111}} td.en b{{color:#1B3A8A}} td.none{{color:#999;font-style:italic;background:#fafafa}}
thead th{{position:sticky;top:0;background:#fff;color:#222;font-size:.9rem}}
label{{font-size:.9rem}} body.hide .same{{display:none}}
@media (max-width:700px){{td.he{{font-size:1rem}} body{{padding:8px;font-size:14px}}}}
</style></head><body>
<h1>Phrase flip cards: pilot review</h1>
<p>Each line of the Gemara split into phrases at Davidson's Hebrew punctuation (a phrase of one or two words joins its neighbor), with Davidson's own English divided to match. Right: Davidson's English for the phrase, as Sonnet divided it; <span class="cut">struck-through gray</span> is the translator's explanation dropped from the card (anything after the phrase's last bold word, unless it is a short ending that completes it). Bold = Davidson's literal translation; plain = his added explanation. Nothing is reworded; the pieces are cut from his English.</p>
<p><b>{summary}</b></p>

<div class="nav">{"".join(nav)}</div>
<table><thead><tr><th>Hebrew phrase</th><th>English (Sonnet)</th></tr></thead></table>
{"".join(secs)}
</body></html>"""
    out = OUT / "review.html"
    out.write_text(page, encoding="utf-8")
    print(out, f"{len(page) / 1e6:.1f} MB", summary)


if __name__ == "__main__":
    main()
