"""Count Gemara rows filed as commentary: a Rashi/Tosafot line lying inside the Gemara column
(same x-span as the Gemara's own lines) between the Gemara's first and last rows. When one is
found, the Gemara's words were squeezed onto the rows around it, so a segment's highlight
starts or ends a row off (Bava Metzia 3a.14). No images needed.

    python -m page_layout.scan_slips [OUT_DIR]      # default page_layout/out
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def slips(j: dict) -> list:
    g = [L["box"] for L in j.get("gemara", []) if L["box"][2] > 0]
    if len(g) < 3:
        return []
    gx = np.median([b[0] for b in g]); gw = np.median([b[2] for b in g])
    col = [b for b in g if abs(b[0] - gx) < 0.05 * gw and abs(b[2] - gw) < 0.1 * gw]
    if not col:
        return []
    y0 = min(b[1] for b in col); y1 = max(b[1] + b[3] for b in col)
    out = []
    for name in ("rashi", "tosafot"):
        for L in j.get(name, []):
            x, y, w, h = L["box"]
            if y > y0 and y + h < y1 and x >= gx - 0.05 * gw and x + w <= gx + gw + 0.05 * gw and w > 0.5 * gw:
                out.append((name, L["box"]))
    return out


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out"
    tot = hit = rows = 0
    flagged_hit = 0
    hits = []
    for p in sorted(out.glob("*/*.json")):
        if p.name.startswith("_"):
            continue
        j = json.loads(p.read_text())
        tot += 1
        s = slips(j)
        if s:
            hit += 1; rows += len(s)
            fl = any(f.startswith("gemara") for f in j["qc"]["flags"])
            flagged_hit += fl
            hits.append(f"{p.parent.name} {p.stem} {len(s)}{' (flagged)' if fl else ''}")
    print(f"{tot} amudim, {hit} with a Gemara row filed as commentary ({rows} rows); "
          f"{hit - flagged_hit} of them not flagged")
    print("\n".join(hits[:40]))


if __name__ == "__main__":
    main()
