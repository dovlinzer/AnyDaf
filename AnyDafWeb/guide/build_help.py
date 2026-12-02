"""guide.md -> the site's Help panel: an HTML fragment (help_fragment()) and its images (copy_help_images()).

Small markdown subset: ## headings, paragraphs, - and 1. lists, pipe tables, ![alt](img/x.png), **bold**, *italic*,
`code`, [text](url), and [[show:action|label]] -> a "Show me" button run by app.html's HELP_SHOW.
Called by prototype/build_prototype.py. Run alone to preview: python3 guide/build_help.py > /tmp/help.html
"""
import html
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "guide.md"
IMG = HERE / "img"


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\[\[show:([\w-]+)(?:\|([^\]]+))?\]\]",
               lambda m: f'<button type="button" class="hshow" data-show="{m[1]}">{m[2] or "Show me"}</button>', t)
    t = re.sub(r"!\[([^\]]*)\]\(img/([\w-]+)\.png\)",
               lambda m: f'<figure class="hfig"><img src="help/img/{m[2]}.jpg" alt="{m[1]}" loading="lazy"><figcaption>{m[1]}</figcaption></figure>', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m[2]}" target="_blank" rel="noopener">{m[1]}</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def help_fragment():
    src = re.sub(r"<!--.*?-->", "", SRC.read_text(encoding="utf-8"), flags=re.S)
    # @group Name: chapter, chapter   @howto Words -> part-id   (the Help panel's front page)
    groups, howto = [], []
    for ln in src.split("\n"):
        if ln.startswith("@group "):
            name, ids = ln[7:].split(":", 1); groups.append([name.strip(), [f"h-{x.strip()}" for x in ids.split(",")]])
        elif ln.startswith("@howto "):
            words, target = ln[7:].split("->"); howto.append([words.strip(), f"h-{target.strip()}"])
    src = "\n".join(ln for ln in src.split("\n") if not ln.startswith(("@group ", "@howto ")))
    out, i, lines = [], 0, src.split("\n")
    open_sec, chap = False, ""
    subs = set()
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1; continue
        if ln.startswith("## "):
            t = ln[3:].strip()
            if open_sec: out.append("</section>")
            chap = slug(t); i += 1
            while i < len(lines) and not lines[i].strip(): i += 1
            desc = ""
            # "> one line" right under a chapter's heading: its description on the Help panel's front page
            if i < len(lines) and lines[i].startswith("> "):
                desc = lines[i][2:].strip(); i += 1
            walk = ""
            if i < len(lines) and lines[i].startswith("@walk "):   # the chapter's walkthrough, offered at its end
                walk = lines[i][6:].strip(); i += 1
            out.append(f'<section class="hsec" id="h-{chap}" data-desc="{html.escape(desc)}" data-walk="{walk}"><h2>{inline(t)}</h2>'); open_sec = True
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells): rows.append(cells)
                i += 1
            h = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f'<div class="htab"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'); continue
        m = re.match(r"(- |\d+\. )", ln)
        if m:
            tag = "ol" if m[1][0].isdigit() else "ul"; items = []
            while i < len(lines) and re.match(r"(- |\d+\. )", lines[i]):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[i])); i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(## |\||- |\d+\. )", lines[i]):
            para.append(lines[i]); i += 1
        p = inline(" ".join(para))
        # a paragraph that opens in bold ("**Hebrew interface.** ...") starts a subsection
        if p.startswith("<b>"):
            # a subsection: its bold opening names it in the chapter's own list of parts
            name = re.sub(r"<[^>]+>", "", re.match(r"<b>(.*?)</b>", p)[1]).strip().rstrip(".")
            sid = f"h-{chap}--{slug(name)}"
            while sid in subs: sid += "-"
            subs.add(sid)
            out.append(f'<p class="hlead" id="{sid}" data-t="{html.escape(name)}">{p}</p>')
        else:
            out.append(p if p.startswith("<figure") else f"<p>{p}</p>")
    if open_sec: out.append("</section>")
    body = "\n".join(out)
    ids = set(re.findall(r'id="(h-[^"]+)"', body))
    for _, chs in groups:
        for c in chs: assert c in ids, f"@group names a chapter that isn't there: {c}"
    assert sorted(c for _, chs in groups for c in chs) == sorted(re.findall(r'<section class="hsec" id="([^"]+)"', body)), "every chapter belongs to one group"
    for w, target in howto: assert target in ids, f"@howto points at a part that isn't there: {target}"
    meta = json.dumps({"groups": groups, "howto": howto}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/json" id="helpMeta">{meta}</script>\n' + body


def copy_help_images(out):
    """Screenshots as JPEGs, 1600px wide (the panel shows them small; a click opens them full size)."""
    d = Path(out) / "help" / "img"; d.mkdir(parents=True, exist_ok=True)
    for f in IMG.glob("*.png"):
        j = d / (f.stem + ".jpg")
        if j.exists() and j.stat().st_mtime >= f.stat().st_mtime: continue
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "72", "-Z", "1600", str(f), "--out", str(j)],
                       check=True, capture_output=True)


if __name__ == "__main__":
    print(help_fragment())
