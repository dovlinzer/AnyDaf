"""guide.md -> the site's Help panel: an HTML fragment (help_fragment()) and its images (copy_help_images()).

Small markdown subset: ## headings, paragraphs, - and 1. lists, pipe tables, ![alt](img/x.png), **bold**, *italic*,
`code`, [text](url), and [[show:action|label]] -> a "Show me" button run by app.html's HELP_SHOW.
Called by prototype/build_prototype.py. Run alone to preview: python3 guide/build_help.py > /tmp/help.html
"""
import html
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
    out, toc, i, lines = [], [], 0, src.split("\n")
    open_sec = False
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1; continue
        if ln.startswith("## "):
            t = ln[3:].strip()
            if open_sec: out.append("</section>")
            out.append(f'<section class="hsec" id="h-{slug(t)}"><h2>{inline(t)}</h2>'); open_sec = True
            toc.append(f'<a href="#h-{slug(t)}">{inline(t)}</a>')
            i += 1; continue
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
        out.append(p if p.startswith("<figure") else f'<p class="hlead">{p}</p>' if p.startswith("<b>") else f"<p>{p}</p>")
    if open_sec: out.append("</section>")
    return '<nav class="htoc">' + "".join(toc) + "</nav>" + "\n".join(out)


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
