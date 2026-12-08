// Print and export: opens this site's own print page (print.html) in a headless Chromium on the
// server and returns it as a PDF (Letter or A4, portrait or landscape, with the brand in a running
// header and page numbers in the footer), or one chart / illustration / diagram alone as a PNG or a
// one-page PDF. Not the browser's print dialog: the reader just gets a file.
//
// Query: k=key[,key,key] (data files, at most 3), amud=11a, vis=after (visuals after the outline), grp=type, inc=outline,charts,ills,diagrams,summary,
// terms,gemara,quiz, level=1..3, shiur=0|1, paper=letter|a4, orient=portrait|landscape,
// fmt=pdf|png|docx|pptx (Word and PowerPoint: lib/export-docx.js, lib/export-pptx.js), only=charts:2
// (one visual, png or pdf), name=file name. Overview charts: ov=id[,id...] (data/overview_charts.json, at most
// 100) in place of k; with fmt=png, the first chart alone (only=charts:0).
// Locally (tests): CHROME_PATH=<a Chrome binary> PRINT_BASE=http://localhost:7830 PRINT_PATH=/print.html
const KINDS = new Set(["outline", "charts", "ills", "diagrams", "summary", "terms", "gemara", "shiur", "quiz"]);

let browserP = null;   // kept warm between requests on the same instance
async function browser() {
  if (browserP) {
    const b = await browserP.catch(() => null);
    if (b && b.connected) return b;
  }
  const puppeteer = (await import("puppeteer-core")).default;   // ES modules: import(), not require()
  if (process.env.CHROME_PATH) {
    browserP = puppeteer.launch({ executablePath: process.env.CHROME_PATH, headless: true, args: ["--no-sandbox"] });
  } else {
    const chromium = (await import("@sparticuz/chromium")).default;
    browserP = puppeteer.launch({ args: chromium.args, executablePath: await chromium.executablePath(), headless: true,
                                  defaultViewport: { width: 1200, height: 900 } });
  }
  return browserP;
}

let logoP = null;      // the YCT logo for the running header (header templates can't load files)
async function logo(base) {
  if (!logoP) logoP = fetch(`${base}/brand/yct-logo-color.png`).then(async (r) => {
    if (!r.ok) throw new Error("logo");
    return "data:image/png;base64," + Buffer.from(await r.arrayBuffer()).toString("base64");
  }).catch(() => { logoP = null; return ""; });
  return logoP;
}

const escHtml = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

module.exports = async (req, res) => {
  const q = req.query || {};
  const keys = String(q.k || "").split(",").filter((k) => /^[a-z0-9_]{3,60}$/i.test(k));
  const ov = String(q.ov || "").split(",").filter((k) => /^[a-z0-9_]{2,60}$/.test(k)).slice(0, 100);
  if (!ov.length && (!keys.length || keys.length > 3)) {
    res.status(400).json({ error: "Choose one to three dafim" });
    return;
  }
  const inc = String(q.inc || "outline,charts,ills,diagrams,summary").split(",").filter((x) => KINDS.has(x));
  const amud = /^\d{1,3}[ab]$/.test(String(q.amud || "")) ? String(q.amud) : "";
  let only = /^(charts|ills|diagrams):\d{1,3}$/.test(String(q.only || "")) ? String(q.only) : "";
  const fmt = ["png", "docx", "pptx"].includes(q.fmt) ? q.fmt : "pdf";
  if (ov.length && fmt === "png") only = "charts:0";
  const paper = q.paper === "a4" ? "A4" : "Letter";
  const landscape = q.orient === "landscape";
  const level = Math.min(3, Math.max(1, parseInt(q.level, 10) || 2));
  const name = String(q.name || "illustrated-talmud").replace(/[^A-Za-z0-9 _.-]/g, "").slice(0, 80) || "illustrated-talmud";

  const proto = (req.headers["x-forwarded-proto"] || "https").split(",")[0];
  const base = process.env.PRINT_BASE || `${proto}://${req.headers.host}`;
  const params = ov.length ? new URLSearchParams({ ov: ov.join(",") })
    : new URLSearchParams({ k: keys.join(","), inc: inc.join(","), level: String(level), shiur: q.shiur === "0" ? "0" : "1" });
  params.set("paper", paper === "A4" ? "a4" : "letter");
  if (landscape) params.set("orient", "landscape");
  if (q.vis === "after") params.set("vis", "after");
  if (q.grp === "type") params.set("grp", "type");
  if (fmt === "docx" || fmt === "pptx") params.set("fit", "0");   // pictures are photographed at full size
  if (amud) params.set("amud", amud);
  if (only) params.set("only", only);
  const url = `${base}${process.env.PRINT_PATH || "/print"}?${params}`;

  let page;
  try {
    const b = await browser();
    page = await b.newPage();
    await page.setViewport({ width: only ? 1500 : (fmt === "pptx" || landscape ? 1100 : 816), height: 1000, deviceScaleFactor: fmt === "pdf" ? 1 : 2 });
    await page.goto(url, { waitUntil: "networkidle0", timeout: 30000 });
    await page.waitForFunction("window.__ready === true", { timeout: 30000 });
    const err = await page.evaluate("window.__error || ''");
    if (err) {
      res.status(404).json({ error: err });
      return;
    }
    let body, type;
    if (!only && (fmt === "docx" || fmt === "pptx")) {
      // Word / PowerPoint: the page's content in order (print.html window.__model), with each picture and
      // diagram photographed at twice the size; charts go in as real tables
      const model = await page.evaluate("window.__model()");
      const shots = {};
      // pictures and diagrams, and (Word only) each chart cell's drawings and outcome icons
      const ids = model.blocks.flatMap((b) => b.t === "img" ? [b.shot]
        : b.t === "table" && fmt === "docx" ? b.rows.flat().flatMap((c) => c.img || []) : []);
      for (const id of ids) {
        const el = await page.$(`[data-shot="${id}"]`);
        const box = el && await el.boundingBox();
        if (!box) continue;
        shots[id] = { data: Buffer.from(await el.screenshot({ type: "png", omitBackground: true })), w: box.width, h: box.height };
      }
      const logoUrl = await logo(base);
      const logoBuf = logoUrl ? Buffer.from(logoUrl.split(",")[1], "base64") : null;
      if (fmt === "docx") {
        body = await require("../lib/export-docx.js")(model, shots, { paper, landscape, logo: logoBuf });
        type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
      } else {
        body = await require("../lib/export-pptx.js")(model, shots, { logo: logoBuf });
        type = "application/vnd.openxmlformats-officedocument.presentationml.presentation";
      }
    } else if (only) {
      const el = await page.$("#visual");
      const box = await el.boundingBox();
      if (fmt === "png") {
        body = await el.screenshot({ type: "png", omitBackground: false });
        type = "image/png";
      } else {
        // one page the size of the visual, still vector
        const w = Math.ceil(box.width + 2 * box.x), h = Math.ceil(box.height + 2 * box.y);
        body = await page.pdf({ width: `${w}px`, height: `${h}px`, printBackground: true, pageRanges: "1",
                                margin: { top: 0, right: 0, bottom: 0, left: 0 } });
        type = "application/pdf";
      }
    } else {
      const title = await page.evaluate("window.__title || document.title");
      const img = await logo(base);
      const headerTemplate = `<div style="width:100%;margin:0 0.55in;display:flex;align-items:center;gap:8px;font:9px 'Public Sans',Helvetica,Arial,sans-serif;color:#5B6478;border-bottom:0.6px solid #C5D4F2;padding-bottom:4px">
        ${img ? `<img src="${img}" style="height:16px">` : ""}<span style="font:600 10px Georgia,serif;color:#1B3A8A">Illustrated Talmud</span>
        <span style="margin-left:auto">${escHtml(String(title).replace(/^Illustrated Talmud – /, ""))}</span></div>`;
      const footerTemplate = `<div style="width:100%;margin:0 0.55in;display:flex;font:8px 'Public Sans',Helvetica,Arial,sans-serif;color:#5B6478">
        <span>Yeshivat Chovevei Torah · italmud.com</span><span style="margin-left:auto"><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>`;
      // the print page's own @page rules set the size: a visual turned the other way gets a page of its own
      body = await page.pdf({ format: paper, landscape, preferCSSPageSize: true, printBackground: true, displayHeaderFooter: true,
                              headerTemplate, footerTemplate,
                              margin: { top: "0.75in", bottom: "0.6in", left: "0.55in", right: "0.55in" } });
      type = "application/pdf";
    }
    res.setHeader("Content-Type", type);
    res.setHeader("Content-Disposition", `attachment; filename="${name}.${fmt}"`);
    res.setHeader("Cache-Control", "public, max-age=600, s-maxage=3600");
    res.status(200).send(Buffer.from(body));
  } catch (e) {
    res.status(500).json({ error: "Couldn't make the file: " + (e && e.message ? e.message : e) });
  } finally {
    if (page) page.close().catch(() => {});
  }
};
