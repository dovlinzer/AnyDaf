// PowerPoint export (api/pdf.js fmt=pptx): the print page's content (print.html window.__model) as slides for
// teaching: a title slide, one slide per daf, the outline section by section (long sections run onto more
// slides), each chart as a real PowerPoint table, each picture and sugya diagram as an image on its own slide,
// key terms as a table, and the quiz a question to a slide with the answers at the end. 16:9.
const HEB = /[֐-׿]/g, LAT = /[A-Za-z]/g;
const isHeb = (s) => (String(s).match(HEB) || []).length > (String(s).match(LAT) || []).length;
const BLUE = "1B3A8A", L2 = "3A62A8", TEAL = "2C6A6E", MUTED = "5B6478", AMBER = "9A6212", INK = "1A1F2E";
const W = 13.333, H = 7.5, X = 0.6, CW = W - 2 * X, TOP = 1.35, BH = H - TOP - 0.55;
const SERIF = "Georgia", SANS = "Calibri", HEBF = "Times New Roman";
const BUDGET = 1000;    // characters of outline text that fit on one slide at 17pt

module.exports = async function buildPptx(model, shots, { logo = null } = {}) {
  // its CommonJS build: on Vercel, import() picked up the ES build, which Node there refuses
  const m = require("pptxgenjs"), PptxGenJS = m.default || m;
  const pres = new PptxGenJS();
  pres.layout = "LAYOUT_WIDE";
  pres.title = model.title || "Illustrated Talmud";
  pres.company = "Yeshivat Chovevei Torah";
  const logoData = logo ? "data:image/png;base64," + logo.toString("base64") : null;
  const title = String(model.title || "").replace(/^Illustrated Talmud – /, "");
  pres.defineSlideMaster({ title: "IT", background: { color: "FFFFFF" },
    objects: [
      ...(logoData ? [{ image: { data: logoData, x: X, y: 0.22, w: 0.62, h: 0.34 } }] : []),
      { text: { text: "Illustrated Talmud", options: { x: X + 0.7, y: 0.2, w: 4, h: 0.38, fontFace: SERIF, fontSize: 12, bold: true, color: BLUE } } },
      { text: { text: title, options: { x: W - X - 5, y: 0.2, w: 5, h: 0.38, fontFace: SANS, fontSize: 11, color: MUTED, align: "right" } } },
      { line: { x: X, y: 0.64, w: CW, h: 0, line: { color: "C5D4F2", width: 0.75 } } },
      { text: { text: "Yeshivat Chovevei Torah · italmud.com", options: { x: X, y: H - 0.42, w: 6, h: 0.3, fontFace: SANS, fontSize: 9, color: MUTED } } },
    ],
    slideNumber: { x: W - X - 0.8, y: H - 0.42, w: 0.8, h: 0.3, fontFace: SANS, fontSize: 9, color: MUTED, align: "right" } });

  const tr = (r, o = {}) => ({ text: r.t, options: { bold: r.b, italic: r.i, color: r.c || o.color, fontFace: o.face, ...(isHeb(r.t) ? { rtlMode: true, lang: "he-IL" } : {}) } });
  const plain = (rs) => (rs || []).map((r) => r.t).join("");
  // one paragraph of runs, ending the line; paragraph options sit on its first run
  const paraRuns = (rs, popts = {}, ro = {}) => {
    const out = (rs.length ? rs : [{ t: " " }]).map((r) => tr(r, ro));
    Object.assign(out[0].options, popts);
    out[out.length - 1].options.breakLine = true;
    if (isHeb(plain(rs))) out.forEach((x) => Object.assign(x.options, { rtlMode: true, align: "right" }));
    return out;
  };
  // a slide's title, with where it sits (daf › section) above it; returns where the body can start. Viewers
  // other than PowerPoint ignore shrink-to-fit, so long titles get a smaller size and a second line up front.
  const heading = (s, text, sub) => {
    let y = 0.76;
    if (sub) { s.addText(sub, { x: X, y, w: CW, h: 0.28, fontFace: SANS, fontSize: 11, color: MUTED }); y += 0.28; }
    const long = String(text).length > 62, size = long ? 20 : 24, h = long ? 0.78 : 0.5;
    s.addText(text, { x: X, y, w: CW, h, fontFace: SERIF, fontSize: size, bold: true, color: BLUE, valign: "top", margin: 0,
                      ...(isHeb(text) ? { rtlMode: true, align: "right" } : {}) });
    return y + h + 0.12;
  };
  const slide = () => pres.addSlide({ masterName: "IT" });

  // title slide
  { const s = pres.addSlide();
    s.background = { color: "FFFFFF" };
    if (logoData) s.addImage({ data: logoData, x: X, y: 1.6, w: 1.6, h: 0.88 });
    s.addText("Illustrated Talmud", { x: X, y: 2.7, w: CW, h: 1, fontFace: SERIF, fontSize: 44, bold: true, color: BLUE });
    s.addShape(pres.ShapeType.line, { x: X, y: 3.75, w: CW, h: 0, line: { color: BLUE, width: 2 } });
    s.addText(model.what || "", { x: X, y: 3.95, w: CW, h: 0.6, fontFace: SANS, fontSize: 24, color: INK });
    s.addText(model.parts || "", { x: X, y: 4.55, w: CW, h: 0.4, fontFace: SANS, fontSize: 14, color: MUTED });
    s.addText("Yeshivat Chovevei Torah · italmud.com", { x: X, y: H - 0.9, w: CW, h: 0.4, fontFace: SANS, fontSize: 12, color: MUTED }); }

  // the outline section by section: a heading starts a slide; its summary line and bullets fill it
  let cur = null, curDaf = "", path = [], answers = [], pendingDaf = null, skipShiur = false;
  const flush = () => {
    if (!cur) return;
    if (cur.paras.length) {
      let chunk = [], n = 0, part = 0;
      const emit = () => { const s = slide(); const y = heading(s, cur.title + (part ? " (cont.)" : ""), cur.sub);
        s.addText(chunk.flat(), { x: X, y, w: CW, h: H - 0.55 - y, fontFace: SANS, fontSize: 17, color: INK, valign: "top", paraSpaceAfter: 6, fit: "shrink" });
        part++; chunk = []; n = 0; };
      for (const p of cur.paras) { if (n && n + p.len > BUDGET) emit(); chunk.push(p.runs); n += p.len; }
      if (chunk.length) emit();
    }
    cur = null;
  };
  const sectionOf = (b) => { const t = plain(b.r); const sub = [curDaf, ...path.slice(0, Math.max(0, (b.lv || 1) - 1))].filter(Boolean).join(" › ");
    path[(b.lv || 1) - 1] = t; path.length = b.lv || 1; return { title: t + (b.amud ? `  ·  ${b.amud}` : ""), sub, paras: [] }; };
  const addPara = (rs, popts, ro, extra = 0) => { if (!cur) cur = { title: curDaf || title, sub: "", paras: [] };
    cur.paras.push({ runs: paraRuns(rs, popts, ro), len: plain(rs).length + 40 + extra }); };

  for (const b of model.blocks) {
    if (skipShiur && !["daf", "part", "q", "ans"].includes(b.t)) continue;
    if (b.t === "part" || b.t === "daf") skipShiur = /shiur/i.test(b.text || "");
    switch (b.t) {
      case "daf": {
        flush(); curDaf = b.title.trim(); path = [];
        const s = slide();
        s.addText(curDaf, { x: X, y: 2.4, w: CW, h: 0.9, fontFace: SERIF, fontSize: 40, bold: true, color: INK });
        if (b.he) s.addText(b.he, { x: X, y: 3.3, w: CW, h: 0.7, fontFace: HEBF, fontSize: 30, color: MUTED, rtlMode: true, align: "left" });
        cur = null; pendingDaf = s;
        break;
      }
      case "sum":
        if (pendingDaf) pendingDaf.addText(b.r.map((r) => tr(r)), { x: X, y: 4.2, w: CW, h: 2.4, fontFace: SERIF, fontSize: 18, color: INK, valign: "top", fit: "shrink" });
        break;
      case "part":
        flush(); pendingDaf = null;
        if (!b.answers && !/Gemara|הגמרא/.test(b.text)) cur = { title: b.text, sub: curDaf, paras: [] };
        break;
      case "amud": break;
      case "h": if (b.shiur) { flush(); cur = null; skipShiur = true; break; } skipShiur = false; flush(); pendingDaf = null; cur = sectionOf(b); break;
      case "path": if (cur) cur.sub = [curDaf, plain(b.r)].filter(Boolean).join(" › "); break;
      case "gist": addPara(b.r, { paraSpaceAfter: 8 }, { face: SERIF, color: INK }); break;
      case "note": addPara(b.r, {}, { color: MUTED }); break;
      case "li":
        addPara(b.shiur ? [{ t: isHeb(plain(b.r)) ? "מהשיעור  " : "SHIUR  ", b: true, c: AMBER }, ...b.r] : b.r, { bullet: { indent: 18 }, indentLevel: b.lv || 0 });
        break;
      case "term":
        addPara([...b.r, { t: " — " }, ...b.d], { paraSpaceAfter: 6 }, {}, 20);
        break;
      case "table": {
        flush(); pendingDaf = null;
        const s = slide();
        const ty = heading(s, b.title || b.num, [curDaf, b.num].filter(Boolean).join(" · "));
        const cols = Math.max(...b.rows.map((r) => r.length));
        const first = Math.min(2.6, CW * 0.24), rest = (CW - first) / Math.max(1, cols - 1);
        const rows = b.rows.map((r, ri) => r.map((c, ci) => ({
          text: (c.r.length ? c.r : [{ t: "" }]).map((x) => tr(x)),
          options: { fill: { color: ri === 0 ? "EEF0F4" : ci === 0 ? "F7F8FA" : "FFFFFF" }, bold: ri === 0 || ci === 0 || undefined,
                     color: ri === 0 ? MUTED : INK, fontSize: ri === 0 ? 11 : 12, valign: "top", margin: 0.06,
                     colspan: r.length === 1 && cols > 1 ? cols : undefined } })));   // a group band spans the table
        s.addTable(rows, { x: X, y: ty, w: CW, colW: [first, ...Array(cols - 1).fill(rest)], fontFace: SANS,
                           border: { type: "solid", pt: 0.75, color: "DCE0EA" }, autoPage: true, autoPageRepeatHeader: true,
                           autoPageHeaderRows: 1, newSlideStartY: TOP + 0.05, masterName: "IT" });
        break;
      }
      case "img": {
        flush(); pendingDaf = null;
        const sh = shots[b.shot];
        const s = slide();
        const iy = heading(s, b.title || b.num, [curDaf, b.num].filter(Boolean).join(" · "));
        const capH = b.cap && b.cap.length ? 0.6 : 0;
        if (sh) {
          const bw = CW, bh = H - 0.6 - iy - capH, k = Math.min(bw / sh.w, bh / sh.h);
          const w = sh.w * k, h = sh.h * k;
          s.addImage({ data: "data:image/png;base64," + sh.data.toString("base64"), x: X + (bw - w) / 2, y: iy, w, h,
                       altText: plain(b.cap) || b.title || b.num });
        }
        if (capH) s.addText(b.cap.map((r) => tr(r)), { x: X, y: H - 0.5 - capH, w: CW, h: capH, fontFace: SANS, fontSize: 12, color: MUTED, valign: "top" });
        break;
      }
      case "q": {
        flush(); pendingDaf = null;
        const s = slide();
        heading(s, `Question ${b.n}`, curDaf);
        s.addText(b.r.map((r) => tr(r)), { x: X, y: TOP + 0.1, w: CW, h: 1.3, fontFace: SERIF, fontSize: 24, color: INK, valign: "top", fit: "shrink" });
        s.addText(b.opts.flatMap((o, i) => paraRuns([{ t: `${String.fromCharCode(65 + i)}.  `, b: true, c: BLUE }, ...o], { paraSpaceAfter: 10 })),
                  { x: X + 0.3, y: TOP + 1.5, w: CW - 0.3, h: BH - 1.5, fontFace: SANS, fontSize: 20, color: INK, valign: "top", fit: "shrink" });
        break;
      }
      case "ans": answers.push(b); break;
      case "gem": case "quote": break;   // the Gemara text and the written shiur aren't put on slides
      default: if (b.r) addPara(b.r);
    }
  }
  flush();
  if (answers.length) {
    for (let i = 0; i < answers.length; i += 5) {
      const s = slide();
      heading(s, "Answers" + (i ? " (cont.)" : ""));
      s.addText(answers.slice(i, i + 5).flatMap((a) => paraRuns([{ t: `${a.n}.  `, b: true, c: BLUE }, ...a.r], { paraSpaceAfter: 10 })),
                { x: X, y: TOP + 0.05, w: CW, h: BH, fontFace: SANS, fontSize: 16, color: INK, valign: "top", fit: "shrink" });
    }
  }
  return Buffer.from(await pres.write({ outputType: "nodebuffer" }));
};
