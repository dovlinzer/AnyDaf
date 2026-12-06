"""Rerun a chosen set of amudim, in page order, over the existing out/.

    python -m page_layout.rerun LIST.txt [--keep-images]

LIST.txt: one "Tractate<TAB>12b" per line. Each amud's commentary carry-over feeds the next one,
so when a rerun changes an amud's carry_out, the following amud is rerun too (and so on).
Scans are downloaded again and deleted afterwards (unless already cached). Log: rerun.log.
"""
from __future__ import annotations

import json
import sys
import time

from . import fetch
from .run import OUT, amud_json
from .run_all import tractate_pages

LOG = fetch.HERE / "rerun.log"


def log(msg):
    print(msg, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(msg + "\n")


def main():
    keep = "--keep-images" in sys.argv
    want = {}
    for line in open(sys.argv[1], encoding="utf-8"):
        if line.strip():
            t, a = line.rstrip("\n").split("\t")
            want.setdefault(t, set()).add(a)
    log(f"=== rerun {sys.argv[1]} {time.strftime('%Y-%m-%d %H:%M')} ===")
    n = 0
    for t, amudim in tractate_pages():
        if t not in want:
            continue
        chain = False                      # the previous amud's carry_out changed
        for daf, amud in amudim:
            key = f"{daf}{amud}"
            if key not in want[t] and not chain:
                continue
            p = OUT / t / f"{key}.json"
            old = json.loads(p.read_text()) if p.exists() else None
            img = fetch.CACHE / "img" / t / f"{key}.jpg"
            had = img.exists()
            try:
                if not fetch.gemara(t, daf, amud):
                    chain = False
                    continue
                j = amud_json(t, daf, amud)
                if not j:
                    chain = False
                    continue
                p.write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")))
                chain = bool(old) and old.get("carry_out") != j.get("carry_out")
                n += 1
                fl = j["qc"]["flags"]
                log(f"  {t} {key}{' (carry)' if key not in want[t] else ''}: "
                    f"{'FLAGGED: ' + '; '.join(fl) if fl else 'ok'}")
            except Exception as e:
                log(f"  {t} {key}: ERROR {type(e).__name__}: {e}")
                chain = False
            finally:
                if not had and not keep and img.exists():
                    img.unlink()
    log(f"=== rerun done: {n} amudim {time.strftime('%Y-%m-%d %H:%M')} ===")


if __name__ == "__main__":
    main()
