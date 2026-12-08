// The daf at the center (December 2026): the classic page, its margin and Rashi/Tosafot references as live links,
// sages, terms and measures linked on the printed page, then the study tools as windows. Clips are A_<name>.mp4.
//   node capture/dafalone.mjs              all takes
//   node capture/dafalone.mjs tosafot      just these
import * as L from "./lib.mjs";

const DAF = "#Bava_Metzia/3/Example";
// DA_ZOOM=2.5 DA_PREFIX=B: the same takes with the daf zoomed in further (clips B_*), for the closer version
const Z = +(process.env.DA_ZOOM || 1.75), PFX = process.env.DA_PREFIX || "A";
const C = { ms: 1000, pause: 250 };
const FULL = [0, 0, 1600, 900];
// the reader's settings for these takes: daf at the center, links in the text, Gemara references open as the daf page
const SET = { layout: "text", pane: "page", textLinks: true, xrRefView: "page", xrMode: "dots", pgShut: false, pageZoom: 1, fw: {},
  rmNames: "tr", flipEn: true, flipLang: "both", flipUnit: "phrase", secMark: "marks", secMarkV2: 1 };   // Rambam's books transliterated (author, 2026-12-04); the flip card on

async function open() {
  const s = await L.open();
  await s.ctx.addInitScript((set) => { try { const p = JSON.parse(localStorage.getItem("adw") || "{}");
    if (!sessionStorage.getItem("daSet")) { Object.assign(p, set); localStorage.setItem("adw", JSON.stringify(p)); sessionStorage.setItem("daSet", "1"); } } catch (e) {} }, SET);
  return s;
}
async function ready(s, hash = DAF, amud = "3a") {
  await L.load(s, hash);
  // hide the scan's own border lines (a thin line at the top and left, a heavier one at the bottom)
  await s.page.addStyleTag({ content: "#pageEl,dialog.xsrc img{clip-path:inset(0.45% 0 0.8% 0.55%)}" });
  await s.page.evaluate((am) => { Object.keys(FW).forEach((k) => fwClose(k)); showAmud(am); }, amud);
  await L.sleep(3500);
}
// zoom the daf page in steps (the slider's own steps), keeping the middle of the view in place
async function zoomTo(s, z, step = 260) {
  for (const v of [1, 1.25, 1.5, 1.75, 2, 2.5, z].filter((v, i, a) => v <= z && a.indexOf(v) === i)) {
    await s.page.evaluate((v) => { prefs.pageZoom = v; applyPage(v); if (typeof gemSlider !== "undefined" && gemSlider) gemSlider.set(v); }, v);
    await L.sleep(step);
  }
}
// scroll the daf page so a point of the page (fractions of its width and height) sits at (cx, cy) of the view, smoothly
async function pageTo(s, fx, fy, ms = 1200, cy = 0.5, cx = 0.5) {
  await s.page.evaluate(async ({ fx, fy, ms, cx, cy }) => {
    const pi = $("pageImg"), r = $("pageEl").getBoundingClientRect(), pr = pi.getBoundingClientRect();
    const dx = r.left + fx * r.width - (pr.left + pr.width * cx), dy = fy == null ? 0 : r.top + fy * r.height - (pr.top + pr.height * cy);
    const x0 = pi.scrollLeft, y0 = pi.scrollTop, t0 = performance.now();
    const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
    await new Promise((res) => { const f = (now) => { const t = Math.min(1, (now - t0) / ms); pi.scrollLeft = x0 + dx * ease(t); pi.scrollTop = y0 + dy * ease(t); t < 1 ? requestAnimationFrame(f) : res(); }; requestAnimationFrame(f); });
  }, { fx, fy, ms, cx, cy });
}
// a linked word on the page (PLK: s sage, t term, m measure, r reference), by kind and an optional value test
const linkPt = (s, k, v) => s.page.evaluate(({ k, v }) => {
  const b = PLK.find((x) => x.k === k && (v == null || String(x.v).startsWith(v))); if (!b) return null;
  const r = $("pageEl").getBoundingClientRect(); return { fx: b.x + b.w / 2, fy: b.y + b.h / 2, x: r.left + (b.x + b.w / 2) * r.width, y: r.top + (b.y + b.h / 2) * r.height };
}, { k, v });
async function tapLink(s, k, v, hold = 1200, closeUp = true) {
  let b = await linkPt(s, k, v); if (!b) { console.log("  no link", k, v); return false; }
  await pageTo(s, b.fx, b.fy, 1100, 0.45); await L.sleep(300);
  b = await linkPt(s, k, v);
  if (closeUp) await L.focus(s, [b.x - 360, b.y - 200, 720, 400]);   // move in on the underlined word
  await L.glide(s, [b.x, b.y], 1000); await L.sleep(hold);
  L.mark(s, `tap ${k} ${v ?? ""}`);
  await s.page.mouse.down(); await L.sleep(70); await s.page.mouse.up();
  return true;
}
const closeAll = (s) => s.page.evaluate(() => { document.querySelectorAll("dialog.xsrc[open]").forEach((d) => d.close()); ["gwin", "swin"].forEach((i) => { $(i).hidden = true; });
  document.querySelectorAll(".mpop,.sgx").forEach((x) => x.remove()); });
async function marginLink(s, ref) {
  const a = s.page.locator(`#pageImg a[data-ref^="${ref}"]`).first();
  await a.evaluate((el) => el.scrollIntoView({ block: "center", behavior: "smooth" })); await L.sleep(1300);
  return a;
}
const LEFT_WIN = (s) => s.page.addStyleTag({ content: "dialog.xsrc[open]{margin:auto auto auto 20px!important}" });
async function dialogHold(s, ms = 3000) { await L.sleep(800); await L.focus(s, "dialog.xsrc[open]", { pad: 20 }); await L.sleep(ms); }
async function toText(s, ms = 3500) {
  const b = s.page.locator('dialog.xsrc[open] .xsrc-view button[data-v="text"]');
  if (await b.count()) { await L.click(s, b, C); await L.sleep(ms); }
}
async function closeDialog(s) { await L.click(s, s.page.locator("dialog.xsrc[open] .xsrc-close"), { ms: 700, pause: 200 }); await L.sleep(600); }

const TAKES = {
  // the linked page, whole (it dissolves in over the printed page, a still), then closer: the sources beside their lines
  async linked(s) {
    await ready(s); await L.sleep(500);
    const pg = async (pad = 10) => { const b = await s.page.locator("#pageEl").boundingBox(); return [b.x - pad, b.y - pad, b.width + 2 * pad, b.height + 2 * pad]; };
    await L.record(s, PFX + "_linked", async () => {
      await L.focus(s, FULL); await L.glide(s, [1500, 860], 10); await L.sleep(3000); L.mark(s, "zoom");
      await zoomTo(s, Z, 300); await pageTo(s, 0.55, 0.3, 1400, 0.42); await L.sleep(300);
      await L.focus(s, FULL); await L.sleep(1200);
      await pageTo(s, 0.6, 0.45, 2600, 0.45); await L.sleep(2200);
    });
  },
  // the printed daf with nothing added (our marks hidden), then the same page with its links
  async print(s) {
    await ready(s); await L.sleep(500);
    const HIDE = "#pageLay,#pageMg,#pageDots,#pageXr,.pgxr,.pgmg,.pgdots{visibility:hidden!important}";
    await s.page.evaluate((css) => { const st = document.createElement("style"); st.id = "__print"; st.textContent = css; document.head.append(st); }, HIDE);
    const pg = async (pad = 10) => { const b = await s.page.locator("#pageEl").boundingBox(); return [b.x - pad, b.y - pad, b.width + 2 * pad, b.height + 2 * pad]; };
    await L.record(s, PFX + "_print", async () => {
      await L.focus(s, await pg()); await L.glide(s, [1500, 860], 10); await L.sleep(3500);
      // closer: the Ein Mishpat column and the margins
      await zoomTo(s, Z, 300); await pageTo(s, 0.2, 0.2, 1200, 0.4); await L.sleep(400);
      await L.focus(s, [300, 120, 1150, 760]); await L.sleep(3800);
      // the same page, linked
      await s.page.evaluate(() => document.getElementById("__print").remove()); L.mark(s, "reveal");
      await L.sleep(1200); await pageTo(s, 0.55, 0.35, 2600, 0.45); await L.sleep(2500);
    });
  },
  // the daf we know: the whole page, then closer, the sources beside their lines
  async page(s) {
    await ready(s);
    await L.record(s, PFX + "_page", async () => {
      await L.focus(s, FULL); await L.glide(s, [760, 500], 1200); await L.sleep(2500);
      await zoomTo(s, Z); await L.sleep(400);
      await pageTo(s, 0.5, 0.12, 900, 0.3); await L.sleep(600);
      await L.focus(s, [300, 120, 1150, 760]); await L.sleep(600);
      await pageTo(s, 0.62, 0.45, 5000, 0.5); await L.sleep(1500);
    });
  },
  // Ein Mishpat: the Rambam and Shulchan Arukh beside a line, opened in place, with the English
  async ein(s) {
    await ready(s); await zoomTo(s, Z, 50); await pageTo(s, 0.6, 0.15, 10, 0.3); await L.sleep(800);
    await L.record(s, PFX + "_ein", async () => {
      await L.focus(s, FULL); await L.sleep(800);
      const a = await marginLink(s, "Mishneh Torah, Plaintiff and Defendant 9:7");
      await L.glide(s, a, 900); await L.sleep(900);
      await L.click(s, a, { ms: 300, pause: 200 });
      await dialogHold(s, 4200);
      await L.glide(s, s.page.locator("dialog.xsrc[open] .xsrc-body"), 700);
      for (let i = 0; i < 12; i++) { await s.page.mouse.wheel(0, 30); await L.sleep(70); }
      await L.sleep(1800);
      // (2026-12-04) the Shulchan Arukh window is no longer opened: the Rambam alone makes the point
    });
  },
  // Torah Or: a verse the Gemara quotes, opened in its chapter (Bava Metzia 2a)
  async verse(s) {
    await ready(s, "#Bava_Metzia/2", "2a"); await zoomTo(s, Z, 50); await L.sleep(600);
    await L.record(s, PFX + "_verse", async () => {
      await L.focus(s, FULL);
      const a = await marginLink(s, "Deuteronomy 22:3");
      await L.glide(s, a, 1000); await L.sleep(900);
      await L.click(s, a, { ms: 300, pause: 200 });
      await dialogHold(s, 4500);
    });
  },
  // Mesoret HaShas: a parallel in another tractate opens as its own page, the line outlined; then as text
  async shas(s) {
    await ready(s); await zoomTo(s, Z, 50); await pageTo(s, 0.6, 0.2, 10, 0.3); await LEFT_WIN(s); await L.sleep(800);
    await L.record(s, PFX + "_shas", async () => {
      await L.focus(s, FULL);
      const a = await marginLink(s, "Bava Batra 94b");
      await L.glide(s, a, 1000); await L.sleep(900);
      await L.click(s, a, { ms: 300, pause: 200 });
      await dialogHold(s, 5000);
      await toText(s, 4000);
    });
  },
  // Rashi and Tosafot's own references: a Tosafot citing Shevuot 40b, underlined on the page; the page it means, then its text
  async tosafot(s) {
    await ready(s, DAF, "3b"); await zoomTo(s, Z, 50); await LEFT_WIN(s); await L.sleep(800);
    await L.record(s, PFX + "_tosafot", async () => {
      await L.focus(s, FULL);
      if (!(await tapLink(s, "r", "Shevuot 40b", 2000))) return;
      await dialogHold(s, 5000);
      await toText(s, 4000);
    });
  },
  // the flip card: a double-click on a line of the daf lifts it off and turns it over: the Hebrew with its English;
  // then English alone, then the card goes back (2026-12-04)
  async flip(s) {
    const p = s.page, LINE = process.env.DA_FLIP || "3a.6";
    await ready(s); await zoomTo(s, Z, 50); await L.sleep(800);
    const pt = () => p.evaluate((l) => { const bs = layOf(amudShown).g[l], r = $("pageEl").getBoundingClientRect();
      const b = bs.reduce((a, x) => (x[2] > a[2] ? x : a)); const fx = b[0] + b[2] / 2, fy = b[1] + b[3] / 2;
      return { fx, fy, x: r.left + fx * r.width, y: r.top + fy * r.height }; }, LINE);
    let b = await pt(); await pageTo(s, b.fx, b.fy, 10, 0.4); await L.sleep(600);
    await L.record(s, PFX + "_flip", async () => {
      await L.focus(s, FULL); await L.sleep(900);
      b = await pt(); await L.glide(s, [b.x, b.y], 1100); await L.sleep(700);
      L.mark(s, "dblclick");
      await p.mouse.dblclick(b.x, b.y); await L.sleep(1200);
      L.mark(s, "open"); await L.focus(s, ".flipcard.open", { pad: 30 }); await L.sleep(4500);
      await L.click(s, p.locator('.flipcard.open [data-fl="en"]'), C); L.mark(s, "english"); await L.sleep(2600);
      await L.click(s, p.locator('.flipcard.open [data-fl="both"]'), { ms: 700, pause: 150 }); await L.sleep(800);
      await L.focus(s, FULL);
      await L.click(s, p.locator(".flipcard.open .fx"), C); L.mark(s, "back"); await L.sleep(1800);
    });
  },
  // a word on the page, right-clicked: its meaning and Jastrow entry; then a word of the verse the baraita quotes, in BDB (Hullin 88a)
  async words(s) {
    const p = s.page;
    await ready(s, "#Hullin/88", "88a"); await zoomTo(s, Z, 50); await L.sleep(800);
    // where a word sits on the page: its place among the line's words (found by opening the line once, off the record)
    const LINE = "88a.10";
    const place = async (word) => {
      const r = await p.locator(`#pageLay rect.g[data-l="${LINE}"]`).first().boundingBox();
      await p.mouse.click(r.x + r.width / 2, r.y + r.height / 2, { button: "right" }); await L.sleep(2500);
      const i = await p.evaluate((w) => { const strip = (t) => t.replace(/[\u0591-\u05C7]/g, "");
        return [...document.querySelectorAll("dialog.xsrc[open] .he .hw")].findIndex((x) => strip(x.textContent).includes(strip(w))); }, word);
      await closeAll(s); await L.sleep(500); return i;
    };
    const wi = await place("זבל"); console.log("  word place", wi);
    const box = (i) => p.evaluate(({ l, i }) => { const rows = (layOf(amudShown).w || {})[l]; const r = $("pageEl").getBoundingClientRect();
      for (const row of rows || []) for (let k = 2; k < row.length; k += 3) if (row[k + 2] === i) {
        const fx = (row[k] + row[k + 1] / 2) / 1e4, fy = (row[0] + row[1] / 2) / 1e4; return { fx, fy, x: r.left + fx * r.width, y: r.top + fy * r.height }; }
      return null; }, { l: LINE, i });
    await L.record(s, PFX + "_words", async () => {
      await L.focus(s, FULL);
      let b = await box(wi); if (!b) throw new Error("no word box");
      await pageTo(s, b.fx, b.fy, 1100, 0.45); await L.sleep(300); b = await box(wi);
      await L.focus(s, [b.x - 360, b.y - 200, 720, 400]);
      await L.glide(s, [b.x, b.y], 1000); await L.sleep(900);
      L.mark(s, "rclick");
      await p.mouse.down({ button: "right" }); await L.sleep(60); await p.mouse.up({ button: "right" });
      await L.sleep(1000); L.mark(s, "jastrow"); await L.focus(s, "dialog.xsrc[open]", { pad: 20 }); await L.sleep(4200);
      // a word from the verse the baraita quotes: its BDB entry, at that verse
      L.mark(s, "verse");
      await closeAll(s); await L.focus(s, FULL); await L.sleep(500);
      // the verse's own word, earlier on the same line (״וכסהו״, word 2): right-clicked on the page, BDB opens at that verse
      b = await box(2); if (!b) throw new Error("no verse word box");
      await L.focus(s, [b.x - 360, b.y - 200, 720, 400]);
      await L.glide(s, [b.x, b.y], 900); await L.sleep(700);
      await p.mouse.down({ button: "right" }); await L.sleep(60); await p.mouse.up({ button: "right" });
      await L.sleep(1000); await L.focus(s, "dialog.xsrc[open]", { pad: 20 });
      L.mark(s, "bdb"); await L.sleep(4500);
    });
  },
  // a sage, a term and a coin, linked on the printed page
  async links(s) {
    await ready(s); await zoomTo(s, Z, 50); await L.sleep(800);
    await L.record(s, PFX + "_links", async () => {
      await L.focus(s, FULL);
      if (await tapLink(s, "s", null)) { await L.sleep(900); await L.focus(s, "#swin", { pad: 20 }); await L.sleep(2600);
        const rel = s.page.locator("#swin .relbtn[data-rel]").first();
        if (await rel.count()) { await L.click(s, rel, C); await L.sleep(800); await L.focus(s, ".sgx", { pad: 10 }); await L.sleep(3000); } }
      await closeAll(s); await L.focus(s, FULL); await L.sleep(500);
      // terms: two of them, each held long enough to read, the window's entry scrolled slowly
      const terms = await s.page.evaluate(() => [...new Set(PLK.filter((x) => x.k === "t").sort((a, b) => a.y - b.y).map((x) => String(x.v)))]);
      console.log("  terms on the page:", terms.join(" | "));
      const T2 = process.env.DA_T2 ? process.env.DA_T2.split("|") : terms.slice(0, 2);
      for (const [i, tv] of T2.entries()) {
        if (await tapLink(s, "t", tv, i ? 700 : 1200)) {
          await L.sleep(900); L.mark(s, `term${i + 1}`); await L.focus(s, "#gwin", { pad: 20 }); await L.sleep(3200);
          await s.page.evaluate(async () => { const g = $("gwin"); const sc = [...g.querySelectorAll("*")].find((e) => e.scrollHeight > e.clientHeight + 20 && /auto|scroll/.test(getComputedStyle(e).overflowY));
            if (!sc) return; const y0 = sc.scrollTop, dy = Math.min(260, sc.scrollHeight - sc.clientHeight - y0), t0 = performance.now();
            await new Promise((r) => { const f = (n) => { const t = Math.min(1, (n - t0) / 2200); sc.scrollTop = y0 + dy * t; t < 1 ? requestAnimationFrame(f) : r(); }; requestAnimationFrame(f); }); });
          await L.sleep(i ? 3000 : 3400);
        }
        await closeAll(s); await L.focus(s, FULL); await L.sleep(500);
      }
      await L.focus(s, FULL);
      if (await tapLink(s, "m", "maneh", 1200, false)) { await L.sleep(4300); }
    });
  },
  // the study tools as windows: the outline, briefly
  async outline(s) {
    await ready(s); await zoomTo(s, 1.5, 50); await L.sleep(600);
    await L.record(s, PFX + "_outline", async () => {
      await L.focus(s, FULL); await L.sleep(600);
      await L.glide(s, s.page.locator("#frail"), 900); await L.sleep(800);
      await L.click(s, s.page.locator('#frail [data-fw="outline"]'), C); await L.sleep(1500);
      const w = s.page.locator(".fwin.fw-outline");
      await L.glide(s, w, 800);
      for (let i = 0; i < 16; i++) { await s.page.mouse.wheel(0, 40); await L.sleep(80); }
      await L.sleep(2200);
    });
  },
  // the Visuals window at half the screen: a chart, an illustration, then a sugya diagram clicked down its columns
  async visuals(s) {
    await ready(s); await L.sleep(600);
    await s.page.evaluate(() => { prefs.fwKinds = { charts: true, ills: false, diagrams: false }; prefs.fw = {}; savePrefs(); });
    await zoomTo(s, 3.2, 50);
    const W = ".fwin.fw-visuals", kind = (k) => s.page.locator(`${W} .toolrow [data-vk="${k}"]`);
    // the Gemara column in the right half of the screen, beside the window
    let cx = 0.74;   // where the Gemara column sits across the page pane (the middle once the window is docked)
    const keepRight = (ms = 600) => pageTo(s, 0.5, null, ms, null, cx);
    // an element of the window, scrolled to `frac` of the way down the window (above the captions)
    const place = (loc, frac = 0.3) => loc.evaluate((el, frac) => { const sc = el.closest(".fwb") || el.parentElement;
      let p = el; while (p && p !== document.body) { if (p.scrollHeight > p.clientHeight + 4 && getComputedStyle(p).overflowY !== "visible") break; p = p.parentElement; }
      const box = p.getBoundingClientRect(), r = el.getBoundingClientRect(); p.scrollTop += r.top - (box.top + box.height * frac); }, frac);
    await L.record(s, PFX + "_visuals", async () => {
      await L.focus(s, FULL); await keepRight(10); await L.sleep(600);
      await L.click(s, s.page.locator('#frail [data-fw="visuals"]'), C); await L.sleep(2200);   // a window over the daf
      await L.click(s, s.page.locator(`${W} .fwh button[data-d="left"]`), C);                    // docked beside it, at half the screen
      await s.page.evaluate(() => { FW.visuals._dw = 780; fwLayoutDocks(); }); L.mark(s, "docked"); await L.sleep(900);
      cx = 0.5; await keepRight(800); await L.sleep(1400);
      // the chart
      const ch = s.page.locator(`${W} .ado-chartw`).first();
      await place(ch, 0.04); await L.sleep(900);
      const b = await ch.boundingBox();
      await L.glide(s, [b.x + 80, b.y + 90], 900); await L.sleep(800);
      await L.glide(s, [b.x + b.width - 60, b.y + 90], 1800); await L.sleep(800);
      await L.glide(s, [b.x + b.width - 60, Math.min(b.y + b.height * 0.6, 640)], 1500); await L.sleep(1400);
      // the illustration
      await L.click(s, kind("charts"), C); await L.click(s, kind("ills"), C); await L.sleep(1500);
      const il = s.page.locator(`${W} .ado-ill`).first();
      await place(il, 0.04); await L.sleep(1500);
      await L.glide(s, il, 900); await L.sleep(2600);
      // the diagram: R. Yosi's column, then the Rabbis', each box lighting its line on the daf in its own color
      await L.click(s, kind("ills"), C); await L.click(s, kind("diagrams"), C); await L.sleep(1500);
      const dg = s.page.locator(`${W} .ado-diagram`).first();
      await place(dg, 0.02); await L.sleep(3000);
      for (const sel of ['.ado-dk-position[data-line="3a.6"]', '.ado-dk-challenge[data-line="3a.6"]', '.ado-dk-defense[data-line="3a.7"]',
                         '.ado-dk-position[data-line="3a.4"]', '.ado-dk-challenge[data-line="3a.4"]', '.ado-dk-defense[data-line="3a.5"]']) {
        const bx = dg.locator(sel).first(); if (!(await bx.count())) { console.log("  no box", sel); continue; }
        // R. Yosi's column at a reading pace; the Rabbis' column quick, click-click-click, the highlight stepping down the daf
        const quick = /3a\.[45]"/.test(sel);
        await place(bx, 0.32); await L.sleep(quick ? 100 : 300);
        await L.click(s, bx, quick ? { ms: 450, pause: 80 } : { ms: 800, pause: 200 }); await L.sleep(quick ? 250 : 500);
        await keepRight(quick ? 300 : 500); await L.sleep(quick ? 450 : 1900);
      }
      await L.sleep(1200);
    });
  },
  // two sugya diagrams: the simple contest (3a), R. Yosi's column; a smooth scroll down to the search diagram (3b),
  // its question, then the first answer's column of challenges and defenses, quickly
  async dgtwo(s) {
    await ready(s); await L.sleep(600);
    await s.page.evaluate(() => { prefs.fwKinds = { charts: false, ills: false, diagrams: true }; prefs.fw = {}; savePrefs(); });
    await zoomTo(s, 3.2, 50);
    const W = ".fwin.fw-visuals";
    let cx = 0.74;
    const keepRight = (ms = 600) => pageTo(s, 0.5, null, ms, null, cx);
    // the window's scroller, moved so an element sits `frac` of the way down it, over `ms` (0: at once)
    const place = (loc, frac = 0.3, ms = 0) => loc.evaluate(async (el, { frac, ms }) => {
      let p = el; while (p && p !== document.body) { if (p.scrollHeight > p.clientHeight + 4 && getComputedStyle(p).overflowY !== "visible") break; p = p.parentElement; }
      const box = p.getBoundingClientRect(), r = el.getBoundingClientRect(), y0 = p.scrollTop, dy = r.top - (box.top + box.height * frac);
      if (!ms) { p.scrollTop = y0 + dy; return; }
      const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2), t0 = performance.now();
      await new Promise((res) => { const f = (now) => { const t = Math.min(1, (now - t0) / ms); p.scrollTop = y0 + dy * ease(t); t < 1 ? requestAnimationFrame(f) : res(); }; requestAnimationFrame(f); });
    }, { frac, ms });
    // set up before recording: the Visuals window docked at the left, half the screen
    await s.page.locator('#frail [data-fw="visuals"]').click(); await L.sleep(1200);
    await s.page.locator(`${W} .fwh button[data-d="left"]`).click();
    await s.page.evaluate(() => { FW.visuals._dw = 780; fwLayoutDocks(); }); await L.sleep(800);
    cx = 0.5; await keepRight(10);
    const d1 = s.page.locator(`${W} .ado-diagram`).nth(0), d2 = s.page.locator(`${W} .ado-diagram`).nth(1);
    await place(d1, 0.02); await L.sleep(1500);
    const tap = async (dg, sel, quick) => {
      const bx = dg.locator(sel).first(); if (!(await bx.count())) { console.log("  no box", sel); return; }
      await place(bx, 0.34, quick ? 250 : 500); await L.sleep(quick ? 80 : 250);
      await L.click(s, bx, quick ? { ms: 450, pause: 80 } : { ms: 800, pause: 200 }); await L.sleep(quick ? 250 : 500);
      await keepRight(quick ? 300 : 500); await L.sleep(quick ? 650 : 1900);
    };
    await L.record(s, PFX + "_dgtwo", async () => {
      await L.focus(s, FULL); await L.sleep(2600); L.mark(s, "d1");
      await tap(d1, '.ado-dk-position[data-line="3a.6"]', false); L.mark(s, "yosi");
      await tap(d1, '.ado-dk-challenge[data-line="3a.6"]', false); L.mark(s, "challenge");
      // down to the second diagram, visibly scrolling past what lies between
      L.mark(s, "scroll"); await place(d2, 0.02, 2200); L.mark(s, "d2"); await L.sleep(2600);
      await tap(d2, '.ado-dk-question[data-line="3b.3"]', false); L.mark(s, "question");
      for (const [k, l] of [["answer", "3b.3"], ["challenge", "3b.4"], ["defense", "3b.5"], ["challenge", "3b.6"], ["defense", "3b.7"], ["challenge", "3b.12"]])
        await tap(d2, `.ado-dk-${k}[data-line="${l}"]`, true);
      L.mark(s, "column"); await L.sleep(1500);
    });
  },
  // (2026-12-07) Color the sugya: the first diagram in the Visuals window; a box marks just its words, then the
  // button colors every step on the daf, and the page pans down the colored lines
  async dgcolor(s) {
    await ready(s); await L.sleep(600);
    await s.page.evaluate(() => { prefs.fwKinds = { charts: false, ills: false, diagrams: true }; prefs.fw = {}; savePrefs(); });
    await zoomTo(s, 3.2, 50);
    const W = ".fwin.fw-visuals";
    await s.page.locator('#frail [data-fw="visuals"]').click(); await L.sleep(1200);
    await s.page.locator(`${W} .fwh button[data-d="left"]`).click();
    await s.page.evaluate(() => { FW.visuals._dw = 780; fwLayoutDocks(); }); await L.sleep(800);
    const d1 = s.page.locator(`${W} .ado-diagram`).nth(0);
    await d1.evaluate((el) => { let p = el; while (p && p !== document.body) { if (p.scrollHeight > p.clientHeight + 4 && getComputedStyle(p).overflowY !== "visible") break; p = p.parentElement; }
      p.scrollTop += el.getBoundingClientRect().top - p.getBoundingClientRect().top - 10; });
    // the first box's words in view on the page
    const b = d1.locator('.ado-dk-challenge[data-line="3a.6"]').first();
    await b.click(); await L.sleep(1500); await s.page.evaluate(() => { dgMark(null); markDiagramLine(null); }); await L.sleep(500);
    await L.record(s, PFX + "_dgcolor", async () => {
      await L.focus(s, FULL); await L.sleep(1800); L.mark(s, "start");
      const mid = () => pageTo(s, 0.53, null, 700, null, 0.5);   // the Gemara column in the middle of the view
      await L.click(s, b, { ms: 900, pause: 200 }); L.mark(s, "box"); await L.sleep(500); await mid(); await L.sleep(2200);
      await L.click(s, d1.locator('.ado-dk-defense[data-line="3a.7"]').first(), { ms: 900, pause: 200 }); L.mark(s, "box2"); await L.sleep(500); await mid(); await L.sleep(2200);
      await L.click(s, d1.locator(".ado-dall"), { ms: 1000, pause: 250 }); L.mark(s, "color"); await L.sleep(3500);
      const r = await s.page.evaluate(() => { const ws = [...document.querySelectorAll("#pageLay .dallw")].map((e) => +e.getAttribute("y")); return ws.length ? [Math.min(...ws), Math.max(...ws)] : null; });
      if (r) { await pageTo(s, 0.53, r[0] + 0.05, 1600, 0.35, 0.5); await L.sleep(1500); await pageTo(s, 0.53, r[1], 3500, 0.65, 0.5); }
      L.mark(s, "pan"); await L.sleep(2500); L.mark(s, "end");
    });
  },
  // (2026-12-07) the games from inside the visuals: "Build it" on the first sugya diagram, then "Fill it in" on the chart
  async play(s) {
    const p = s.page, W = ".fwin.fw-visuals";
    await ready(s); await L.sleep(600);
    await p.evaluate(() => { prefs.fwKinds = { charts: true, ills: false, diagrams: false }; prefs.fw = {}; savePrefs(); });
    await zoomTo(s, 3.2, 50);
    await p.evaluate(() => document.querySelector('#frail [data-fw="visuals"]').click()); await L.sleep(1200);
    await p.locator(`${W} .fwh button[data-d="left"]`).click({ force: true });
    await p.evaluate(() => { FW.visuals._dw = 780; fwLayoutDocks(); }); await L.sleep(800);
    await pageTo(s, 0.5, null, 10, null, 0.5);
    const kind = (k) => p.locator(`${W} .toolrow [data-vk="${k}"]`);
    const top = (loc) => loc.evaluate((el) => { let q = el; while (q && q !== document.body) { if (q.scrollHeight > q.clientHeight + 4 && getComputedStyle(q).overflowY !== "visible") break; q = q.parentElement; }
      q.scrollTop += el.getBoundingClientRect().top - q.getBoundingClientRect().top - 10; });
    // off the record: the build plan for the first diagram (which box each of the first pieces goes in)
    await kind("charts").click({ force: true }); await kind("diagrams").click({ force: true }); await L.sleep(1200);
    await p.locator(`${W} .ado-diagram`).first().locator(".ado-play[data-play]").click({ force: true }); await L.sleep(2200);
    const plan = [];
    const nP = await p.locator("#pgames .adg-piece").count();
    for (let i = 0; i < Math.min(nP, 8) && plan.length < 2; i++) {
      const r = await p.locator("#pgames .adg-piece").nth(i).getAttribute("data-r"); if (r == null) continue;
      const nS = await p.locator("#pgames .adg-dslot").count();
      for (let k = 0; k < nS; k++) {
        const before = await p.locator("#pgames .adg-prog").textContent();
        const card = p.locator(`#pgames .adg-piece[data-r="${r}"]`).first(); if (!(await card.count())) break;
        await card.click({ force: true }); await L.sleep(120); await p.locator("#pgames .adg-dslot").nth(k).click({ force: true }); await L.sleep(800);
        if ((await p.locator("#pgames .adg-prog").textContent()) !== before) { plan.push({ r, k }); break; }
      }
    }
    console.log("  plan", JSON.stringify(plan));
    await p.locator("#pwinClose").click({ force: true }); await L.sleep(600);
    const dg = p.locator(`${W} .ado-diagram`).first(); await top(dg); await L.sleep(800);
    const drag = async (from, to) => { await L.glide(s, from, 900); await L.sleep(250); await p.mouse.down(); await L.sleep(150); await L.glide(s, to, 1300); await L.sleep(150); await p.mouse.up(); await L.sleep(900); };
    // (2026-12-07, author) Build it first, since the diagrams are already in view; each box scrolled near the top of its
    // pane, so the piece dropped into it stays clear of the video's caption
    const high = (loc, off) => loc.evaluate((el, off) => { let q = el.parentElement; while (q && q !== document.body) { if (q.scrollHeight > q.clientHeight + 4 && getComputedStyle(q).overflowY !== "visible") break; q = q.parentElement; }
      q.scrollTop += el.getBoundingClientRect().top - q.getBoundingClientRect().top - off; }, off);
    await L.record(s, PFX + "_play", async () => {
      await L.focus(s, FULL); await L.sleep(1500);
      await L.click(s, dg.locator(".ado-play[data-play]"), C); L.mark(s, "build"); await L.sleep(1800);
      await L.focus(s, "#pwin", { pad: 10 }); await L.sleep(1500);
      for (const x of plan) {
        const card = p.locator(`#pgames .adg-piece[data-r="${x.r}"]`).first();
        await high(card, 60); await L.sleep(500);
        const slot = p.locator("#pgames .adg-dslot").nth(x.k);
        await high(slot, 40); await L.sleep(400);
        await drag(card, slot); L.mark(s, "placed"); await L.sleep(1000);
      }
      await L.sleep(1000);
      await L.click(s, p.locator("#pwinClose"), C); await L.focus(s, FULL); await L.sleep(500);
      await L.click(s, kind("diagrams"), C); await L.click(s, kind("charts"), C); await L.sleep(1300);
      const ch = p.locator(`${W} .ado-chartw`).first(); await top(ch); await L.sleep(1200);
      await L.click(s, ch.locator(".ado-play[data-play]"), C); L.mark(s, "fill"); await L.sleep(1800);
      await L.focus(s, "#pwin", { pad: 10 }); await L.sleep(800);
      const cp = await p.evaluate(() => {
        const strip = (t) => String(t).replace(/\*+/g, "").replace(/\s+/g, " ").trim();
        const cap = document.querySelector("#pgames .adg-cap").textContent.trim();
        const all = []; (function walk(ns) { (ns || []).forEach((n) => { (n.charts || (n.chart ? [n.chart] : [])).forEach((c) => all.push(c)); walk(n.children || n.sections); }); })(D.outline.sections);
        const c = all.find((x) => cap.includes(strip(x.title || x.caption || "").slice(0, 25))) || all[0];
        const cards = [...document.querySelectorAll("#pgames .adg-card")], used = new Set();
        return [...document.querySelectorAll("#pgames .slot")].map((sl) => {
          const want = strip(c.rows[+sl.dataset.r][+sl.dataset.c]);
          const k = cards.find((x) => !used.has(x) && (strip(x.textContent) === want || strip(x.textContent).startsWith(want.slice(0, 18))));
          if (k) used.add(k); return { r: sl.dataset.r, c: sl.dataset.c, i: k ? k.dataset.i : null };
        }).filter((x) => x.i != null);
      });
      for (const x of cp.slice(0, 2)) await drag(p.locator(`#pgames .adg-card[data-i="${x.i}"]`), p.locator(`#pgames .slot[data-r="${x.r}"][data-c="${x.c}"]`));
      await L.sleep(1000);
      await L.sleep(1600); L.mark(s, "end");
    });
  },
};

const want = process.argv.slice(2);
for (const [k, fn] of Object.entries(TAKES)) {
  if (want.length && !want.includes(k)) continue;
  const s = await open();
  console.log(k);
  try { await fn(s); await L.still(s, `${PFX}_${k}_end`); } catch (e) { console.log("  FAILED:", e.message.split("\n").slice(0,6).join(" | ")); await L.still(s, `${PFX}_${k}_fail`); } finally { await s.browser.close(); }
}
