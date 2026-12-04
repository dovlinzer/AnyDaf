"""Whiten the stray border lines at the edges of the Vilna page scans (see scan_edges.py).

Works on the full-size originals on Google Drive. Each edge is measured again at full size with
scan_edges.measure(), and the strip from the page edge to the end of the line is painted white.
Only that outer strip changes: the lines sit in the outer ~1% of the page, outside the print, and
the image keeps its size, so the word boxes of the live-text layer (fractions of the page) stay put.

    venv/bin/python clean_scans.py test PAGES...     # e.g. "Bava Metzia:5" -> outline/scan_edges/test/ before/after
    venv/bin/python clean_scans.py clean [--only T]  # download, back up, clean -> outline/scan_edges/clean/ (no upload)

PAGES are "Tractate:page" in pages.json's numbering (2 = 2a, 3 = 2b, 4 = 3a ...).
An edge whose line comes within MIN_GAP px of print is left alone and listed for a look.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

import scan_edges as se

HERE = Path(__file__).resolve().parent
OUT = HERE / "outline" / "scan_edges"
PAD = 0.0012       # extra white beyond the line's last row, as a share of the page (about 4 px at full size)
MIN_GAP = 0.002    # leave an edge alone if print starts closer than this to the line (share of the page)


def download_original(fid: str) -> bytes:
    url = f"https://drive.google.com/uc?export=download&id={fid}"
    for attempt in range(4):
        try:
            data = urllib.request.urlopen(url, timeout=120).read()
            if data[:2] == b"\xff\xd8":
                return data
        except OSError:
            pass
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"download failed: {fid}")


def clean(img: np.ndarray) -> tuple[np.ndarray, dict]:
    """The image with its edge lines whitened, and what was done per edge."""
    h, w = img.shape
    m = se.measure(img)
    out, done = img.copy(), {}
    for side in ("top", "bottom", "left", "right"):
        e = m.get(side)
        if not e:
            continue
        n = h if side in ("top", "bottom") else w
        gap = e["gap"]
        if gap is not None and gap < MIN_GAP * n:
            done[side] = {"skipped": "print close to the line", **e}
            continue
        depth = e["to"] + 1 + int(PAD * n)
        if gap is not None:
            depth = min(depth, e["to"] + 1 + gap - 1)       # never into the first row of print
        if side == "top":
            out[:depth, :] = 255
        elif side == "bottom":
            out[h - depth:, :] = 255
        elif side == "left":
            out[:, :depth] = 255
        else:
            out[:, w - depth:] = 255
        done[side] = {"white_px": depth, "share": round(depth / n, 4), **e}
    return out, done


def encode(img: np.ndarray, raw: bytes) -> bytes:
    """JPEG with the original's own quantization tables and resolution, so quality and size stay as they were."""
    import io
    from PIL import Image
    orig = Image.open(io.BytesIO(raw))
    out = io.BytesIO()
    kw = {"qtables": orig.quantization, "optimize": True}
    if orig.info.get("dpi"):
        kw["dpi"] = orig.info["dpi"]
    Image.fromarray(img, mode="L").save(out, "JPEG", **kw)
    return out.getvalue()


def fid_of(spec: str) -> tuple[str, int, str]:
    t, p = spec.rsplit(":", 1)
    return t, int(p), json.loads(se.PAGES.read_text())[t][p]


def test(specs: list[str]):
    d = OUT / "test"
    d.mkdir(parents=True, exist_ok=True)
    for spec in specs:
        t, p, fid = fid_of(spec)
        raw = download_original(fid)
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
        cleaned, done = clean(img)
        name = f"{t.replace(' ', '_')}_{se.amud_name(p)}"
        (d / f"{name}_before.jpg").write_bytes(raw)
        new = encode(cleaned, raw)
        (d / f"{name}_after.jpg").write_bytes(new)
        changed = int((cleaned != img).sum())
        print(f"{spec} ({se.amud_name(p)}): {img.shape[1]}x{img.shape[0]}, {len(raw)//1000} KB -> {len(new)//1000} KB, "
              f"{changed} px whitened")
        for s, x in done.items():
            print(f"   {s}: {x}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["test"])
    ap.add_argument("pages", nargs="*")
    a = ap.parse_args()
    test(a.pages)
