"""Compare page_layout output before and after a change, per set of a rerun.

    python -m page_layout.compare OLD_OUT SETS.json [NEW_OUT]

SETS.json: {set name: [[tractate, amud], ...]} (rerun_2026-12_sets.json). For each set: how many
amudim lost or gained a Gemara flag, Gemara cost/word and unplaced words before and after, how
many still have a Gemara row filed as commentary (scan_slips), and how many Gemara segment boxes
moved. Lists the amudim that got worse.
"""
import json
import sys
from pathlib import Path

from .scan_slips import slips

HERE = Path(__file__).resolve().parent


def gflags(j):
    return [f for f in j["qc"]["flags"] if f.startswith("gemara")]


def main():
    old, sets = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    new = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "out"
    for name, keys in sets.items():
        r = dict(n=0, fixed=0, broke=0, flag_old=0, flag_new=0, slip_old=0, slip_new=0,
                 seg_changed=0, healed=0)
        c_old = c_new = 0.0
        worse = []
        for t, a in keys:
            po, pn = old / t / f"{a}.json", new / t / f"{a}.json"
            if not (po.exists() and pn.exists()):
                continue
            jo, jn = json.loads(po.read_text()), json.loads(pn.read_text())
            r["n"] += 1
            fo, fn = bool(gflags(jo)), bool(gflags(jn))
            r["flag_old"] += fo; r["flag_new"] += fn
            r["fixed"] += fo and not fn; r["broke"] += fn and not fo
            r["slip_old"] += bool(slips(jo)); r["slip_new"] += bool(slips(jn))
            r["healed"] += bool(jn["qc"].get("healed"))
            go = {k: v for k, v in jo["segments"].items() if "." in k and " " not in k}
            gn = {k: v for k, v in jn["segments"].items() if "." in k and " " not in k}
            r["seg_changed"] += go != gn
            co, cn = jo["qc"]["gemara"]["cost_per_word"], jn["qc"]["gemara"]["cost_per_word"]
            c_old += min(co, 5); c_new += min(cn, 5)
            so, sn = jo["qc"]["gemara"]["skip_txt"], jn["qc"]["gemara"]["skip_txt"]
            if (fn and not fo) or cn > co + 0.05 or sn > so + 2 or (slips(jn) and not slips(jo)):
                worse.append(f"{t} {a}: cost {co}->{cn}, unplaced {so}->{sn}, "
                             f"slips {len(slips(jo))}->{len(slips(jn))}, flags {gflags(jn)}")
        n = max(1, r["n"])
        print(f"\n[{name}] {r['n']} amudim: Gemara-flagged {r['flag_old']} -> {r['flag_new']} "
              f"(fixed {r['fixed']}, newly flagged {r['broke']}); with a slipped row "
              f"{r['slip_old']} -> {r['slip_new']}; healed {r['healed']}; Gemara boxes changed on "
              f"{r['seg_changed']}; mean Gemara cost/word {c_old / n:.3f} -> {c_new / n:.3f}")
        for w in worse:
            print("   worse:", w)


if __name__ == "__main__":
    main()
