#!/usr/bin/env python3
"""Side-by-side page for the lead-vs-summary test (2026-12-06): for each sugya, the original diagram, the hand fix,
and the diagrams from the two prompt versions (results/cmp_lead, results/cmp_summary), all drawn by the shared renderer.

    python3 build_diagram_compare.py [--out PATH]
"""
import argparse
import glob
import html
import json
from pathlib import Path

import build_diagram_review as R

HERE = Path(__file__).parent
S1 = R.RESULTS / "sample1"
CASES = [  # daf, diagram index in sample1 (1-based), span
    ("bekhorot_14", 1, "13b.7-13b.14"),
    ("bava_metzia_5", 3, "5a.7-5a.13"),
    ("bava_metzia_9", 2, "9a.8-9a.15"),
    ("bekhorot_10", 1, "10a.4-10b.8"),
]


def diagrams(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return d["diagrams"] if isinstance(d, dict) else d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "outline" / "diagrams" / "compare_lead_summary.html"))
    args = ap.parse_args()
    items = []
    for daf, i, span in CASES:
        f = glob.glob(str(S1 / f"{daf}__*.json"))[0]
        lo, hi = span.split("-")
        grp = f"{R.book_of(daf)} {daf.split('_')[-1]} · {lo}–{hi}"
        versions = [("1 · Original (sample run)", [diagrams(f + ".before_lead")[i - 1]]),
                    ("2 · Hand fix (separate boxes)", [diagrams(f)[i - 1]])]
        for run, lab in [("cmp_lead", "3 · New run A: separate boxes"), ("cmp_summary", "4 · New run B: summary + source link")]:
            p = R.RESULTS / run / f"{daf}__span.json"
            ds = diagrams(p) if p.exists() else []
            versions.append((lab + (f" ({len(ds)} diagrams)" if len(ds) > 1 else "") + ("" if ds else ": no result"), ds))
        first = True
        for lab, ds in versions:
            for d in ds:
                d = dict(d)
                d["_gemara"] = R.gemara_lines(daf, {"from": lo, "to": hi}) if first else []
                first = False
                d["daf"], d["_group"] = lab, grp
                items.append(d)
    page = (R.PAGE.replace("__TITLE__", "Sugya diagrams: separate boxes or a summary?")
            .replace("__LEDE__", html.escape(
                "Four sugyot that open with an exchange before their question. For each: the original diagram, the hand fix, "
                "and two fresh runs on the sugya's own lines. Run A draws the exchange as separate boxes (challenge, answer) "
                "before the question; run B sums it up in the context box with a Source link to the lines it rests on."))
            .replace("__VCL__", R.VC_LIGHT).replace("__VCD__", R.VC_DARK)
            .replace("__RCSS__", (R.REND / "outline-renderer.css").read_text())
            .replace("__RJS__", (R.REND / "outline-renderer.js").read_text().replace("</script", "<\\/script"))
            .replace("__ITEMS__", json.dumps(items, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__REVIEW__", "false").replace("__REVIEWJS__", ""))
    page = "<!DOCTYPE html><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n" + page
    Path(args.out).write_text(page, encoding="utf-8")
    print(f"{len(items)} diagrams -> {args.out}")


if __name__ == "__main__":
    main()
