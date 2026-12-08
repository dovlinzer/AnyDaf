"""Perek ranges for the masechtot the overview charts name (outline/overview_charts/*.json, scope), from Sefaria's
index (its "Chapters" structure). Writes outline/overview_charts/perakim.json: {tractate: [[first daf, last daf], ...]},
perek 1 first, each daf a number (a perek that ends on 21a and the next that starts there both hold daf 21).
The site uses it to mark a chart "this perek". Run again after a chart names a new masechet. No API cost.

    venv/bin/python overview_perakim.py
"""
import json, re, urllib.request
from pathlib import Path

OV = Path(__file__).parent / "outline" / "overview_charts"


def ranges(tractate):
    url = "https://www.sefaria.org/api/index/" + tractate.replace(" ", "_")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "overview-charts"})) as r:
        d = json.load(r)
    out = []
    for n in d["alts"]["Chapters"]["nodes"]:
        m = re.search(r"(\d+)[ab](?::\d+)?-(\d+)[ab]", n["wholeRef"])
        if m:
            out.append([int(m.group(1)), int(m.group(2))])
    return out


def main():
    names = sorted({s["tractate"] for f in OV.glob("*.json") if f.name != "perakim.json"
                    for s in json.loads(f.read_text()).get("scope", [])})
    res = {t: ranges(t) for t in names}
    (OV / "perakim.json").write_text(json.dumps(res, indent=1) + "\n")
    print({t: len(v) for t, v in res.items()})


if __name__ == "__main__":
    main()
