// Word export (api/pdf.js fmt=docx): the print page's content (print.html window.__model) as a .docx people
// can edit: real headings (they show in Word's navigation pane), bullets, charts as Word tables, pictures and
// sugya diagrams as images, the Gemara as a two-column table. Logo and title in the header, page numbers below.
const HEB = /[֐-׿]/g, LAT = /[A-Za-z]/g;
const isHeb = (s) => (String(s).match(HEB) || []).length > (String(s).match(LAT) || []).length;
const BLUE = "1B3A8A", L2 = "3A62A8", TEAL = "2C6A6E", MUTED = "5B6478", AMBER = "9A6212";

module.exports = async function buildDocx(model, shots, { paper = "Letter", landscape = false, logo = null } = {}) {
  const d = await import("docx");
  const { Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ImageRun,
          Header, Footer, AlignmentType, PageNumber, ShadingType, BorderStyle, PageOrientation, TabStopType } = d;
  const FONT = "Calibri", SERIF = "Georgia", HEBF = "Times New Roman";
  // page and the width left for content, in twips and in pixels (96 dpi) for images
  const P = paper === "A4" ? { w: 11906, h: 16838 } : { w: 12240, h: 15840 };
  const M = 1000;                                   // ~0.7in margins
  // a chart or picture that print.html turned the other way (flip) gets a section of its own in that orientation
  const dims = (l) => ({ tw: (l ? P.h : P.w) - 2 * M, imgH: Math.floor(((l ? P.w : P.h) - 2 * M - 1400) / 15) });
  let contentTw, contentPx, maxImgH;
  const setDims = (l) => { const x = dims(l); contentTw = x.tw; contentPx = Math.floor(x.tw / 15); maxImgH = x.imgH; };
  setDims(landscape);

  const run = (r, extra = {}) => new TextRun({
    text: r.t, bold: r.b, italics: r.i, color: r.c || extra.color, size: extra.size,
    font: { ascii: extra.font || FONT, hAnsi: extra.font || FONT, cs: HEBF }, rightToLeft: isHeb(r.t) || undefined,
  });
  const runsOf = (rs, extra) => (rs || []).flatMap((r) => r.t.split("\n").map((t, i) => i ? [new TextRun({ break: 1 }), run({ ...r, t }, extra)] : [run({ ...r, t }, extra)]).flat());
  const plain = (rs) => (rs || []).map((r) => r.t).join("");
  const para = (rs, o = {}, extra) => {
    const rtl = isHeb(plain(rs));
    return new Paragraph({ children: runsOf(rs, extra), bidirectional: rtl || undefined, ...o });
  };

  // a chart cell's drawings and outcome icons (print.html marks them, api/pdf.js photographs them): small pictures
  // in a line above the cell's text, at their size on screen, narrower if the cell is
  const cellArt = (c, wTw) => {
    const xs = (c.img || []).map((id) => shots[id]).filter(Boolean);
    if (!xs.length) return [];
    const room = Math.max(20, Math.floor(wTw / 15) - 14);
    return [new Paragraph({ spacing: { after: 40 }, children: xs.flatMap((s, i) => {
      const k = Math.min(0.85, room / s.w);
      return [...(i ? [new TextRun({ text: " " })] : []), new ImageRun({ type: "png", data: s.data,
        transformation: { width: Math.round(s.w * k), height: Math.round(s.h * k) } })];
    }) })];
  };
  const secs = [{ land: landscape, kids: [] }];
  const body = { push: (...xs) => secs[secs.length - 1].kids.push(...xs) };
  const turn = (l) => { const last = secs[secs.length - 1]; if (last.land === l) return;
    if (last.kids.length) secs.push({ land: l, kids: [] }); else last.land = l; setDims(l); };
  // page 1: the brand
  body.push(new Paragraph({ children: [
    ...(logo ? [new ImageRun({ type: "png", data: logo, transformation: { width: 95, height: 52 } }), new TextRun({ text: "   " })] : []),
    new TextRun({ text: "Illustrated Talmud", bold: true, size: 40, color: BLUE, font: SERIF }) ],
    border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: BLUE, space: 6 } }, spacing: { after: 80 } }));
  body.push(new Paragraph({ children: [new TextRun({ text: model.what || "", size: 24, color: MUTED }),
    new TextRun({ text: model.parts ? `   ·   ${model.parts}` : "", size: 18, color: MUTED })], spacing: { after: 240 } }));

  let firstDaf = true;
  for (const b of model.blocks) {
    if (b.t === "table" || b.t === "img") turn(b.flip ? !landscape : landscape);
    else turn(landscape);
    switch (b.t) {
      case "daf":
        body.push(new Paragraph({ heading: HeadingLevel.TITLE, pageBreakBefore: !firstDaf || undefined, spacing: { after: 80 },
          children: [new TextRun({ text: b.title.trim(), font: SERIF, size: 36, bold: true, color: "1A1F2E" }),
                     ...(b.he ? [new TextRun({ text: "   " }), new TextRun({ text: b.he, font: { ascii: HEBF, cs: HEBF, hAnsi: HEBF }, size: 32, color: MUTED, rightToLeft: true })] : [])] }));
        firstDaf = false;
        break;
      case "sum": body.push(para(b.r, { spacing: { after: 200 } }, { size: 23, font: SERIF })); break;
      case "part":
        body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: (b.answers || b.np) || undefined, children: [new TextRun({ text: b.text, color: TEAL, font: FONT, size: 26, bold: true })],
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "DCE0EA", space: 2 } }, spacing: { before: 280, after: 120 } }));
        break;
      case "amud":
        body.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 120 },
          children: [new TextRun({ text: `— ${b.text} —`, color: MUTED, size: 18, bold: true })] }));
        break;
      case "h": {
        const lv = Math.min(b.lv || 3, 4);
        const H = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4][lv - 1];
        const size = [30, 26, 23, 21][lv - 1], color = lv === 1 ? BLUE : lv === 2 ? L2 : "1A1F2E";
        const rs = runsOf(b.r, { font: SERIF, size, color });
        if (b.amud) rs.push(new TextRun({ text: `   ${b.amud}`, size: 16, color: MUTED, font: FONT }));
        body.push(new Paragraph({ heading: H, children: rs, keepNext: true, spacing: { before: lv === 1 ? 320 : 200, after: 80 },
                                  bidirectional: isHeb(plain(b.r)) || undefined }));
        break;
      }
      case "path": body.push(para(b.r, { spacing: { after: 0 } }, { size: 17, color: MUTED })); break;
      case "gist": body.push(para(b.r, { spacing: { after: 100 } }, { font: SERIF, size: 22 })); break;
      case "note": body.push(para(b.r, { spacing: { after: 120 } }, { size: 18, color: MUTED })); break;
      case "li":
        if (b.shiur) body.push(new Paragraph({ bullet: { level: b.lv || 0 }, shading: { type: ShadingType.CLEAR, color: "auto", fill: "FBF1DF" },
          children: [new TextRun({ text: isHeb(plain(b.r)) ? "מהשיעור  " : "SHIUR  ", bold: true, size: 15, color: AMBER, rightToLeft: isHeb(plain(b.r)) || undefined }), ...runsOf(b.r)], spacing: { after: 60 },
          bidirectional: isHeb(plain(b.r)) || undefined }));
        else body.push(para(b.r, { bullet: { level: b.lv || 0 }, spacing: { after: 60 } }));
        break;
      case "table": {
        body.push(new Paragraph({ keepNext: true, spacing: { before: 200, after: 80 }, children: [
          new TextRun({ text: (b.num || "").toUpperCase() + "  ", bold: true, size: 15, color: MUTED }),
          new TextRun({ text: b.title, bold: true, size: 21 })] }));
        const cols = Math.max(...b.rows.map((r) => r.length));
        const w = Math.floor(contentTw / cols);
        const rtlT = isHeb(b.rows.flat().map((c) => plain(c.r)).join(" "));
        body.push(new Table({ width: { size: contentTw, type: WidthType.DXA }, columnWidths: Array(cols).fill(w), visuallyRightToLeft: rtlT || undefined,
          // a row of one cell in a wider table (an overview chart's group band) spans it
          rows: b.rows.map((r, ri) => new TableRow({ tableHeader: ri === 0 || undefined, cantSplit: true, children: r.map((c, ci) => new TableCell({
            width: { size: r.length === 1 ? w * cols : w, type: WidthType.DXA }, columnSpan: r.length === 1 && cols > 1 ? cols : undefined,
            shading: ri === 0 ? { type: ShadingType.CLEAR, color: "auto", fill: "EEF0F4" } : ci === 0 ? { type: ShadingType.CLEAR, color: "auto", fill: "F7F8FA" } : undefined,
            margins: { top: 60, bottom: 60, left: 90, right: 90 },
            children: [...cellArt(c, r.length === 1 ? w * cols : w), para(c.r, {}, { size: ri === 0 ? 17 : 19, color: ri === 0 ? MUTED : undefined })] })) })) }));
        body.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
        break;
      }
      case "img": {
        const s = shots[b.shot];
        body.push(new Paragraph({ keepNext: true, spacing: { before: 200, after: 60 }, children: [
          new TextRun({ text: (b.num || "").toUpperCase() + "  ", bold: true, size: 15, color: MUTED }),
          new TextRun({ text: b.title, bold: true, size: 21 })] }));
        if (s) {
          let w = s.w, h = s.h;
          const k = Math.min(1, contentPx / w, maxImgH / h);
          w = Math.round(w * k); h = Math.round(h * k);
          body.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: !!(b.cap && b.cap.length) || undefined,
            children: [new ImageRun({ type: "png", data: s.data, transformation: { width: w, height: h },
                                      altText: { title: b.title || b.num, description: plain(b.cap) || b.title || "", name: b.num || "image" } })] }));
        }
        if (b.cap && b.cap.length) body.push(para(b.cap, { spacing: { after: 160 } }, { size: 18, color: MUTED }));
        break;
      }
      case "term":
        body.push(para(b.r, { keepNext: true, spacing: { before: 120, after: 20 } }, { size: 21 }));
        body.push(para(b.d, { indent: { left: 360 }, spacing: { after: b.od.length ? 20 : 80 } }));
        if (b.od.length) body.push(para(b.od, { indent: { left: 360 }, spacing: { after: 80 } }, { size: 18, color: MUTED }));
        break;
      case "gem": {
        const half = Math.floor(contentTw / 2), none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
        const brd = { top: { style: BorderStyle.SINGLE, size: 2, color: "EEF0F4" }, bottom: none, left: none, right: none };
        body.push(new Table({ width: { size: contentTw, type: WidthType.DXA }, columnWidths: [half, half],
          borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none },
          rows: [new TableRow({ cantSplit: true, children: [
            new TableCell({ width: { size: half, type: WidthType.DXA }, borders: brd, margins: { top: 60, bottom: 60, left: 60, right: 160 },
              children: [new Paragraph({ bidirectional: true, alignment: AlignmentType.RIGHT,
                children: [new TextRun({ text: b.he, rightToLeft: true, size: 26, font: { ascii: HEBF, cs: HEBF, hAnsi: HEBF } })] })] }),
            new TableCell({ width: { size: half, type: WidthType.DXA }, borders: brd, margins: { top: 60, bottom: 60, left: 160, right: 60 },
              children: [para(b.en, b.rtlEn ? { alignment: AlignmentType.RIGHT } : {}, { size: 19 })] })] })] }));
        break;
      }
      case "quote":   // a Gemara passage the shiur quotes: Hebrew, then English, set in from the margin with a teal rule
        body.push(new Paragraph({ bidirectional: true, alignment: AlignmentType.RIGHT, keepNext: true, indent: { left: 360, right: 200 },
          border: { right: { style: BorderStyle.SINGLE, size: 18, color: TEAL, space: 8 } }, shading: { type: ShadingType.CLEAR, color: "auto", fill: "F6F8F8" },
          spacing: { before: 120, after: 0 }, children: [new TextRun({ text: b.he, rightToLeft: true, size: 25, font: { ascii: HEBF, cs: HEBF, hAnsi: HEBF } })] }));
        body.push(para(b.en, { indent: { left: 360, right: 200 }, shading: { type: ShadingType.CLEAR, color: "auto", fill: "F6F8F8" },
          border: { left: { style: BorderStyle.SINGLE, size: 18, color: TEAL, space: 8 } }, spacing: { after: 160 } }, { size: 19 }));
        break;
      case "q":
        body.push(new Paragraph({ keepNext: true, spacing: { before: 160, after: 40 }, children: [new TextRun({ text: `${b.n}. `, bold: true }), ...runsOf(b.r)] }));
        b.opts.forEach((o, i) => body.push(new Paragraph({ indent: { left: 420 }, keepNext: i < b.opts.length - 1 || undefined, spacing: { after: 20 },
          children: [new TextRun({ text: `${String.fromCharCode(65 + i)}. ` }), ...runsOf(o)] })));
        break;
      case "ans":
        body.push(new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: `${b.n}. `, bold: true }), ...runsOf(b.r)] }));
        break;
      default:
        if (b.r) body.push(para(b.r, { spacing: { after: 100 } }));
    }
  }

  const title = String(model.title || "").replace(/^Illustrated Talmud – /, "");
  const mkHeader = (contentTw) => new Header({ children: [new Paragraph({
    tabStops: [{ type: TabStopType.RIGHT, position: contentTw }],
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "C5D4F2", space: 4 } },
    children: [
      ...(logo ? [new ImageRun({ type: "png", data: logo, transformation: { width: 29, height: 16 } }), new TextRun({ text: "  " })] : []),
      new TextRun({ text: "Illustrated Talmud", bold: true, color: BLUE, size: 18, font: SERIF }),
      new TextRun({ text: `\t${title}`, color: MUTED, size: 16 })] })] });
  const mkFooter = (contentTw) => new Footer({ children: [new Paragraph({
    tabStops: [{ type: TabStopType.RIGHT, position: contentTw }],
    children: [new TextRun({ text: "Yeshivat Chovevei Torah · italmud.com", color: MUTED, size: 15 }),
               new TextRun({ children: ["\t", PageNumber.CURRENT, " / ", PageNumber.TOTAL_PAGES], color: MUTED, size: 15 })] })] });

  const doc = new Document({
    creator: "Illustrated Talmud (Yeshivat Chovevei Torah)", title: model.title || "Illustrated Talmud",
    styles: { default: { document: { run: { font: FONT, size: 21, color: "1A1F2E" }, paragraph: { spacing: { line: 276 } } } } },
    sections: secs.filter((x) => x.kids.length).map((x) => ({
      properties: { page: { size: { width: P.w, height: P.h, orientation: x.land ? PageOrientation.LANDSCAPE : PageOrientation.PORTRAIT },
                            margin: { top: M, bottom: M, left: M, right: M, header: 500, footer: 500 } } },
      headers: { default: mkHeader(dims(x.land).tw) }, footers: { default: mkFooter(dims(x.land).tw) }, children: x.kids,
    })),
  });
  return Buffer.from(await Packer.toBuffer(doc));
};
