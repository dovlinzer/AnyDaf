"""Whiten the stray border lines at the edges of the Vilna page scans (see scan_edges.py).

Works on the full-size originals on Google Drive. Each edge is measured again at full size with
scan_edges.measure(), and the strip from the page edge to the end of the line is painted white.
Only that outer strip changes: the lines sit in the outer ~1% of the page, outside the print, and
the image keeps its size, so the word boxes of the live-text layer (fractions of the page) stay put.

    venv/bin/python clean_scans.py test PAGES...     # e.g. "Bava Metzia:5" -> outline/scan_edges/test/ before/after
    venv/bin/python clean_scans.py run [--only T] [--limit N] [--workers 4] [--dry-run]
        clean the scans with a line (results.jsonl) and replace them on Drive, same file ID. Before each
        upload the current Drive revision is marked "keep forever", so every original stays in the file's
        version history (Drive: Manage versions). Log: outline/scan_edges/clean_log.jsonl (resumable).
        Signs in through rclone's "gdrive" remote (rclone config create gdrive drive scope=drive).

PAGES are "Tractate:page" in pages.json's numbering (2 = 2a, 3 = 2b, 4 = 3a ...).
An edge whose line comes within MIN_GAP px of print is left alone and listed for a look.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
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


# ---- Drive, through rclone's sign-in ----
import subprocess, threading, hashlib
_tok_lock = threading.Lock()
_tok = {"t": None}
API = "https://www.googleapis.com/drive/v3/files/"


def token(refresh=False) -> str:
    with _tok_lock:
        if refresh or not _tok["t"]:
            if refresh:      # any rclone call refreshes an expired token and saves it
                subprocess.run(["rclone", "about", "gdrive:"], capture_output=True)
            d = json.loads(subprocess.check_output(["rclone", "config", "dump"]))
            _tok["t"] = json.loads(d["gdrive"]["token"])["access_token"]
        return _tok["t"]


def drive(method: str, url: str, body: bytes | None = None, ctype: str = "application/json") -> dict:
    for attempt in range(6):
        req = urllib.request.Request(url, data=body, method=method,
                                     headers={"Authorization": f"Bearer {token(attempt > 0 and _last401[0])}", "Content-Type": ctype})
        _last401[0] = False
        try:
            return json.loads(urllib.request.urlopen(req, timeout=180).read() or b"{}")
        except urllib.error.HTTPError as e:
            if e.code == 401:
                _last401[0] = True
            elif e.code not in (403, 429, 500, 502, 503, 504):
                raise RuntimeError(f"{e.code} {e.read()[:300]!r}")
        except OSError:
            pass
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Drive call failed: {method} {url}")


_last401 = [False]


def replace_on_drive(fid: str, data: bytes, orig_md5: str) -> dict:
    meta = drive("GET", f"{API}{fid}?supportsAllDrives=true&fields=headRevisionId,md5Checksum,capabilities(canModifyContent)")
    if meta.get("md5Checksum") != orig_md5:
        raise RuntimeError("file changed on Drive since download")
    if not meta.get("capabilities", {}).get("canModifyContent"):
        raise RuntimeError("no edit right")
    rev = meta["headRevisionId"]
    drive("PATCH", f"{API}{fid}/revisions/{rev}?supportsAllDrives=true", json.dumps({"keepForever": True}).encode())
    up = drive("PATCH", f"https://www.googleapis.com/upload/drive/v3/files/{fid}?uploadType=media&supportsAllDrives=true"
               "&fields=headRevisionId,md5Checksum", data, "image/jpeg")
    if up.get("md5Checksum") != hashlib.md5(data).hexdigest():
        raise RuntimeError("uploaded checksum mismatch")
    return {"kept_rev": rev, "new_rev": up["headRevisionId"]}


def run(only: list[str], limit: int, workers: int, dry: bool):
    import concurrent.futures as cf
    log_p = OUT / "clean_log.jsonl"
    done = set()
    if log_p.exists():
        for l in log_p.read_text().splitlines():
            r = json.loads(l)
            if r.get("status") in ("replaced", "nothing to clean", "skipped"):
                done.add(r["fid"])
    todo = []
    for l in (OUT / "results.jsonl").read_text().splitlines():
        r = json.loads(l)
        if only and r["tractate"] not in only:
            continue
        if not any(r.get(s) for s in ("top", "bottom", "left", "right")) or r["fid"] in done:
            continue
        todo.append(r)
    todo = todo[:limit] if limit else todo
    print(f"{len(todo)} scans to clean ({len(done)} already done)", flush=True)
    lock = threading.Lock()

    def one(r):
        rec = {"tractate": r["tractate"], "page": r["page"], "amud": r["amud"], "fid": r["fid"]}
        try:
            raw = download_original(r["fid"])
            img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
            cleaned, edges = clean(img)
            rec["edges"] = {k: (v.get("skipped") or v["white_px"]) for k, v in edges.items()}
            if not (cleaned != img).any():
                rec["status"] = "nothing to clean"
            elif dry:
                rec["status"] = "dry run"
            else:
                rec.update(replace_on_drive(r["fid"], encode(cleaned, raw), hashlib.md5(raw).hexdigest()))
                rec["status"] = "replaced"
            if any(v == "print close to the line" for v in rec["edges"].values()):
                rec["look"] = True
        except Exception as e:
            rec["status"], rec["error"] = "error", str(e)[:300]
        with lock:
            with log_p.open("a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    n = {}
    with cf.ThreadPoolExecutor(workers) as ex:
        for i, rec in enumerate(ex.map(one, todo), 1):
            n[rec["status"]] = n.get(rec["status"], 0) + 1
            if rec["status"] == "error" or i % 25 == 0 or i == len(todo):
                print(f"{i}/{len(todo)} {n}" + (f"  ERROR {rec['tractate']} {rec['amud']}: {rec['error']}" if rec["status"] == "error" else ""), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["test", "run"])
    ap.add_argument("pages", nargs="*")
    ap.add_argument("--only", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "test":
        test(a.pages)
    else:
        run([t for t in a.only.split(",") if t], a.limit, a.workers, a.dry_run)
