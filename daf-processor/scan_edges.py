"""Find stray border lines at the edges of the Vilna page scans (check only, changes nothing).

The scans the website and apps show (Google Drive files listed in AnyTorahWeb's pages.json)
often carry a thin dark line along an edge, left over from scanning. This script downloads
each scan (Drive's thumbnail at 1600px wide, enough to see the lines; the edges are measured
as fractions of the page, so they carry over to the full-size file), measures the outer band
of each edge, and reports the lines it finds and how close the nearest printed text is.

    venv/bin/python scan_edges.py check            # all scans, resumable -> outline/scan_edges/results.jsonl
    venv/bin/python scan_edges.py check --only Bava_Metzia
    venv/bin/python scan_edges.py report           # summary + review page outline/scan_edges/review.html

A line: a run of rows (top/bottom) or columns (left/right) in the outer BAND of the page whose
darkest unbroken stroke runs at least COVER of the edge's length. Text is broken up by
letter and word spaces, so the rule tells a scanning line from print. `gap` is the clean space between the line and the
first ink further in; a small gap means whitening the line needs a closer look.
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as cf
import json
import sys
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
PAGES = HERE.parent.parent / "AnyTorah" / "AnyTorahWeb" / "public" / "pages.json"
OUT = HERE / "outline" / "scan_edges"
RESULTS = OUT / "results.jsonl"
CROPS = OUT / "crops"

WIDTH = 1600      # thumbnail width to download
BAND = 0.015      # outer share of the page searched for a line
DARK = 170        # a pixel darker than this counts as ink
COVER = 0.05      # a line: one unbroken dark run of at least this share of the edge (no letter is that wide)
CLOSE = 1         # no closing of breaks: footnote text closes into long runs otherwise
INK = 0.02        # a row/column with at least this share of dark pixels counts as printed text
BRIDGE = 0.0012    # pieces of one line are at most this far apart (share of the page)
REACH = 0.02       # a line never reaches further in than this
SOFT = 0.01       # a line's faint shoulders: still part of it above this share


def amud_name(page: int) -> str:
    """pages.json numbering (TalmudPageManager): 2 -> 2a, 3 -> 2b, 4 -> 3a ..."""
    return f"{page // 2 + 1}{'a' if page % 2 == 0 else 'b'}"


def download(fid: str) -> np.ndarray | None:
    url = f"https://drive.google.com/thumbnail?id={fid}&sz=w{WIDTH}"
    for attempt in range(4):
        try:
            data = urllib.request.urlopen(url, timeout=90).read()
            img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
            if img is not None:
                return img
        except OSError:
            pass
        time.sleep(4 * (attempt + 1))
    return None


def longest_runs(dark: np.ndarray) -> np.ndarray:
    """Longest run of dark pixels in each row, as a share of the row, after closing small breaks."""
    d = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, CLOSE), np.uint8))
    pad = np.zeros((d.shape[0], 1), np.int8)
    e = np.diff(np.hstack([pad, d.astype(np.int8), pad]), axis=1)
    out = np.zeros(d.shape[0])
    r1, c1 = np.nonzero(e == 1)
    r2, c2 = np.nonzero(e == -1)   # same order: each start is followed by its end in the same row
    if len(r1):
        np.maximum.at(out, r1, c2 - c1)
    return out / d.shape[1]


def edge(runs: np.ndarray, profile: np.ndarray, band: int, n: int) -> dict | None:
    """runs: longest dark run per row (or column); profile: dark-pixel share per row; both ordered
    from the edge inward and measured away from the two neighboring edges (so their own lines
    don't count here)."""
    hits = [i for i in range(band) if runs[i] >= COVER]
    if not hits:
        return None
    start = end = hits[0]
    for i in hits[1:]:                      # the run of line-like rows, allowing 1-row breaks
        if i - end <= 2:
            end = i
        else:
            break
    while start > 0 and profile[start - 1] > SOFT:            # the line's soft shoulders
        start -= 1
    # a broken or slanting line comes in pieces: take in any further dark rows separated by fewer
    # than BRIDGE blank rows, up to REACH of the page
    bridge, reach = max(2, int(BRIDGE * n)), int(REACH * n)
    i = end + 1
    while i < min(len(profile), reach):
        if profile[i] > SOFT:
            end, i = i, i + 1
        elif i - end > bridge:
            break
        else:
            i += 1
    gap = next((i - end - 1 for i in range(end + 1, len(profile)) if profile[i] >= INK), None)
    return {"from": start, "to": end, "run": round(float(runs[start:end + 1].max()), 2), "gap": gap}


def measure(img: np.ndarray) -> dict:
    h, w = img.shape
    dark = img < DARK
    bw, bh = int(w * BAND), int(h * BAND)
    inner_r, inner_c = dark[:, bw:w - bw], dark[bh:h - bh, :]
    rows, cols = inner_r.mean(axis=1), inner_c.mean(axis=0)
    rruns, cruns = longest_runs(inner_r), longest_runs(inner_c.T)
    out = {"w": w, "h": h}
    for name, run, prof, n in (("top", rruns, rows, h), ("bottom", rruns[::-1], rows[::-1], h),
                               ("left", cruns, cols, w), ("right", cruns[::-1], cols[::-1], w)):
        e = edge(run, prof, int(n * BAND), n)
        if e:
            e["frac"] = round((e["to"] + 1) / n, 4)   # how far in the line reaches, as a share of the page
            out[name] = e
    return out


def crop_strip(img: np.ndarray, side: str, depth: int = 60, scale: int = 1) -> np.ndarray:
    h, w = img.shape
    if side == "top":
        return img[:depth, :]
    if side == "bottom":
        return img[h - depth:, :]
    if side == "left":
        return np.rot90(img[:, :depth], -1)
    return np.rot90(img[:, w - depth:], 1)


def check_one(job):
    tractate, page, fid = job
    img = download(fid)
    if img is None:
        return {"tractate": tractate, "page": page, "amud": amud_name(page), "fid": fid, "error": "download failed"}
    m = measure(img)
    rec = {"tractate": tractate, "page": page, "amud": amud_name(page), "fid": fid, **m}
    sides = [s for s in ("top", "bottom", "left", "right") if s in m]
    if sides:
        d = CROPS / tractate
        d.mkdir(parents=True, exist_ok=True)
        for s in sides:
            strip = crop_strip(img, s)
            cv2.imwrite(str(d / f"{rec['amud']}_{s}.jpg"), strip, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return rec


def check(only: list[str] | None, workers: int):
    pages = json.loads(PAGES.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    done = set()
    if RESULTS.exists():
        for line in RESULTS.read_text().splitlines():
            r = json.loads(line)
            if "error" not in r:
                done.add((r["tractate"], r["page"]))
    jobs = [(t, int(p), fid) for t, d in pages.items() for p, fid in d.items()
            if (not only or t in only) and (t, int(p)) not in done]
    jobs.sort(key=lambda j: (list(pages).index(j[0]), j[1]))
    print(f"{len(jobs)} scans to check ({len(done)} already done)", flush=True)
    t0, n, found = time.time(), 0, 0
    with RESULTS.open("a") as f, cf.ThreadPoolExecutor(workers) as ex:
        for rec in ex.map(check_one, jobs):
            f.write(json.dumps(rec) + "\n")
            f.flush()
            n += 1
            found += any(s in rec for s in ("top", "bottom", "left", "right"))
            if n % 100 == 0 or n == len(jobs):
                print(f"  {n}/{len(jobs)}  with lines: {found}  ({time.time() - t0:.0f}s)", flush=True)


def load() -> list[dict]:
    latest = {}
    for line in RESULTS.read_text().splitlines():
        r = json.loads(line)
        latest[(r["tractate"], r["page"])] = r
    return list(latest.values())


def report():
    recs = load()
    sides = ("top", "bottom", "left", "right")
    errs = [r for r in recs if "error" in r]
    ok = [r for r in recs if "error" not in r]
    lined = [r for r in ok if any(s in r for s in sides)]
    close = [r for r in lined if any(s in r and (r[s]["gap"] is None or r[s]["gap"] < 6) for s in sides)]
    lines = [f"Scans checked: {len(ok)}  (download failed: {len(errs)})",
             f"With a line on at least one edge: {len(lined)}",
             "By edge: " + ", ".join(f"{s} {sum(s in r for r in ok)}" for s in sides),
             f"Line within 6px of text (needs a closer look): {len(close)}",
             "", "By tractate (scans with lines / checked):"]
    by = {}
    for r in ok:
        b = by.setdefault(r["tractate"], [0, 0])
        b[1] += 1
        b[0] += any(s in r for s in sides)
    lines += [f"  {t}: {a}/{b}" for t, (a, b) in by.items()]
    reach = sorted(r[s]["frac"] for r in lined for s in sides if s in r)
    if reach:
        q = lambda p: reach[min(len(reach) - 1, int(p * len(reach)))]
        lines += ["", f"How far in the lines reach (share of the page): median {q(.5):.4f}, 90% {q(.9):.4f}, max {reach[-1]:.4f}"]
    (OUT / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    write_review(lined, close, errs)


def write_review(lined, close, errs):
    """A page of edge strips: every 'close to text' case, then a sample of the rest."""
    import random
    random.seed(7)
    rest = [r for r in lined if r not in close]
    sample = close + random.sample(rest, min(80, len(rest)))
    cards = []
    for r in sample:
        strips = []
        for s in ("top", "bottom", "left", "right"):
            if s not in r:
                continue
            p = CROPS / r["tractate"] / f"{r['amud']}_{s}.jpg"
            if not p.exists():
                continue
            b64 = base64.b64encode(p.read_bytes()).decode()
            e = r[s]
            strips.append(f"<div class=s><div class=l>{s}: rows {e['from']}–{e['to']} of the edge, "
                          f"longest stroke {e['run']}, gap to text {e['gap']}</div>"
                          f"<img src='data:image/jpeg;base64,{b64}'></div>")
        flag = " close" if r in close else ""
        cards.append(f"<div class='c{flag}'><h3>{r['tractate']} {r['amud']}"
                     f"{' · close to text' if flag else ''}</h3>{''.join(strips)}</div>")
    html = f"""<!DOCTYPE html><html><head><meta charset=utf-8><title>Scan edge lines: review</title>
<style>body{{font:14px system-ui;margin:20px;color:#222}} .c{{border:1px solid #ddd;margin:0 0 16px;padding:8px 12px;border-radius:6px}}
.c.close{{border-color:#c80}} h3{{margin:0 0 6px;font-size:15px}} .s{{margin:4px 0 10px}} .l{{color:#666;font-size:12px}}
.s img{{width:100%;max-width:1600px;display:block;border:1px solid #eee;image-rendering:pixelated}}</style></head><body>
<h1>Scan edge lines</h1><p>{len(lined)} scans have a line on at least one edge. Shown: all {len(close)} where the line
sits within 6px of text (orange), then a random {len(sample) - len(close)} of the rest. Each strip is the outer 60px of
that edge at 1600px page width; left and right strips are turned on their side. Download failures: {len(errs)}.</p>
{''.join(cards)}</body></html>"""
    (OUT / "review.html").write_text(html)
    print(f"review page: {OUT / 'review.html'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "report"])
    ap.add_argument("--only", help="comma-separated tractates as in pages.json")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "check":
        check(a.only.split(",") if a.only else None, a.workers)
    else:
        report()
