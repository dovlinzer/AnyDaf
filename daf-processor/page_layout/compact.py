"""The site's version of an amud's layout: what the web page (and later the apps) draws over the
scan, in fractions of the page so any image size fits. About 13 KB an amud, against ~110 KB for
the full result in out/.

    {"g": {Gemara label: [[x, y, w, h], ...]},   one box per printed line
     "w": {Gemara label: [[y, h, x, w, i, x, w, i, ...], ...]},  its printed words, a row per
                                                  printed line: in ten-thousandths of the page, each
                                                  word's x and width and its place in the line
                                                  (Wikisource's count, which matches Sefaria's)
     "c": [{who, on, boxes, dh, text, w}],        Rashi / Tosafot comments: the Gemara label each
                                                  glosses, its boxes, opening words, full text, words
     "rough": bool}
A right-click on a word opens the dictionary at it (AnyDafWeb's pageHelp).                               the aligner flagged this amud's Gemara

Used by AnyDafWeb/prototype/build_prototype.py (dafim with an outline carry it in their data file)
and by upload_r2.py (every amud, to Cloudflare R2 for any daf)."""
from __future__ import annotations

import json
import re

from . import fetch
OUT = fetch.HERE / "out"     # page_layout.run's results (not imported from run, which needs numpy)

COMMENTATORS = (("rashi", "Rashi"), ("tosafot", "Tosafot"))


def site_layout(tractate: str, amud: str) -> dict | None:
    """tractate as named in out/ (the scans' spelling); None when page_layout hasn't run for it."""
    p = OUT / tractate / f"{amud}.json"
    if not p.exists():
        return None
    j = json.loads(p.read_text(encoding="utf-8"))
    W, H = j["image"]["w"], j["image"]["h"]
    fr = lambda b: [round(b[0] / W, 4), round(b[1] / H, 4), round(b[2] / W, 4), round(b[3] / H, 4)]
    g = {ref: [fr(b) for b in boxes] for ref, boxes in j["segments"].items() if re.fullmatch(r"\d+[ab]\.\d+", ref)}
    words = {}                                # segment ref -> its printed words
    for stream in ("gemara", "rashi", "tosafot"):
        for line in j.get(stream) or []:
            for w in line["words"]:
                toks = w.get("toks") or []
                if len(toks) == 1 and w.get("box"):
                    ref, i = toks[0]
                    words.setdefault(ref, {}).setdefault(id(line), []).append((w["box"], i))
    k4 = lambda v, d: round(v / d * 10000)
    def rows(ref):
        out = []
        for ws in (words.get(ref) or {}).values():
            y0 = min(b[1] for b, _ in ws); y1 = max(b[1] + b[3] for b, _ in ws)
            r = [k4(y0, H), k4(y1 - y0, H)]
            for b, i in ws:
                r += [k4(b[0], W), k4(b[2], W), i]
            out.append(r)
        return out
    gw = {ref: rows(ref) for ref in g if ref in words}
    # Full comment texts from Sefaria's Vilna edition (page_layout's own cache), for this amud and
    # the previous one, since a comment can run over from it; split at the dibbur ha'matchil.
    n, side = int(amud[:-1]), amud[-1]
    pd, pa = fetch.previous_amud(n, side)
    texts = {}
    for _, who in COMMENTATORS:
        for d_, a_ in ((pd, pa), (n, side)):
            try:
                texts.update(fetch.commentary(who, tractate, d_, a_))
            except Exception:                 # not cached and offline: fall back to placed words
                pass
    c, seen = [], set()
    for stream, who in COMMENTATORS:
        for line in j.get(stream) or []:
            for w in line["words"]:
                for ref, _ in w.get("toks") or []:
                    m = re.search(r"(\d+[ab]):(\d+):\d+$", ref)
                    if not m or ref in seen or not j["segments"].get(ref):
                        continue
                    seen.add(ref)
                    full = texts.get(ref, "")
                    sep = next((x for x in (" - ", ". ") if x in full[:120]), None)
                    dh, rest = (full.split(sep, 1) if sep else ("", full))
                    c.append({"who": ref.split(" on ")[0], "on": f"{m.group(1)}.{m.group(2)}",
                              "boxes": [fr(b_) for b_ in j["segments"][ref]], "dh": dh.strip(), "text": rest.strip(),
                              "w": rows(ref)})
    rough = any(f.startswith("gemara") for f in j["qc"].get("flags", []))
    return {"g": g, "w": gw, "c": c, "rough": rough}
