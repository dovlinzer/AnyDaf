#!/usr/bin/env python3
"""Build the AnyDafWeb prototype: a page with a daf picker, one data file per daf, and page images.

Left: the shared renderer (../renderer/). Right: the daf page image, the Gemara, or the written
shiur, scrolling in step with the outline through its `text` anchors (by amud only for outlines
generated before the anchors existed). Glossary and sages (daf-processor/build_sages.py) as pop-out panels.

    ../../daf-processor/venv/bin/python build_prototype.py --out DIR [--source local|supabase]

--source supabase reads everything back from Supabase (daf_study_aids, daf_text, shiur_content),
as the real web app will; local reads daf-processor's files. Output: DIR/index.html,
DIR/data/<key>.json, DIR/img/<key>_<amud>.jpg (Vilna pages from AnyTorah's image set, resized).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
DP = HERE.parent.parent / "daf-processor"
# The Reference popup (weights, measures, money) comes from the reference kit, the single source
# shared with Illustrated Mishna: measures.json, measures.js, measures.css and img/ are read from
# it on every build and used as they are. Never copy or edit them here; edit the kit, then rebuild
# and redeploy both sites.
MEASURES_KIT = HERE.parent.parent / "AnyMishnahWeb" / "reference-kit"
XREFS_SITE = Path(__file__).resolve().parents[2] / "daf-processor" / "xrefs" / "site"
SAGES_KIT = MEASURES_KIT / "sages"            # shared with Illustrated Mishna; built by daf-processor/sages_kit.py
SUMMARIES = (lambda f: json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})(DP / "outline" / "daf_summaries.json")
# hand-written multiple-choice quizzes for the demo, one file per base daf key (2026-10-16); in production the
# outline pass would write them. Each question: q, options (the right one first), why, line (a Sefaria label).
QUIZZES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (DP / "outline" / "quizzes").glob("*.json")}
sys.path.insert(0, str(DP))
from build_outline_review import clean_svg, uniquify_ids  # noqa: E402
from upload_to_supabase import parse_dir_name  # noqa: E402
from build_outline_review import title_of  # noqa: E402
from build_sages import panel as sages_panel  # noqa: E402

load_dotenv(DP / ".env", override=True)

EDGE = 4
HEB_NUM = {1: "א", 2: "ב", 3: "ג", 4: "ד", 5: "ה", 6: "ו", 7: "ז", 8: "ח", 9: "ט", 10: "י", 20: "כ", 30: "ל",
           40: "מ", 50: "נ", 60: "ס", 70: "ע", 80: "פ", 90: "צ", 100: "ק"}
TRACTATE_HE = {"Chagigah": "חגיגה", "Gittin": "גיטין", "Shabbat": "שבת", "Berakhot": "ברכות",
               "Bava Metzia": "בבא מציעא", "Bava Batra": "בבא בתרא", "Niddah": "נדה", "Kiddushin": "קידושין",
               "Sanhedrin": "סנהדרין", "Yevamot": "יבמות", "Hullin": "חולין"}
DAFIM = ["chagigah_6", "gittin_18", "shabbat_38", "berakhot_31b", "bava_metzia_11", "bava_batra_84",
         "niddah_60", "kiddushin_2", "sanhedrin_6b", "yevamot_33", "hullin_88", "shabbat_21"]
PAGES_JSON = HERE.parent.parent.parent / "AnyTorah" / "AnyTorahWeb" / "public" / "pages.json"
IMG_CACHE = DP / "outline" / ".page_cache"     # downloaded page images, reused across builds
EDITORIAL = ("judgment_calls", "coverage_notes", "runners_up", "tag_questions")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://zewdazoijdpakugfvnzt.supabase.co")


def heb_numeral(n: int) -> str:
    out = ""
    for v in sorted(HEB_NUM, reverse=True):
        while n >= v:
            if n in (15, 16):
                return out + ("טו" if n == 15 else "טז")
            out += HEB_NUM[v]
            n -= v
    return out


def amud_he(label: str) -> str:
    num, side = int(label[:-1]), label[-1]
    return heb_numeral(num) + ("." if side == "a" else ":")


def norm_he(s: str) -> str:
    return re.sub(r"[^\u05D0-\u05EA]", "", re.sub(r"[\u0591-\u05C7]", "", s))


def parse_shiur(text: str | None, order: dict, heb_to_label: dict) -> list[dict]:
    """03_final.md -> display blocks. Each quoted Hebrew/Translation pair is verbatim Sefaria text
    (v10 assembly), so it maps to its label by exact match; the pane syncs on those labels."""
    if not text:
        return []
    blocks, para, quote = [], [], None

    def flush():
        nonlocal para, quote
        if para:
            blocks.append({"t": "p", "x": " ".join(para)})
            para = []
        if quote:
            blocks.append({"t": "q", "pairs": quote})
            quote = None

    for line in text.splitlines():
        st = line.strip()
        m = re.match(r"^\[DAF:(\w+)\]$", st)
        if m:
            flush(); blocks.append({"t": "amud", "x": m.group(1)}); continue
        if st.startswith(">"):
            if para:
                blocks.append({"t": "p", "x": " ".join(para)}); para = []
            quote = quote or []
            body = st.lstrip("> ").strip()
            if body.startswith("**Hebrew/Aramaic:**"):
                he = body[len("**Hebrew/Aramaic:**"):].strip()
                lab = heb_to_label.get(norm_he(he))
                quote.append({"he": he, "en": "", "l": lab, "o": order.get(lab)})
            elif body.startswith("**Translation:**") and quote:
                quote[-1]["en"] = body[len("**Translation:**"):].strip()
            continue
        if not st:
            flush(); continue
        if st.startswith("### "):
            flush(); blocks.append({"t": "h3", "x": st[4:]}); continue
        if st.startswith("## "):
            flush(); blocks.append({"t": "h2", "x": st[3:]}); continue
        if st.startswith("# "):
            flush(); continue
        if st == "---":
            flush(); blocks.append({"t": "hr"}); continue
        if quote:
            flush()
        para.append(st)
    flush()
    return blocks


def clean(nodes):
    for n in nodes or []:
        if isinstance(n.get("illustration"), dict):
            n["illustration"]["svg"] = uniquify_ids(clean_svg(n["illustration"]["svg"]))
        clean(n.get("children"))


def amud_seq(tr_amudim: list[str]) -> list[str]:
    return sorted(tr_amudim, key=lambda a: (int(a[:-1]), a[-1]))


def neighbor(amud: str, step: int) -> str:
    n, side = int(amud[:-1]), amud[-1]
    idx = n * 2 + (side == "b") + step
    return f"{idx // 2}{'ab'[idx % 2]}"


def outline_amudim(outline: dict) -> list[str]:
    """Amudim the outline covers, from its sections' amud fields ("37b–38a", "38b → 39a") and text anchors."""
    found = set()

    def walk(ns):
        for n in ns or []:
            found.update(re.findall(r"\d+[ab]", str(n.get("amud", "")).split("→")[0]))
            # the text anchors too: a Hebrew outline writes its amud labels in Hebrew ("ו.–ו:")
            for k in ("from", "to"):
                if (n.get("text") or {}).get(k):
                    found.add(n["text"][k].split(".")[0])
            walk(n.get("children"))

    walk(outline.get("sections"))
    seq = amud_seq(list(found))
    if not seq:
        return []
    out, a = [], seq[0]
    while True:                      # fill any gap so the text runs continuously
        out.append(a)
        if a == seq[-1]:
            return out
        a = neighbor(a, 1)


class Local:
    def __init__(self):
        self.books = {}

    def aids(self, key, tractate, daf, tag="opus55"):
        if key == "chagigah_6" and tag == "he":     # the hand-written Hebrew model outline
            o = json.loads((DP / "outline" / "example_chagigah_6_he.json").read_text(encoding="utf-8"))
            return o, o["key_terms"]
        if key == "chagigah_6":
            o = json.loads((DP / "outline" / "example_chagigah_6.json").read_text(encoding="utf-8"))
            t = json.loads((DP / "outline" / "key_terms_example_chagigah_6.json").read_text(encoding="utf-8"))
            # the example's own list of sages (as the prompt shows it), not the name-matching guesses,
            # which took the prophet Shmuel in the Gemara's verse for the Amora
            from outline_pass import EXAMPLE_SAGES
            o["sages"] = EXAMPLE_SAGES
            mp = DP / "outline" / "example_chagigah_6.map.json"
            if mp.exists():
                o["map"] = json.loads(mp.read_text(encoding="utf-8"))
            return o, t["key_terms"]
        r = DP / "outline" / "results" / key
        o = json.loads((r / f"04_outline_{tag}.json").read_text(encoding="utf-8"))
        # the argument map (daf-processor/map_pass.py); a Hebrew outline shares the Medium outline's
        # sections, so it takes that map's moves and arrows and keeps its own titles in the boxes
        mp = r / f"05_map_{'opus55_medium' if tag == 'he' else tag}.json"
        if mp.exists():
            m = json.loads(mp.read_text(encoding="utf-8"))
            o["map"] = {k: ({**v, "box": None} if tag == "he" else v) for k, v in m.items()}
        if o.get("key_terms"):                       # newer outlines carry their key terms inside
            return o, o["key_terms"]
        tp = r / "05_key_terms_opus55.json"
        return o, (json.loads(tp.read_text(encoding="utf-8"))["key_terms"] if tp.exists() else [])

    def text(self, tractate, amudim):
        if tractate not in self.books:
            self.books[tractate] = json.loads((DP / "daf_text" / f"{tractate}.json").read_text(encoding="utf-8"))
        am = self.books[tractate]["amudim"]
        return {a: am[a]["segments"] for a in amudim if a in am}

    def shiur(self, key, tractate, daf):
        p = DP / "output" / key / "03_final.md"
        return p.read_text(encoding="utf-8") if p.exists() else None


class Supa:
    def __init__(self):
        k = os.environ.get("SUPABASE_SERVICE_KEY") or sys.exit("SUPABASE_SERVICE_KEY not set")
        self.h = {"apikey": k, "Authorization": f"Bearer {k}"}

    def get(self, table, **q):
        params = {f: f"eq.{v}" for f, v in q.items() if f != "select"}
        params["select"] = q.get("select", "*")
        r = requests.get(f"{SUPABASE_URL}/rest/v1/{table}", headers=self.h, params=params, timeout=60)
        r.raise_for_status()
        return r.json()

    def aids(self, key, tractate, daf):
        rows = self.get("daf_study_aids", tractate=tractate, daf=daf, select="outline,key_terms")
        if not rows:
            sys.exit(f"{key}: no daf_study_aids row for {tractate} {daf}")
        return rows[0]["outline"], rows[0]["key_terms"] or []

    def text(self, tractate, amudim):
        r = requests.get(f"{SUPABASE_URL}/rest/v1/daf_text", headers=self.h, timeout=60,
                         params={"tractate": f"eq.{tractate}", "amud": f"in.({','.join(amudim)})",
                                 "select": "amud,segments"})
        r.raise_for_status()
        return {x["amud"]: x["segments"] for x in r.json()}

    def shiur(self, key, tractate, daf):
        rows = self.get("shiur_content", tractate=tractate, daf=daf, select="final")
        return rows[0]["final"] if rows else None


PROXY_IMAGES = False   # hosted build: scans load through api/dafImage instead of shipping in the site


def page_image(tractate: str, amud: str, pages: dict, key: str, out: Path) -> str | None:
    """key names the image file; two versions of one daf pass the same key and share it."""
    n, side = int(amud[:-1]), amud[-1]
    fid = pages.get(tractate, {}).get(str((n - 1) * 2 + (side == "b")))
    if not fid:
        return None
    if PROXY_IMAGES:
        # Each Vercel deployment keeps a full copy of the site, and the scans were two-thirds of
        # it (80 of 119 MB), filling the account's storage. The proxy is what dafim without an
        # outline already use; the CDN keeps each page for a year.
        return f"api/dafImage?id={fid}"
    IMG_CACHE.mkdir(parents=True, exist_ok=True)
    raw = IMG_CACHE / f"{fid}.jpg"
    if not raw.exists():
        r = requests.get(f"https://drive.google.com/thumbnail?id={fid}&sz=w1600", timeout=60)
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
            print(f"    no image for {tractate} {amud} (HTTP {r.status_code})")
            return None
        raw.write_bytes(r.content)
    name = f"{key}_{amud}.jpg"
    dst = out / "img" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    # 1300px wide at JPEG quality 45: readable when zoomed, about half the original size.
    subprocess.run(["sips", "--resampleWidth", "1300", "-s", "formatOptions", "45",
                    str(raw), "--out", str(dst)], check=True, capture_output=True)
    return f"img/{name}"


def page_layout(tractate: str, amud: str) -> dict | None:
    """The live-text overlay for one amud (daf-processor/page_layout/compact.py), or None when
    page_layout hasn't run for it. `tractate` is the apps' spelling; out/ uses the scans'."""
    from page_layout.compact import site_layout
    return site_layout({"Rosh Hashanah": "Rosh HaShanah"}.get(tractate, tractate), amud)


TRACTATE_GROUP = {}   # optional menu group per daf key; defaults to the tractate

# Every tractate, for the page's masechet and daf pickers: the apps' own list (Tractate.swift),
# so the two never drift. Names are the apps' spellings; `text` is daf_text's where it differs.
TRACTATE_SWIFT = HERE.parent.parent / "AnyDaf" / "Tractate.swift"
ALL_HE = {"Berakhot": "ברכות", "Shabbat": "שבת", "Eiruvin": "עירובין", "Pesachim": "פסחים", "Shekalim": "שקלים",
          "Rosh Hashanah": "ראש השנה", "Yoma": "יומא", "Sukkah": "סוכה", "Beitzah": "ביצה", "Ta’anit": "תענית",
          "Megillah": "מגילה", "Moed Katan": "מועד קטן", "Chagigah": "חגיגה", "Yevamot": "יבמות", "Ketubot": "כתובות",
          "Nedarim": "נדרים", "Nazir": "נזיר", "Sotah": "סוטה", "Gittin": "גיטין", "Kiddushin": "קידושין",
          "Bava Kamma": "בבא קמא", "Bava Metzia": "בבא מציעא", "Bava Batra": "בבא בתרא", "Sanhedrin": "סנהדרין",
          "Makkot": "מכות", "Shevuot": "שבועות", "Avodah Zarah": "עבודה זרה", "Horayot": "הוריות",
          "Zevachim": "זבחים", "Menachot": "מנחות", "Hullin": "חולין", "Bekhorot": "בכורות", "Arakhin": "ערכין",
          "Temurah": "תמורה", "Keritot": "כריתות", "Meilah": "מעילה", "Kinnim": "קינים", "Tamid": "תמיד",
          "Middot": "מדות", "Niddah": "נדה"}
TEXT_NAME = {"Ta’anit": "Taanit"}                     # daf_text / daf-processor spelling
SHIUR_NAMES = {"Ta’anit": ["Ta’anit", "Taanit"]}      # shiur_content has rows under both
PAGES_NAME = {"Rosh HaShanah": "Rosh Hashanah", "Ta'anit": "Ta’anit", "Zevahim": "Zevachim"}


def tractates() -> list[dict]:
    src = TRACTATE_SWIFT.read_text(encoding="utf-8").replace("\\u{2019}", "’")
    out = []
    for name, start, end, sa in re.findall(
            r'Tractate\(name:\s*"([^"]+)",\s*startDaf:\s*(\d+),\s*endDaf:\s*(\d+)(?:,\s*startAmud:\s*(\d+))?\)', src):
        tname = TEXT_NAME.get(name, name)
        am = json.loads((DP / "daf_text" / f"{tname}.json").read_text(encoding="utf-8"))["amudim"]
        seq = amud_seq([a for a, v in am.items() if v.get("segments")])
        out.append({"name": name, "he": ALL_HE.get(name, name), "start": int(start), "end": int(end),
                    "first": seq[0] if seq else f"{start}{'b' if sa == '1' else 'a'}",
                    "last": seq[-1] if seq else f"{end}b", "text": tname,
                    "shiur": SHIUR_NAMES.get(name, [name])})
    return out


LINE_TIMES = DP / "outline" / "line_times.json"   # daf-processor/build_line_times.py
APP_NAME = {"Taanit": "Ta’anit", "Ta'anit": "Ta’anit"}  # daf-processor spellings -> the apps'


def slug_t(name: str) -> str:
    """The page's own tractate slug (app.html slugT): 'Bava Metzia' -> 'Bava_Metzia'."""
    return name.replace("’", "'").replace(" ", "_")


def mmss(ts: str) -> float | None:
    try:
        parts = [float(x) for x in str(ts).split(":")]
    except ValueError:
        return None
    return sum(v * 60 ** i for i, v in enumerate(reversed(parts)))


def shiur_sections(dname: str | None, lines: dict) -> list[dict]:
    """The shiur's sections, as the apps' chapter pills: [{t, title, l}] from the segmentation's
    macro segments (display_title = the essay's ## heading). `l` is where the section sits in the
    Gemara: the first line read aloud after it starts, else the last one before it. Not its stored
    sefaria_index, which a section with no quote carries forward from the one before (Bava Metzia
    11's first four sections all say line 1, though they teach 10b)."""
    if not dname:
        return []
    try:
        seg = json.loads((DP / "output" / dname / "01_segmentation.json").read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return []
    timed = sorted(lines.items(), key=lambda kv: kv[1])
    macros = [(mmss(m.get("timestamp")), m.get("display_title") or m.get("title") or "") for m in seg.get("macro_segments") or []]
    macros = [(t, title) for t, title in macros if t is not None and title]
    out = []
    for i, (t, title) in enumerate(macros):
        nxt = macros[i + 1][0] if i + 1 < len(macros) else float("inf")
        # section times are approximate: a line read up to 30 s before one still opens it
        # (Omed B'Tzad Sadehu starts at 22:16; its line, 11a.6, is read at 22:00)
        start = max(t - 30, macros[i - 1][0] if i else -1)
        inside = [l for l, s in timed if start <= s < nxt]
        before = [l for l, s in timed if s < start]
        after = [l for l, s in timed if s >= t]
        out.append({"t": t, "title": title, "l": inside[0] if inside else (before[-1] if before else (after[0] if after else None))})
    return out


def write_sync(out: Path, key: str) -> int:
    """Audio for every daf: sync/<Tractate>_<daf>.json = {episodes: [{daf, url, lines}]}, one
    episode per shiur (a daf can have one per amud: N and N.5), `lines` = {line label: seconds}
    when the lecturer reads it aloud (build_line_times.py). Audio links from episode_audio."""
    h = {"apikey": key, "Authorization": f"Bearer {key}"}
    rows, off = [], 0
    while True:
        r = requests.get(f"{SUPABASE_URL}/rest/v1/episode_audio", headers=h, timeout=60,
                         params={"select": "tractate,daf,audio_url", "limit": 1000, "offset": off, "order": "tractate,daf"})
        r.raise_for_status()
        rows += r.json()
        if len(r.json()) < 1000:
            break
        off += 1000
    times = json.loads(LINE_TIMES.read_text(encoding="utf-8")) if LINE_TIMES.exists() else {}
    by_daf, dir_of = {}, {}
    for dname, t in times.items():
        k = (APP_NAME.get(t["tractate"], t["tractate"]), float(t["daf"]))
        by_daf[k], dir_of[k] = t["lines"], dname
    eps = {}
    for r in rows:
        t, d = APP_NAME.get(r["tractate"], r["tractate"]), float(r["daf"])
        lines = by_daf.get((t, d), {})
        eps.setdefault((t, int(d)), []).append({"daf": d, "url": r["audio_url"], "lines": lines,
                                               "segs": shiur_sections(dir_of.get((t, d)), lines)})
    (out / "sync").mkdir(parents=True, exist_ok=True)
    for (t, n), e in eps.items():
        (out / "sync" / f"{slug_t(t)}_{n}.json").write_text(
            json.dumps({"episodes": sorted(e, key=lambda x: x["daf"])}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    timed = sum(1 for e in eps.values() for x in e if x["lines"])
    print(f"sync: {len(eps)} dafim with audio, {timed} of {sum(len(e) for e in eps.values())} shiurim with line times")
    return len(eps)


def pages_index(pages: dict) -> dict:
    """AnyTorah's page-image ids, keyed by the apps' tractate names (both spellings merged)."""
    out = {}
    for k, v in pages.items():
        out.setdefault(PAGES_NAME.get(k, k), {}).update(v)
    return out


# Argument diagrams (daf-processor/diagram_pass.py), for now the reviewed pilot: one file per outline version
# (results/pilot/<key>__<tag>.json), plus the hand-written worked examples for a daf's default outline.
DIAGRAMS = DP / "outline" / "diagrams"
WITH_DIAGRAMS = "sample1"  # --diagrams RUN: the results folder whose diagrams go on the site ("none": leave them out)


def attach_diagrams(key, tag, outline, order):
    """Put each diagram on its section: the one it names, else the deepest section whose lines hold its first line."""
    # Diagrams belong to the Gemara, not to an outline version: whichever outline a run read, every English version
    # of the daf shows them, each in the section that holds its first line. The section a run named is used only in
    # the version it read (section ids differ between versions). Hebrew outlines get none (the diagrams are English).
    if tag == "he":
        return 0
    ds = []
    for f in sorted((DIAGRAMS / "results" / WITH_DIAGRAMS).glob(f"{key}__*.json")):
        own = f.stem.split("__", 1)[1] == (tag or "opus55")
        j = json.loads(f.read_text(encoding="utf-8"))
        ds += [dg if own else {k: v for k, v in dg.items() if k != "section"} for dg in j.get("diagrams") or []]
    if not tag and not ds:
        f = DIAGRAMS / "examples" / f"{key}.json"
        if f.exists():
            ds.append(json.loads(f.read_text(encoding="utf-8")))
    if not ds:
        return 0
    nodes = []

    def walk(ns, depth):
        for n in ns or []:
            nodes.append((depth, n))
            walk(n.get("children"), depth + 1)
    walk(outline.get("sections"), 0)
    by_id = {n.get("id"): n for _, n in nodes}

    def holder(line):
        i, best = order.get(line), None
        if i is None:
            return None
        for depth, n in nodes:
            t = n.get("text") or {}
            if t.get("from") in order and t.get("to") in order and order[t["from"]] <= i <= order[t["to"]]:
                if best is None or depth >= best[0]:
                    best = (depth, n)
        return best and best[1]
    put = 0
    for d in ds:
        n = by_id.get(d.get("section")) or holder((d.get("lines") or {}).get("from"))
        if n is not None:
            n.setdefault("diagrams", []).append({k: v for k, v in d.items() if k not in ("daf", "proposed")})
            put += 1
    print(f"    {key} {tag or ''}: {put}/{len(ds)} diagrams attached")
    return put


def write_runtime_diagrams(out, index):
    """Diagrams of dafim with no outline: diagrams/<Tractate>_<daf>.json, one file per daf a diagram's lines cover,
    which the page loads when it builds such a daf in the browser (runtimeDaf) and shows as visuals on their own."""
    d = out / "diagrams"
    shutil.rmtree(d, ignore_errors=True)
    if not WITH_DIAGRAMS:
        return
    have = {x["key"][: -len(x["mark"]) - 1] if x.get("mark") else x["key"] for x in index}
    per = {}
    # the run's results, and the hand-written worked examples (examples/<key>.json, one diagram each)
    srcs = [(f.name.split("__")[0], f) for f in sorted((DIAGRAMS / "results" / WITH_DIAGRAMS).glob("*__*.json"))]
    srcs += [(f.stem, f) for f in sorted((DIAGRAMS / "examples").glob("*.json"))]
    for key, f in srcs:
        if key in have:
            continue
        tr_, _ = parse_dir_name(key)
        j = json.loads(f.read_text(encoding="utf-8"))
        for dg in j.get("diagrams") or ([j] if j.get("shape") else []):
            ln = dg.get("lines") or {}
            a, b = (int(re.match(r"\d+", ln.get(k) or "0").group()) for k in ("from", "to"))
            for n in range(a, b + 1) if a and b else []:
                per.setdefault(f"{tr_.replace(' ', '_')}_{n}", []).append({k: v for k, v in dg.items() if k not in ("daf", "proposed", "section")})
    if per:
        d.mkdir(parents=True, exist_ok=True)
        for k, ds in per.items():
            (d / f"{k}.json").write_text(json.dumps(ds, ensure_ascii=False), encoding="utf-8")
        print(f"diagrams without an outline: {', '.join(sorted(per))}")


def parse_spec(spec):
    """'kiddushin_3' -> the default outline; 'kiddushin_3@opus55_medium=M' -> that result tag,
    shown as 'Kiddushin 3 (M)' with its own data file (kiddushin_3_M)."""
    base, _, rest = spec.partition("@")
    tag, _, mark = rest.partition("=")
    return base, (tag or None), (mark or None)


# Key terms of the other dafim of a tractate, so a term this daf's own list left out still links where
# it comes up (derara de'mamona on BM 3, from BM 2). Filled by main() before the dafim are built.
SHARED_TERMS = {}


def _tnorm(s):
    return re.sub(r"[\s'’ʼ\-]+", "", str(s or "").replace("*", "")).lower()


def shared_terms(key, tractate, daf, outline, terms):
    """Terms from other dafim of the tractate (nearest daf first) that this outline mentions but its
    own list lacks; each says which daf it is from, and links to no section here."""
    have = {_tnorm(x.get("term")) for x in terms} | {_tnorm(a) for x in terms for a in x.get("aliases") or []}
    body = _tnorm(json.dumps({k: v for k, v in outline.items() if k in ("sections",)}, ensure_ascii=False))
    lang = outline.get("lang") or "en"
    out, seen = [], set()
    for d, base, title, t in sorted(SHARED_TERMS.get((tractate, lang), []), key=lambda x: abs(x[0] - daf)):
        n = _tnorm(t.get("term"))
        if base == key or n in have or n in seen:
            continue
        if any(len(_tnorm(a)) >= 4 and _tnorm(a) in body for a in [t.get("term"), *(t.get("aliases") or [])]):
            seen.add(n)
            out.append({**t, "sections": [], "from": title})
    return out


_PHRASES = {}


def phrases(tractate):
    """{line label: [{he, en}, ...]} for a tractate, from every daf the phrase pass has done (Sonnet's)."""
    t = tractate.lower().replace(" ", "_")
    if t not in _PHRASES:
        d = {}
        for f in sorted((DP / "outline" / "flip_phrases" / "sonnet").glob(f"{t}_*.json")):
            if re.fullmatch(rf"{t}_\d+b?", f.stem):
                d.update(json.loads(f.read_text(encoding="utf-8")))
        _PHRASES[t] = d
    return _PHRASES[t]


def build_daf(spec, src, pages, out):
    key, tag, mark = parse_spec(spec)
    tractate, daf = parse_dir_name(key)
    outline, terms = src.aids(key, tractate, daf, tag) if tag else src.aids(key, tractate, daf)
    terms = list(terms or []) + shared_terms(key, tractate, daf, outline, terms or [])
    # the rest of the daf's terms (daf-processor/more_terms_pass.py), shown with Settings "All terms on the daf"
    mt = DP / "outline" / "results" / key / f"05_more_terms_{tag or 'opus55'}.json"
    if mt.exists():
        terms += [{**t, "more": t.get("group") or "legal"} for t in json.loads(mt.read_text(encoding="utf-8"))]
    # the forms each term takes in this daf's Hebrew (daf-processor/term_forms_pass.py), for links in the text
    tf = DP / "outline" / "term_forms" / f"{key}.json"
    if tf.exists():
        forms = json.loads(tf.read_text(encoding="utf-8"))
        terms = [{**t, "forms": forms[t["term"]]} if t.get("term") in forms else t for t in terms]
    outline = {k: v for k, v in outline.items() if k not in EDITORIAL and k != "key_terms"}
    clean(outline.get("sections"))

    span = outline_amudim(outline)
    before, after = neighbor(span[0], -1), neighbor(span[-1], 1)
    text = src.text(tractate, [before] + span + [after])
    pool = [(f"{a}.{s['n']}", s["he"], s["en"]) for a in [before] + span + [after] for s in text.get(a, [])]
    order = {l: i for i, (l, _, _) in enumerate(pool)}

    first = next((s["text"]["from"] for s in outline["sections"] if s.get("text")), None)
    if WITH_DIAGRAMS:
        attach_diagrams(key, tag, outline, order)
    items = []
    for a in span:
        for s in text.get(a, []):
            lab = f"{a}.{s['n']}"
            ctx = "Before this daf's outline" if first and order.get(lab, 1e9) < order.get(first, -1) else None
            items.append({"l": lab, "he": s["he"], "en": s["en"], **({"hx": s["hx"]} if s.get("hx") else {}), **({"ctx": ctx} if ctx else {})})
    # A few lines before and after, for context.
    if first and first.split(".")[0] == before:
        items = [{"l": f"{before}.{s['n']}", "he": s["he"], "en": s["en"], **({"hx": s["hx"]} if s.get("hx") else {})} for s in text.get(before, [])
                 if order[f"{before}.{s['n']}"] >= order[first]] + items
    items += [{"l": f"{after}.{s['n']}", "he": s["he"], "en": s["en"], **({"hx": s["hx"]} if s.get("hx") else {}), "ctx": "Continues on the next daf"}
              for s in text.get(after, [])[:EDGE]]
    items = [it for it in items if not (it.get("ctx") == "Before this daf's outline" and
             order[it["l"]] < order[first] - 3)]

    # phrase-sized flip cards (daf-processor/flip_phrases_pass.py): [[Hebrew phrase, its English], ...] per line
    if not (outline or {}).get("lang") == "he":
        ph = phrases(tractate)
        for it in items:
            p = ph.get(it["l"])
            if p and re.sub(r"\s+", " ", it["he"]).strip() == " ".join(x["he"] for x in p):
                it["ph"] = [[x["he"], x["en"]] for x in p]

    heb_to_label = {}
    for l, h, _ in pool:
        heb_to_label.setdefault(norm_he(h), l)
    shiur = parse_shiur(src.shiur(key, tractate, daf), order, heb_to_label)
    quotes = [q for b in shiur if b["t"] == "q" for q in b["pairs"]]

    shown = amud_seq({it["l"].split(".")[0] for it in items})
    images = {a: im for a in shown if (im := page_image(tractate, a, pages, key, out))}
    layouts = {a: lay for a in images if (lay := page_layout(tractate, a))}
    dkey = f"{key}_{mark}" if mark else key
    title = title_of(key).replace(" (no shiur)", "") + (f" ({mark})" if mark else "")
    data = {"key": dkey, "title": title, "version": mark, "base": key, "tractate": tractate,
            "tractateHe": TRACTATE_HE.get(tractate, tractate),
            "amudim": shown, "amudHe": {a: amud_he(a) for a in shown}, "images": images, "layouts": layouts,
            "outline": outline, "keyTerms": terms, "items": items, "order": order, "shiur": shiur,
            # one-sentence summary of the daf, shown under its title above the outline (drafts, 2026-10-16)
            "summary": (SUMMARIES.get(key) if not (outline or {}).get("lang") == "he" else None),
            # Hebrew outlines get the Hebrew translation of the same questions (<key>_he.json)
            "quiz": (outline or {}).get("quiz") or QUIZZES.get(f"{key}_he" if (outline or {}).get("lang") == "he" else key),
            # Sages: the outline's own list when it has one, else the name-matching pilot's guesses;
            # read from daf-processor's local files in both --source modes for now.
            "sages": sages_panel(key, outline) or []}
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / f"{dkey}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    anchored = sum(1 for s in outline["sections"] if s.get("text"))
    print(f"  {dkey:18s} amudim {'/'.join(shown)}; {len(items)} lines; {len(terms)} terms; "
          f"shiur quotes {sum(q['l'] is not None for q in quotes)}/{len(quotes)}; "
          f"images {len(images)} (live text {len(layouts)}); {len(data['sages'])} sages; {'anchored' if anchored else 'amud-level sync'}")
    return {"key": dkey, "title": title, "group": TRACTATE_GROUP.get(key) or tractate if mark else "Test dafim",
            "tractate": tractate, "daf": daf, "mark": mark}


def anon_key() -> str:
    """The public anon key the apps ship with (AnyDaf/Secrets.swift, gitignored). Public by design;
    row-level security limits it to adding feedback. Never the service key."""
    src = (HERE.parent.parent / "AnyDaf" / "Secrets.swift").read_text(encoding="utf-8")
    m = re.search(r'supabaseAnonKey\s*=\s*"([^"]+)"', src)
    if not m:
        sys.exit("supabaseAnonKey not found in AnyDaf/Secrets.swift")
    return m.group(1)


def measures_embed():
    """The units data and the popup's script, for the end of a page."""
    M = json.loads((MEASURES_KIT / "measures.json").read_text(encoding="utf-8"))
    return ('<script type="application/json" id="ms">' + json.dumps(M, ensure_ascii=False).replace("</", "<\\/")
            + "</script>\n<script>" + (MEASURES_KIT / "measures.js").read_text(encoding="utf-8") + "</script>")


def copy_measure_images(out):
    """The kit's img/ folder, to img/measures/ where measures.json points (as Illustrated Mishna's
    build_site.py does)."""
    (out / "img" / "measures").mkdir(parents=True, exist_ok=True)
    for f in (MEASURES_KIT / "img").iterdir():
        if f.is_file():
            (out / "img" / "measures" / f.name).write_bytes(f.read_bytes())


def reference_page(html):
    """reference.html: the Reference box on a page of its own, in the site's theme."""
    # the page's own <head> and styles (theme, fonts, and the popup's rules, already filled in)
    head = re.sub(r"<title>.*?</title>", "<title>Measures Reference</title>", html[:html.index("</style>")], count=1)
    return (head + "\n.ref{max-width:900px;margin:0 auto;padding:16px;overflow:auto;height:100%}.ref h1{font:600 1.6rem/1.2 var(--serif);color:var(--blue);margin:8px 0 2px}"
            ".ref .sub{color:var(--muted);margin:0 0 10px}.ref .seg{display:inline-flex;gap:0}.ref .seg button{font:500 13px var(--sans);border:1px solid var(--line);background:var(--panel);color:var(--ink);padding:4px 12px;cursor:pointer}"
            ".ref .seg button[aria-pressed=true]{background:var(--blue);color:var(--panel)}.ref .top{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.ref .top a{color:var(--link)}"
            "\n</style>"
            '<div class="ref"><h1>Reference</h1><p class="sub">Weights, measures and money in the Mishnah and Talmud, after R. Chaim Naeh</p>'
            '<div class="top"><span>Measures</span><span class="seg" data-key="units"><button data-v="us">U.S.</button><button data-v="metric">Metric</button></span>'
            '<a href="./">Back to the Illustrated Talmud</a></div><div id="refhost"></div></div>'
            "<script>(function(){var d=document.documentElement,p={};try{p=JSON.parse(localStorage.getItem('adw')||'{}')}catch(e){}"
            "function set(v){d.dataset.units=v;p.units=v;try{localStorage.setItem('adw',JSON.stringify(p))}catch(e){}"
            "document.querySelectorAll('.seg[data-key=units] button').forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.v===v))})}"
            "set(p.units==='metric'?'metric':'us');document.querySelectorAll('.seg[data-key=units] button').forEach(function(b){b.onclick=function(){set(b.dataset.v)}})})()</script>"
            + measures_embed() + "</body></html>")


ABOUT_BODY = """
<header class="ab-top"><a href="./" class="ab-brand"><img class="lg-c" src="brand/yct-logo-color.png" alt="YCT" height="40"><img class="lg-w" src="brand/yct-logo-white.png" alt="YCT" height="40"><span>Illustrated Talmud</span></a>
<a class="ab-back" href="./">Back to the Talmud</a></header>
<main class="ab">
<h1>About the Illustrated Talmud</h1>
<p class="ab-lead">The Illustrated Talmud opens up the daf. Beside the Gemara and a teacher&rsquo;s shiur, it shows the shape of each sugya&rsquo;s argument in outlines, diagrams, charts and illustrations, and lets learners test and play with what they learn. It is free, in English and in Hebrew.</p>

<h2>Why we built it</h2>
<p>The Talmud is at the heart of Jewish learning, and for most people it remains closed. ArtScroll, Steinsaltz and Sefaria put the words within reach, and that was a revolution. But a translation tells you what each line says, not where the argument is going or why it matters. Students often find the page dense and remote, and many adults who want to learn give up within weeks, or never start. The Illustrated Talmud is built to open the Gemara up and bring it alive, for students, for adults learning in daf yomi or on their own, and for anyone curious about the Talmud.</p>

<h2>Our approach</h2>
<div class="ab-grid">
<div><h3>See the argument</h3><p>An outline follows the Gemara&rsquo;s own reasoning, and a diagram maps each sugya: the question, the answers, the challenges, and what stands. The Gemara is colored to match, so you see the structure in the text itself.</p></div>
<div><h3>Picture it</h3><p>Charts set the cases against the positions, and illustrations show each scenario at a glance. Many people learn best by seeing, and pictures help everyone understand and remember.</p></div>
<div><h3>Learn actively</h3><p>Quizzes and games on each daf, and links to every term, sage and source, turn reading into active learning that stays with you.</p></div>
<div><h3>Hear a teacher</h3><p>Rabbi Linzer&rsquo;s shiur on every daf, written and recorded, follows the text line by line, the way Gemara has always been learned best.</p></div>
<div><h3>Stay with the text</h3><p>Every point is tied to the lines it explains, so you can always check it against the Gemara. The text always wins over any summary of it.</p></div>
<div><h3>Checked by people</h3><p>We use AI to draft, so that all of Shas can be done in years rather than decades. Every daf is then reviewed by a Torah scholar before it goes up, and readers can flag anything we got wrong.</p></div>
</div>

<h2 id="linzer">Under the guidance of Rabbi Dov Linzer</h2>
<div class="ab-person">
<img src="https://yctorah.org/wp-content/uploads/2016/02/rdl-square.jpg" alt="Rabbi Dov Linzer" width="180" height="180">
<div>
<p>The Illustrated Talmud is created under the Torah and educational oversight of Rabbi Dov Linzer, Rosh HaYeshiva of Yeshivat Chovevei Torah. His daf yomi shiurim on all of Shas are its foundation, and he sets both its Torah standard and its educational design: what an outline includes, how a sugya is drawn, how a chart or picture should teach, and what a good question asks.</p>
<p>Rabbi Linzer has been Rosh HaYeshiva of YCT since its founding in 1999, training more than a generation of rabbis, and for more than thirty years he has taught Torah at every level, from first-time learners to advanced students. A leading Torah and halakha scholar, he has written hundreds of teshuvot and articles and hosted widely followed Torah podcasts, including his daf yomi shiur. He served as YCT&rsquo;s President from 2019 to 2026 and now directs its Torah Center.</p>
<p class="ab-quiet">Few projects bring together deep Torah knowledge, the ability to make it clear to every learner, educational expertise, and the careful use of technology. That combination is what the Illustrated Talmud is built on.</p>
</div>
</div>

<h2>Sources and thanks</h2>
<p>The Gemara&rsquo;s text and English translation come from Sefaria (the William Davidson Edition, Koren Publishers, CC BY-NC), as does Rabbi Adin Steinsaltz&rsquo;s Hebrew explanation. The dictionaries are Jastrow, Klein and Brown-Driver-Briggs, via Sefaria; a verse word is matched to its BDB entry with the Translators Amalgamated Hebrew OT (TAHOT) from <a href="https://www.stepbible.org">STEPBible</a> (Tyndale House, Cambridge, CC BY 4.0). We are grateful to all of them; the Illustrated Talmud stands on their shoulders.</p>

<hr>

<h1 class="ab-h1b">About Yeshivat Chovevei Torah</h1>
<p class="ab-lead">Yeshivat Chovevei Torah (YCT) trains and supports religious leaders, and connects communities through Torah and halakha that speak to the realities of life and the world.</p>
<p>Founded in 1999 in Riverdale, New York, YCT is a yeshiva and a Torah center. It ordains rabbis who serve communities, schools, campuses and hospitals, trains Israeli rabbis and rabbaniyot through its Rikmah program, and shares its Torah widely through the YCT Torah Library, podcasts, books and programs for the whole community.</p>
<p>Anchored in emunah, Torah and halakha, YCT stands for an Orthodoxy that is welcoming and centered on people; that brings joy and intellectual openness to the service of God; that opens the fullest participation to women; that serves all of Am Yisrael; that supports Medinat Yisrael; and that works for a better world.</p>
<p>The Illustrated Talmud is part of that mission: serious Torah learning, open to everyone.</p>
<p class="ab-links"><a href="https://yctorah.org" target="_blank" rel="noopener">yctorah.org</a><a href="https://library.yctorah.org" target="_blank" rel="noopener">The YCT Torah Library</a><a href="https://form-renderer-app.donorperfect.io/give/yctorahgiving" target="_blank" rel="noopener">Support YCT</a></p>
</main>
"""


def about_page(html):
    """about.html: the Illustrated Talmud and its approach, Rabbi Linzer, then YCT (in the site's theme)."""
    head = re.sub(r"<title>.*?</title>", "<title>About the Illustrated Talmud</title>", html[:html.index("</style>")], count=1)
    css = (".ab-top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 20px;border-bottom:1px solid var(--line);background:var(--panel);position:sticky;top:0}"
           ".ab-brand{display:flex;align-items:center;gap:10px;text-decoration:none}.ab-brand span{font:600 1.2rem/1.1 var(--serif);color:var(--blue)}"
           ".ab-back{color:var(--link);font:500 14px var(--sans)}"
           "body{overflow:auto}.ab{max-width:880px;margin:0 auto;padding:28px 22px 80px;font:17px/1.6 var(--sans);color:var(--ink)}"
           ".ab h1{font:600 2.2rem/1.15 var(--serif);color:var(--blue);margin:10px 0 12px}.ab .ab-h1b{margin-top:8px}"
           ".ab h2{font:600 1.45rem/1.2 var(--serif);color:var(--ink);margin:36px 0 10px}"
           ".ab h3{font:600 1.05rem/1.25 var(--sans);color:var(--blue);margin:0 0 4px}"
           ".ab p{margin:0 0 12px}.ab .ab-lead{font-size:1.2rem;line-height:1.5;color:var(--ink)}"
           ".ab-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px 26px;margin-top:6px}"
           ".ab-grid>div{border-top:3px solid var(--amber,#C98A1E);padding-top:10px}.ab-grid p{font-size:15.5px;color:var(--muted)}"
           ".ab-person{display:flex;gap:24px;align-items:flex-start}.ab-person img{border-radius:14px;flex:none;object-fit:cover;background:var(--ground)}"
           ".ab .ab-quiet{color:var(--muted);font-style:italic}"
           ".ab hr{border:0;border-top:1px solid var(--line);margin:44px 0 20px}"
           ".ab-links{display:flex;flex-wrap:wrap;gap:10px 22px}.ab-links a{color:var(--link);font-weight:600}"
           "@media (max-width:640px){.ab-person{flex-direction:column}.ab h1{font-size:1.8rem}}")
    return head + "\n" + css + "\n</style>" + ABOUT_BODY + "</body></html>"


def sages_page(html):
    """sages.html: the Shas-wide chart of the sages on a page of its own (shared kit)."""
    head = re.sub(r"<title>.*?</title>", "<title>Sages of the Talmud</title>", html[:html.index("</style>")], count=1)
    return (head + "\n.sgp{max-width:1500px;margin:0 auto;padding:12px 16px;height:100%;box-sizing:border-box;display:flex;flex-direction:column}"
            ".sgp h1{font:600 1.6rem/1.2 var(--serif);color:var(--blue);margin:6px 0 0}.sgp .top a{color:var(--link)}"
            "#sghost{flex:1;min-height:0;display:flex;flex-direction:column}"
            "\n</style>"
            '<div class="sgp"><div class="top"><h1 id="sgh1">Sages of the Talmud</h1><a href="./" id="sgback">Back to the Illustrated Talmud</a></div>'
            '<div id="sghost"></div></div>'
            "<script>const TRACTATES=" + json.dumps(tractates(), ensure_ascii=False) + ";</script>"
            "<script>" + (SAGES_KIT / "sages.js").read_text(encoding="utf-8") + "</script>"
            "<script>(function(){var p={};try{p=JSON.parse(localStorage.getItem('adw')||'{}')}catch(e){}"
            "var he=(new URLSearchParams(location.search).get('lang')||p.ui)==='he';"
            "if(he){document.documentElement.dir='rtl';document.getElementById('sgh1').textContent='חכמי התלמוד';document.getElementById('sgback').textContent='חזרה לתלמוד המאויר'}"
            "var T=function(tr){return TRACTATES.find(function(t){return t.text===tr||t.name===tr})};"
            "AnySages.init({base:'sages/',corpus:'bavli',lang:he?'he':'en',chartAllOpen:!!p.sagesAll,clay:!!p.sagesClay,"
            "credit:'Rabbi icon created by <a href=\"https://www.flaticon.com/free-icons/rabbi\" target=\"_blank\" rel=\"noopener\">Magnific – Flaticon</a> · Sayings from Pirkei Avot: Hebrew from the Torat Emet text (public domain), via Sefaria. English for chapters 3 to 6 based on the Sefaria Community Translation (CC0), smoothed by Claude; chapters 1 and 2 our own translation from the Hebrew, written by Claude. All under review. · Notable passages: chosen by Sefaria, excerpted from the William Davidson Edition (Koren Publishers, CC BY-NC 4.0), via Sefaria.',"
            "tractateName:function(tr){var x=T(tr);return x?(he?x.he:x.name):tr},"
            "link:function(c,tr,place){var x=T(tr);return x?'./#'+x.name.replace(/’/g,\"'\").replace(/ /g,'_')+'/'+parseInt(place):'#'}});"
            "AnySages.chart(document.getElementById('sghost'))})()</script></body></html>")


OVERVIEW = DP / "outline" / "overview_charts"
OV_ORDER = ["arba_shomrim", "avot_nezikin", "korbanot", "tumah_levels", "lamed_tet_melakhot"]
OV_NAMES = {"Eruvin": "Eiruvin"}   # Sefaria's name for a masechet -> the site's (tractates())


def write_overview_charts(out):
    """data/overview_charts.json: the overview charts the author approved (outline/overview_charts/*.json,
    "status": "approved"), each scope with its perakim's daf ranges (perakim.json, from overview_perakim.py), so
    the page can list a masechet's charts in the book menu and mark those of the current perek. Written on every
    build, page-only too (a few KB)."""
    per = json.loads((OVERVIEW / "perakim.json").read_text(encoding="utf-8"))
    files = sorted(OVERVIEW.glob("*.json"), key=lambda f: (OV_ORDER.index(f.stem) if f.stem in OV_ORDER else 99, f.stem))
    charts = []
    for f in files:
        if f.name == "perakim.json":
            continue
        c = json.loads(f.read_text(encoding="utf-8"))
        if c.get("status") != "approved":
            continue
        for s in c.get("scope", []):
            r = per.get(s["tractate"], [])
            s["dafim"] = [r[p - 1] for p in (s.get("perakim") or []) if 0 < p <= len(r)]
            s["tractate"] = OV_NAMES.get(s["tractate"], s["tractate"])
        charts.append({k: c[k] for k in ("id", "title", "intro", "scope", "chart", "sources") if k in c})
    (out / "data").mkdir(exist_ok=True)
    (out / "data" / "overview_charts.json").write_text(json.dumps(charts, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return charts


def charts_page(html):
    """charts.html (/charts): every approved overview chart on a page of its own, by masechet, linkable
    (/charts#avot-nezikin) and printable; drawn by the shared renderer from data/overview_charts.json."""
    head = re.sub(r"<title>.*?</title>", "<title>Overview Charts</title>", html[:html.index("</style>")], count=1)
    sprite = (DP / "outline" / "sprite.svg").read_text(encoding="utf-8")
    js = (HERE.parent / "renderer" / "outline-renderer.js").read_text(encoding="utf-8")
    return (head + "\nbody{overflow:auto}.ovp{max-width:1100px;margin:0 auto;padding:16px 18px 60px}"
            ".ovp h1{font:600 1.7rem/1.2 var(--serif);color:var(--blue);margin:8px 0 4px}.ovp .sub{color:var(--muted);margin:0 0 8px}"
            ".ovp .top{display:flex;gap:10px 18px;align-items:center;flex-wrap:wrap;margin-bottom:6px}.ovp .top a{color:var(--link)}"
            ".ovp nav{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:14px;margin:6px 0 4px}.ovp nav a{color:var(--link);text-decoration:none}"
            ".ovp h2.tr{font:600 1.25rem/1.2 var(--serif);margin:30px 0 4px;color:var(--ink);border-bottom:1px solid var(--line);padding-bottom:4px}"
            ".ovp .ado-chart caption{display:none}.ovp section{margin:18px 0 30px}.ovp .src{font-size:14px;color:var(--muted)}.ovp .src summary{cursor:pointer}"
            ".ovp .src ul{margin:6px 0;padding-inline-start:18px}.ovp .pt{display:inline-flex;gap:6px;align-items:center}"
            "@media print{.ovp .top,.ovp nav{display:none}.ovp section{break-inside:avoid-page}}"
            "\n</style>" + sprite +
            '<div class="ovp"><div class="top"><h1>Overview charts</h1><a href="./">Back to the Illustrated Talmud</a>'
            '<label class="pt"><input type="checkbox" id="picTog"> Pictures</label></div>'
            '<p class="sub">Topics that run through a whole masechet or perek, side by side. Every cell comes from the sources listed under its chart.</p>'
            '<nav id="ovnav"></nav><div id="ovlist"></div></div>'
            "<script>" + js + "</script>"
            "<script>(async function(){var p={};try{p=JSON.parse(localStorage.getItem('adw')||'{}')}catch(e){}"
            "var O=window.AnyDafOutline,list=document.getElementById('ovlist'),t=document.getElementById('picTog');"
            "t.checked=p.chartPics!==false;var pics=function(){document.body.classList.toggle('ado-nopics',!t.checked)};pics();"
            "t.onchange=function(){p.chartPics=t.checked;try{localStorage.setItem('adw',JSON.stringify(p))}catch(e){}pics()};"
            "var C=await fetch('data/overview_charts.json').then(function(r){return r.json()});"
            "var by=new Map();C.forEach(function(c){var tr=c.scope[0].tractate;if(!by.has(tr))by.set(tr,[]);by.get(tr).push(c)});"
            "var id=function(c){return c.id.replace(/_/g,'-')},plain=function(s){return String(s).replace(/[*]/g,'')};"
            "document.getElementById('ovnav').innerHTML=C.map(function(c){return '<a href=\"#'+id(c)+'\">'+O.esc(plain(c.chart.title))+'</a>'}).join('');"
            "var h='';by.forEach(function(cs,tr){h+='<h2 class=\"tr\">'+O.esc(tr)+'</h2>'+cs.map(function(c){return '<section id=\"'+id(c)+'\"><div class=\"ch\"></div>"
            "<details class=\"src\"><summary>Sources</summary><ul>'+c.sources.map(function(s){return '<li><b>'+O.esc(s.ref)+'</b>'+(s.note?': '+O.md(s.note):'')+'</li>'}).join('')+'</ul></details></section>'}).join('')});"
            "list.innerHTML=h;C.forEach(function(c){O.render(document.querySelector('#'+id(c)+' .ch'),{outline:{sections:[{id:c.id,title:c.title,gist:c.intro,chart:c.chart}]},glance:false})});"
            "if(location.hash){var e=document.querySelector(location.hash);if(e)e.scrollIntoView()}})()</script></body></html>")


def check_scripts(html: str, name: str):
    """Stop the build if any inline script on the page fails to parse (node --check). A single syntax error, such
    as an unescaped apostrophe in a quoted string, silently stops that whole script in the browser: on 2026-12-03
    "a docked window's inner edge" in the walkthroughs hid the ? button, the tour and the walkthroughs."""
    import tempfile
    bad = []
    for i, m in enumerate(re.finditer(r"<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>", html, re.S)):
        attrs, code = m.group(1), m.group(2)
        if "json" in attrs or not code.strip():
            continue
        module = "module" in attrs
        with tempfile.NamedTemporaryFile("w", suffix=".mjs" if module else ".js", delete=False, encoding="utf-8") as f:
            f.write(code)
        r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
        os.unlink(f.name)
        if r.returncode:
            line = html[:m.start(2)].count("\n")
            bad.append(f"  script {i} (page line {line + 1}):\n" + "\n".join("    " + l for l in r.stderr.strip().splitlines()[1:4]))
    if bad:
        sys.exit(f"{name}: a script does not parse, so the page was not written:\n" + "\n".join(bad))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dafim", nargs="+", default=DAFIM)
    ap.add_argument("--source", choices=["local", "supabase"], default="local")
    ap.add_argument("--out", required=True)
    ap.add_argument("--feedback", action="store_true",
                    help="hosted build: Flag notes go to Supabase outline_feedback (public anon key, insert only); "
                         "also marks the site noindex and writes vercel.json")
    ap.add_argument("--diagrams", metavar="RUN", help="the argument diagrams to attach: results/RUN, or none")
    ap.add_argument("--page-only", action="store_true",
                    help="rewrite only the page (index.html and its small files), reusing the dafim of the last full "
                         "build into the same --out; for changes to app.html or the renderer (seconds, not minutes)")
    args = ap.parse_args()
    global WITH_DIAGRAMS
    if args.diagrams:
        WITH_DIAGRAMS = None if args.diagrams == "none" else args.diagrams
    global PROXY_IMAGES
    PROXY_IMAGES = args.feedback   # an artifact can't call the proxy, so it keeps image files

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    src = Supa() if args.source == "supabase" else Local()
    pages = json.loads(PAGES_JSON.read_text(encoding="utf-8"))
    saved = out / ".dafim.json"   # the daf list of the last full build, for --page-only
    if args.page_only:
        if not saved.exists():
            sys.exit(f"--page-only: no full build in {out} yet")
        args.dafim = []
    for spec in args.dafim:
        key, tag, _ = parse_spec(spec)
        tr, daf = parse_dir_name(key)
        try:
            o, ts = src.aids(key, tr, daf, tag) if tag else src.aids(key, tr, daf)
        except Exception:
            continue
        for t_ in ts or []:
            SHARED_TERMS.setdefault((tr, o.get("lang") or "en"), []).append((daf, key, title_of(key).replace(" (no shiur)", ""), t_))
    if args.page_only:
        index = json.loads(saved.read_text(encoding="utf-8"))
    else:
        index = [build_daf(k, src, pages, out) for k in args.dafim]
        saved.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")

    r = HERE.parent / "renderer"
    html = (HERE / "app.html").read_text(encoding="utf-8")
    html = (html.replace("__TITLE__", "AnyDaf Study Outlines")
                .replace("__RENDERER_CSS__", (r / "outline-renderer.css").read_text(encoding="utf-8"))
                .replace("__GAMES_CSS__", (r / "games.css").read_text(encoding="utf-8"))
                .replace("__GAMES_JS__", (r / "games.js").read_text(encoding="utf-8"))
                .replace("__RENDERER_JS__", (r / "outline-renderer.js").read_text(encoding="utf-8"))
                .replace("__MEASURE_TAGS_JS__", (r / "measure-tags.js").read_text(encoding="utf-8"))
                .replace("__MEASURES_CSS__", (MEASURES_KIT / "measures.css").read_text(encoding="utf-8"))
                .replace("__SAGES_CSS__", (SAGES_KIT / "sages.css").read_text(encoding="utf-8"))
                .replace("__SAGES_JS__", (SAGES_KIT / "sages.js").read_text(encoding="utf-8"))
                .replace("__SPRITE__", (DP / "outline" / "sprite.svg").read_text(encoding="utf-8"))
                .replace("__DAFIM__", json.dumps(index, ensure_ascii=False))
                .replace("__TRACTATES__", json.dumps(tractates(), ensure_ascii=False))
                # dafim whose chart cells and diagram boxes have read-aloud audio (daf-processor/say_audio.py)
                .replace("__SAY__", (DP / "outline" / "say_audio" / "dafim.json").read_text(encoding="utf-8")
                         if (DP / "outline" / "say_audio" / "dafim.json").exists() else "{}")
                # Reading the Gemara and shiur of dafim without an outline (public tables, anon key).
                .replace("__READ__", json.dumps({"url": SUPABASE_URL, "key": anon_key()}) if args.feedback else "null")
                .replace("__FEEDBACK__", json.dumps({"url": SUPABASE_URL, "key": anon_key()}) if args.feedback else "null"))
    if args.feedback and not args.page_only:
        write_sync(out, anon_key())
    write_runtime_diagrams(out, index)
    (out / "brand").mkdir(exist_ok=True)          # the YCT logo in the bar (color, and white for dark mode)
    for f in (HERE / "brand").glob("*.png"):
        (out / "brand" / f.name).write_bytes(f.read_bytes())
    (out / "api").mkdir(exist_ok=True)            # Vercel functions: page scans, SoundCloud tracks
    for f in (HERE / "api").glob("*.js"):
        (out / "api" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    # Print / export (api/pdf.js): its packages, and the print page it opens in a headless browser
    (out / "lib").mkdir(exist_ok=True)            # api/pdf.js's Word and PowerPoint builders
    for f in (HERE / "lib").glob("*.js"):
        (out / "lib" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    (out / "package.json").write_text((HERE / "site-package.json").read_text(encoding="utf-8"), encoding="utf-8")
    ph = (HERE / "print.html").read_text(encoding="utf-8")
    ph = (ph.replace("__RENDERER_CSS__", (r / "outline-renderer.css").read_text(encoding="utf-8"))
            .replace("__RENDERER_JS__", (r / "outline-renderer.js").read_text(encoding="utf-8"))
            .replace("__SPRITE__", (DP / "outline" / "sprite.svg").read_text(encoding="utf-8")))
    check_scripts(ph, "print.html")
    (out / "print.html").write_text(ph, encoding="utf-8")
    (out / "pages.json").write_text(json.dumps(pages_index(pages), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if args.feedback:
        html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex, nofollow">', 1)
        (out / "vercel.json").write_text(json.dumps({
            "headers": [{"source": "/(.*)", "headers": [{"key": "X-Robots-Tag", "value": "noindex, nofollow"}]}],
            "functions": {"api/pdf.js": {"memory": 2048, "maxDuration": 60}},
            "cleanUrls": True}, indent=1))
    (out / "reference.html").write_text(reference_page(html), encoding="utf-8")
    (out / "sages.html").write_text(sages_page(html), encoding="utf-8")
    (out / "about.html").write_text(about_page(html), encoding="utf-8")
    write_overview_charts(out)
    (out / "charts.html").write_text(charts_page(html), encoding="utf-8")
    html = html.replace("__MEASURES__", measures_embed())
    # the Help panel: the user's guide (AnyDafWeb/guide/guide.md) and its screenshots
    sys.path.insert(0, str(HERE.parent / "guide"))
    from build_help import help_fragment, copy_help_images
    html = html.replace("__HELP__", help_fragment())
    copy_help_images(out)
    copy_measure_images(out)
    (out / "sages").mkdir(exist_ok=True)          # the sages kit's data, loaded when the box opens
    for f in ("sages.json", "quoted.json"):
        (out / "sages" / f).write_bytes((SAGES_KIT / f).read_bytes())
    shutil.rmtree(out / "sages" / "fig", ignore_errors=True)   # the clay pictures (Settings: Illustrated sages)
    shutil.copytree(SAGES_KIT / "fig", out / "sages" / "fig", ignore=shutil.ignore_patterns("spare"))
    # Vilna margin references, one file per tractate (daf-processor/build_xrefs_site.py)
    (out / "xrefs").mkdir(exist_ok=True)
    for f in XREFS_SITE.glob("*.json"):
        (out / "xrefs" / f.name).write_bytes(f.read_bytes())
    # the saved word glossary, one file per amud (daf-processor/word_gloss_export.py)
    (out / "glossary").mkdir(exist_ok=True)
    for f in (DP / "outline" / "word_gloss" / "site").glob("*.json"):
        (out / "glossary" / f.name).write_bytes(f.read_bytes())
    # colour by speaker / role, one file per amud (daf-processor/voice_rules.py)
    (out / "voices").mkdir(exist_ok=True)
    for f in (DP / "outline" / "voices").glob("*.json"):
        (out / "voices" / f.name).write_bytes(f.read_bytes())
    check_scripts(html, "index.html")
    (out / "index.html").write_text(html, encoding="utf-8")
    for extra in ("reference.html", "sages.html", "about.html", "charts.html"):
        if (out / extra).exists():
            check_scripts((out / extra).read_text(encoding="utf-8"), extra)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"wrote {out}/index.html + {len(index)} dafim ({size / 1e6:.1f} MB total)")


if __name__ == "__main__":
    main()
