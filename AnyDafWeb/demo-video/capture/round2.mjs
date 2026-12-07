// Round 2 takes (December 2026): one calm take per feature, following SHOTLIST.md. Clips are R_<name>.mp4,
// each with <clip>.marks.json and <clip>.cam.json, as in beats.mjs.
//   node capture/round2.mjs                 all takes
//   node capture/round2.mjs diagrams links  just these
import * as L from "./lib.mjs";

const DAF = "#Bava_Metzia/3/Example";
const head = (id) => `#outline .ado-node[data-id="${id}"] > .ado-head`;
const fold = (id) => `${head(id)} .ado-fold`;
const node = (id) => `#outline .ado-node[data-id="${id}"]`;
const FULL = [0, 0, 1600, 900];
const OUT = [0, 60, 940, 840];
const C = { ms: 1000, pause: 250 };   // a calm click
const wide = (s) => L.focus(s, FULL, { fmt: "wide" });

async function settings(s, tab) {
  const p = s.page;
  if (!(await p.locator("#more").isVisible())) await L.click(s, p.locator("#moreBtn"), C);
  await L.sleep(600);
  if (tab) { await L.click(s, p.locator(`#stabs [data-st="${tab}"]`), C); await L.sleep(700); }
}
async function closeSettings(s) { await L.click(s, s.page.locator("#moreClose"), { ms: 700 }); await L.sleep(600); }
async function drag(s, from, to) {
  await L.glide(s, from, 900); await L.sleep(250);
  await s.page.mouse.down(); await L.sleep(150);
  await L.glide(s, to, 1300); await L.sleep(150);
  await s.page.mouse.up(); await L.sleep(900);
}
// the n-th sugya diagram, its section opened and scrolled into the outline
async function showDiagram(s, n, frac = 0.06) {
  const p = s.page;
  const id = await p.evaluate((n) => { const d = [...document.querySelectorAll("#outline .ado-diagram")][n]; let x = d.closest(".ado-node");
    const ids = []; while (x) { ids.unshift(x.dataset.id); x = x.parentElement.closest(".ado-node"); } ids.forEach((i) => view.open(i)); return ids.at(-1); }, n);
  await L.sleep(400);
  const sel = `${node(id)} .ado-diagram`;
  await L.scrollToEl(s, "#outPane", sel, frac, 1400);
  return p.locator(sel).first();
}

const TAKES = {
  // 1. The daf alone, then the outline beside it; the summary; open the sections and scroll
  async opening(s) {
    const p = s.page;
    await p.evaluate(() => { setView("text"); setPane("page"); }); await L.sleep(1500);
    await p.evaluate(() => Object.keys(FW).forEach((k) => fwClose(k))); await L.sleep(1500);
    await L.record(s, "R_opening", async () => {
      await wide(s); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(2500);
      await settings(s, "layout");
      await L.click(s, p.locator('#showSeg button[data-s="both"]'), C);
      await L.sleep(500); await closeSettings(s);
      await L.focus(s, OUT, { fmt: "wide" }); await L.focus(s, "#outHead", { pad: 30, fmt: "tall" });
      await L.sleep(3000);
      const all = p.locator("#outHead button", { hasText: "Open all" }).first();
      if (await all.count()) { await L.click(s, all, C); await L.sleep(1200); }
      await L.focus(s, "#outPane", { fmt: "tall" });
      await L.glide(s, [450, 520], 800);
      await L.scrollBy(s, "#outPane", 900, 4500); await L.sleep(1500);
      await wide(s); await L.sleep(1500);
    });
  },
  // 2. A chart: across a row, down the rulings, the key; then a heading moves the text
  async chart(s) {
    const p = s.page, ch = `${node("s2")} .ado-chartw`;
    await p.evaluate(() => view.open("s2"));
    await L.scrollToEl(s, "#outPane", ch, 0.08, 10); await L.sleep(800);
    const b = await p.locator(ch).first().boundingBox();
    await L.record(s, "R_chart", async () => {
      await L.focus(s, ch, { pad: 30 }); await L.sleep(1200);
      await L.glide(s, [b.x + 60, b.y + 90], 1000); await L.sleep(900);
      await L.glide(s, [b.x + b.width - 80, b.y + 90], 2000); await L.sleep(900);
      await L.glide(s, [b.x + b.width - 80, b.y + b.height * 0.6], 1600); await L.sleep(1000);
      await L.glide(s, [b.x + 120, b.y + b.height - 40], 1200); await L.sleep(1800);
      await L.focus(s, FULL, { fmt: "wide" });
      await L.click(s, p.locator(`${head("s2")} .ado-t`), C);
      await L.sleep(400); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(2600);
    });
  },
  // 3. An illustration of the garment case
  async illustration(s) {
    const p = s.page, ill = `${node("s3")} .ado-ill`;
    await p.evaluate(() => view.open("s3"));
    await L.scrollToEl(s, "#outPane", ill, 0.05, 10); await L.sleep(800);
    const b = await p.locator(ill).first().boundingBox();
    await L.record(s, "R_illustration", async () => {
      await L.focus(s, ill, { pad: 20 }); await L.sleep(1400);
      await L.glide(s, [b.x + b.width * 0.35, b.y + b.height * 0.35], 1200); await L.sleep(2000);
      await L.glide(s, [b.x + b.width * 0.6, b.y + b.height * 0.75], 1200); await L.sleep(2600);
    });
  },
  // 4. Sugya diagrams: the contest diagram whole, a box lit in the Gemara, another on the daf; then the search diagram
  async diagrams(s) {
    const p = s.page;
    await p.evaluate(() => { prefs.tools = {}; applyTools(); });
    const d0 = await showDiagram(s, 0); await L.sleep(800);
    const box = (n, l) => p.locator(".ado-diagram").nth(n).locator(`[data-line="${l}"]`).last();
    await L.record(s, "R_diagrams", async () => {
      await L.focus(s, d0, { pad: 20 }); await L.sleep(1500);
      const b = await d0.boundingBox();
      await L.glide(s, [b.x + b.width * 0.5, b.y + 60], 1100); await L.sleep(1200);          // the context
      await L.glide(s, [b.x + b.width * 0.25, b.y + b.height * 0.4], 1300); await L.sleep(1500);   // one position
      await L.glide(s, [b.x + b.width * 0.75, b.y + b.height * 0.4], 1500); await L.sleep(1500);   // the other
      await L.focus(s, FULL, { fmt: "wide" });
      await L.click(s, box(0, "3a.6"), C);                              // R. Yosi's position: lit in the Gemara
      await L.sleep(500); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(3000);
      await L.focus(s, d0, { pad: 20, fmt: "tall" });
      await L.click(s, p.locator('#paneSeg button[data-p="page"]'), C); await L.sleep(1800);
      await L.click(s, box(0, "3a.7"), C);                             // its defense: lit on the daf
      await L.sleep(500); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(3500);
      const d1 = await showDiagram(s, 1);
      await L.focus(s, d1, { pad: 20, fmt: "tall" }); await L.sleep(2200);
      await L.click(s, box(1, "3b.7"), C);                             // R. Meir's defense, on 3b
      await L.sleep(500); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(3500);
    });
  },
  // 4b. (2026-12-07) A box marks its own words; then Color the sugya, in the Gemara and on the daf
  async dgcolor(s) {
    const p = s.page;
    await p.evaluate(() => { prefs.tools = {}; applyTools(); setPane("text"); });
    const d0 = await showDiagram(s, 0, 0.02); await L.sleep(800);
    const box = (k, l) => d0.locator(`.ado-dk-${k}[data-line="${l}"]`).first();
    await L.record(s, "R_dgcolor", async () => {
      await wide(s); await L.sleep(1200); L.mark(s, "start");
      await L.click(s, box("challenge", "3a.6"), C); L.mark(s, "box1");          // the Rabbis' challenge: its own words lit
      await L.sleep(400); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(2800);
      await wide(s); await L.click(s, box("defense", "3a.7"), C); L.mark(s, "box2");   // and its defense, the next words
      await L.sleep(400); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(2800);
      await wide(s); await L.sleep(600);
      await L.click(s, d0.locator(".ado-dall"), C); L.mark(s, "color");            // Color the sugya
      await L.sleep(400); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(3500);
      await L.glide(s, p.locator("#gem"), 700); await L.scrollBy(s, "#textPane", 260, 2200); await L.sleep(1200);
      await wide(s);
      await L.click(s, p.locator('#paneSeg button[data-p="page"]'), C); L.mark(s, "page");   // the same colors on the printed daf
      await L.sleep(1500); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(4500);
      L.mark(s, "end");
    });
  },
  // 4c. (2026-12-07) Build the sugya: three pieces of the Gemara dragged into their boxes
  async build(s) {
    const p = s.page;
    const openGame = async () => {
      if (await p.locator("#pwin").isHidden()) { await p.locator("#refMenuBtn").click(); await L.sleep(400); await p.locator('#refMenu [data-r="games"]').click(); await L.sleep(1200); }
      await p.locator('#pgames [data-g="dg"]').click(); await L.sleep(2200);
    };
    // off the record: find which box each of the first pieces goes in (tap it, tap a box, see if the count moved)
    await openGame();
    const plan = [];
    const nP = await p.locator("#pgames .adg-piece").count();
    for (let i = 0; i < Math.min(nP, 8) && plan.length < 3; i++) {
      const r = await p.locator("#pgames .adg-piece").nth(i).getAttribute("data-r"); if (r == null) continue;
      const nS = await p.locator("#pgames .adg-dslot").count();
      for (let k = 0; k < nS; k++) {
        const before = await p.locator("#pgames .adg-prog").textContent();
        const card = p.locator(`#pgames .adg-piece[data-r="${r}"]`).first(); if (!(await card.count())) break;
        await card.click(); await L.sleep(120); await p.locator("#pgames .adg-dslot").nth(k).click(); await L.sleep(800);
        if ((await p.locator("#pgames .adg-prog").textContent()) !== before) { plan.push({ r, k }); break; }
      }
    }
    console.log("  plan", JSON.stringify(plan));
    await p.evaluate(() => { const b = [...document.querySelectorAll("#pgames button, #pgames a")].find((x) => /All games/.test(x.textContent)); b && b.click(); }); await L.sleep(800);
    await p.locator("#pwinClose").click(); await L.sleep(800);
    await L.record(s, "R_build", async () => {
      await wide(s); await L.sleep(800);
      await L.click(s, p.locator("#refMenuBtn"), C); await L.sleep(900);
      await L.click(s, p.locator('#refMenu [data-r="games"]'), C); await L.sleep(1500);
      await L.focus(s, "#pwin", { pad: 10 }); L.mark(s, "games");
      await L.click(s, p.locator('#pgames [data-g="dg"]'), C); await L.sleep(1500); L.mark(s, "board");
      await L.focus(s, "#pwin", { pad: 10 }); await L.sleep(2500);
      for (const x of plan) {
        const card = p.locator(`#pgames .adg-piece[data-r="${x.r}"]`).first();
        await card.evaluate((el) => el.scrollIntoView({ block: "center" })); await L.sleep(500);
        const slot = p.locator("#pgames .adg-dslot").nth(x.k);
        await slot.evaluate((el) => el.scrollIntoView({ block: "nearest" })); await L.sleep(400);
        await drag(s, card, slot); L.mark(s, "placed"); await L.sleep(1200);
      }
      await L.sleep(1800); L.mark(s, "end");
    });
  },
  // 4d. (2026-12-07) Print or export: what to print, what to include, the format, one visual
  async print(s) {
    const p = s.page;
    await L.record(s, "R_print", async () => {
      await wide(s); await L.focus(s, "#printBtn", { pad: 220, fmt: "tall" }); await L.sleep(800);
      await L.click(s, p.locator("#printBtn"), C); await L.sleep(1200); L.mark(s, "open");
      await L.focus(s, "#prDlg", { pad: 30 }); await L.sleep(2200);
      await L.click(s, p.locator('#prDlg [name="prWhat"][value="range"]'), C); await L.sleep(1500); L.mark(s, "range");
      await L.click(s, p.locator('#prDlg [name="prWhat"][value="daf"]'), C); await L.sleep(900);
      await L.click(s, p.locator('#prDlg [data-inc="terms"]'), C); await L.sleep(700);
      await L.click(s, p.locator('#prDlg [data-inc="gemara"]'), C); await L.sleep(1200); L.mark(s, "include");
      await L.click(s, p.locator('#prFmt [data-f="docx"]'), C); await L.sleep(1800); L.mark(s, "word");
      await L.click(s, p.locator('#prFmt [data-f="pdf"]'), C); await L.sleep(1200);
      await L.click(s, p.locator('#prDlg [name="prWhat"][value="one"]'), C); await L.sleep(1800); L.mark(s, "one");
      await L.glide(s, p.locator("#prOne"), 900); await L.sleep(1500);
      await L.click(s, p.locator('#prOneFmt [data-f="pdf"]'), C); await L.sleep(1500);
      await L.click(s, p.locator('#prDlg [name="prWhat"][value="daf"]'), C); await L.sleep(900);
      await L.click(s, p.locator('#prDlg [data-inc="gemara"]'), C); await L.sleep(500);
      await L.click(s, p.locator('#prDlg [data-inc="terms"]'), C); await L.sleep(500);
      await L.click(s, p.locator("#prGo"), C); L.mark(s, "download");
      await L.sleep(500); await L.focus(s, FULL, { fmt: "wide" }); await L.sleep(6000); L.mark(s, "end");
    });
  },
  // 5. Links in the text: turn them on; a sage in the Gemara, a coin, a term on the printed daf
  async links(s) {
    const p = s.page;
    await p.evaluate(() => view.open("s2"));
    await L.record(s, "R_links", async () => {
      await wide(s); await L.focus(s, "#more", { fmt: "tall" }); await L.sleep(800);
      await settings(s, "text");
      await L.click(s, p.locator("#textLinksTog"), C); await L.sleep(900);
      await closeSettings(s);
      // a sage's name in the Gemara English
      const sg = p.locator("#text .item .en .ado-sage").first();
      await p.evaluate(() => { const a = document.querySelector("#text .item .en .ado-sage"); a && a.closest(".item").scrollIntoView({ block: "center" }); });
      await L.sleep(800); await L.focus(s, "#gem", { fmt: "tall" });
      await L.click(s, sg, C);
      await L.sleep(700); await L.focus(s, "#swin", { pad: 20, fmt: "tall" }); await L.sleep(2200);
      const rel = p.locator("#swin .relbtn[data-rel]").first();
      if (await rel.count()) { await L.click(s, rel, C); await L.sleep(800); await L.focus(s, ".sgx", { pad: 10, fmt: "tall" }); await L.sleep(2600);
        await L.click(s, p.locator(".sgx-x").first(), { ms: 700 }); await L.sleep(500); }
      await p.evaluate(() => { document.querySelectorAll(".sgx").forEach((x) => x.remove()); $("swin").hidden = true; });
      // a coin or measure in the Gemara
      await p.evaluate(() => { const m = document.querySelector("#text .item .mu"); m && m.closest(".item").scrollIntoView({ block: "center" }); });
      await L.sleep(800); await L.focus(s, "#gem", { fmt: "tall" });
      await L.click(s, p.locator("#text .item .mu").first(), C);
      await L.sleep(700); await L.focus(s, ".mpop", { pad: 20, fmt: "tall" }); await L.sleep(3000);
      await p.keyboard.press("Escape"); await p.evaluate(() => document.querySelectorAll(".mpop").forEach((x) => x.remove())); await L.sleep(400);
      // a term underlined on the printed daf
      await L.click(s, p.locator('#paneSeg button[data-p="page"]'), C); await L.sleep(2200);
      await p.evaluate(() => { const b = PLK.find((x) => x.k === "t") || PLK[0]; if (!b) return; const pi = $("pageImg"), r = $("pageEl").getBoundingClientRect(), pr = pi.getBoundingClientRect();
        pi.scrollTop += r.top + (b.y + b.h / 2) * r.height - (pr.top + pr.height / 2); });
      await L.sleep(1500);
      const pt = await p.evaluate(() => { const b = PLK.find((x) => x.k === "t") || PLK[0]; if (!b) return null; const r = $("pageEl").getBoundingClientRect();
        return [r.left + (b.x + b.w / 2) * r.width, r.top + (b.y + b.h / 2) * r.height]; });
      await L.sleep(700); await L.focus(s, "#gem", { fmt: "tall" });
      if (pt) { await L.glide(s, pt, 1200); await L.sleep(900); await L.click(s, pt, { ms: 200, pause: 200 }); await L.sleep(900);
        await L.focus(s, "#gwin:not([hidden]), #swin:not([hidden]), .mpop", { pad: 20, fmt: "tall" }); await L.sleep(3200); }
    });
  },
  // 6a. A word on the daf: its meaning and dictionary entry (Hullin 88a, where words have saved glosses)
  async words(s) {
    const p = s.page;
    await L.load(s, "#Hullin/88");
    await p.evaluate(() => { setPane("page"); showAmud("88a"); });
    await L.sleep(3500);
    await L.record(s, "R_words", async () => {
      await wide(s); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(800);
      const r = p.locator('#pageLay rect.g[data-l="88a.10"]').first();
      await r.waitFor({ state: "attached", timeout: 15000 }); await r.scrollIntoViewIfNeeded().catch(() => {}); await L.sleep(600);
      await L.glide(s, r, 1200); await L.sleep(500);
      await p.mouse.down({ button: "right" }); await L.sleep(60); await p.mouse.up({ button: "right" });
      await L.sleep(1000); await L.focus(s, "dialog.xsrc[open]", { pad: 20 }); await L.sleep(2000);
      await L.sleep(2500);
      await L.glide(s, p.locator("dialog.xsrc[open] .xsrc-dict"), 900); await L.sleep(300);
      for (let i = 0; i < 18; i++) { await p.mouse.wheel(0, 30); await L.sleep(70); }
      await L.sleep(2500);
    });
  },
  // 6b. A line's sources: the dots, the list, a Rambam in its chapter, a Gemara with "Go to this daf"
  async sources(s) {
    const p = s.page;
    await p.evaluate(() => { xrSetMode("dots"); setPane("text"); }); await L.sleep(1500);
    await p.evaluate(() => { const t = [...document.querySelectorAll("#text .xtick")].find((x) => x.querySelector(".em") && x.querySelector(".ms")); window.__tk = t; t.closest(".item").scrollIntoView({ block: "center" }); });
    await L.sleep(1500);
    const tickXY = () => p.evaluate(() => { const t = window.__tk.getBoundingClientRect(); return [t.left + t.width / 2, t.top + t.height / 2]; });
    const tk = await tickXY();
    await L.record(s, "R_sources", async () => {
      await wide(s); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(1200);
      await L.click(s, tk, C); await L.sleep(800);
      await L.focus(s, ".xrpop:not([hidden])", { pad: 30, fmt: "tall" }); await L.sleep(2400);
      const rm = p.locator('.xrpop:not([hidden]) a[data-ref]').first();
      await L.click(s, rm, C); await L.sleep(900);
      await L.focus(s, "dialog.xsrc[open]", { pad: 20 }); await L.sleep(3200);
      await L.click(s, p.locator("dialog.xsrc[open] .xsrc-close"), { ms: 700, pause: 200 }); await L.sleep(600);
      await L.focus(s, "#gem", { fmt: "tall" });
      await L.click(s, tk, C); await L.sleep(800);
      const sh = p.locator('.xrpop:not([hidden]) a[data-ref]').filter({ hasText: /^(Bava|Shevuot|Ketubot|Gittin|Sanhedrin|Kiddushin|Yevamot) / }).first();
      await L.click(s, sh, C); await L.sleep(900);
      await L.focus(s, "dialog.xsrc[open]", { pad: 20 }); await L.sleep(2200);
      const go = p.locator("dialog.xsrc[open] button, dialog.xsrc[open] a", { hasText: "Go to this daf" }).first();
      if (await go.count()) { await L.glide(s, go, 1000); await L.sleep(2200); }
    });
  },
  // 7. Listening: the panel, play, the text follows; a click jumps; a section pill
  async listen(s) {
    const p = s.page;
    await L.record(s, "R_listen", async () => {
      await wide(s); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(900);
      await L.click(s, p.locator("#aListen"), C); await L.sleep(900);
      // a line further down: the shiur is set to start there, then plays and the text follows
      const k = await p.evaluate(() => { const it = [...document.querySelectorAll("#text .item")]; const r = $("textPane").getBoundingClientRect();
        return it.findIndex((x) => { const b = x.getBoundingClientRect(); return b.top > r.top + r.height * 0.45 && b.bottom < r.bottom - 40 && x.querySelector(".he"); }); });
      if (k >= 0) { await L.click(s, p.locator("#text .item").nth(k).locator(".he"), C); await L.sleep(1500); }
      await L.click(s, p.locator("#aPlay"), C); await L.sleep(9000);
      const pill = p.locator("#gPills button").nth(3);
      if (await pill.count()) { await L.click(s, pill, C); await L.sleep(5000); }
      await p.evaluate(() => { const a = document.querySelector("audio"); a && a.pause(); });
    });
  },
  // 8. Arranging the page: tools on/off, the visuals panel, the daf at the center with windows
  async layouts(s) {
    const p = s.page;
    const tool = (k, root = "#tools") => p.locator(`${root} [data-tool="${k}"]`);
    await L.record(s, "R_layouts", async () => {
      await wide(s); await L.focus(s, "#outPane", { fmt: "tall" }); await L.sleep(1000);
      await L.click(s, tool("outline"), C); await L.sleep(3200);                 // visuals alone
      await L.click(s, tool("ills"), C); await L.sleep(1200);
      await L.click(s, tool("diagrams"), C); await L.sleep(2400);                // charts only
      await L.click(s, tool("ills"), C); await L.sleep(500);
      await L.click(s, tool("diagrams"), C); await L.sleep(500);
      await L.click(s, tool("outline"), C); await L.sleep(1500);
      await settings(s, "layout");
      await L.click(s, p.locator("#visPanelTog"), C); await L.sleep(900);
      await closeSettings(s); await L.sleep(3200);                                // outline | visuals | text
      await settings(s, "layout");
      await L.click(s, p.locator("#visPanelTog"), C); await L.sleep(400);
      await L.click(s, p.locator('#showSeg button[data-s="text"]'), C); await L.sleep(900);
      await closeSettings(s); await L.sleep(600);
      await p.evaluate(() => Object.keys(FW).forEach((k) => fwClose(k))); await L.sleep(1400);   // the daf at the center
      await L.focus(s, "#frail", { pad: 200, fmt: "tall" });
      await L.click(s, p.locator('#frail [data-fw="study"]'), C); await L.sleep(2400);
      await L.focus(s, FULL, { fmt: "tall" });
      const h = p.locator(".fwin:not([hidden]) .fwh").first(); await h.waitFor({ timeout: 5000 });
      const hb = await h.boundingBox();
      if (hb) await drag(s, [hb.x + hb.width * 0.4, hb.y + hb.height / 2], [hb.x + hb.width * 0.4 - 380, hb.y + hb.height / 2 + 40]);
      await L.click(s, p.locator('#frail [data-fw="visuals"]'), C); await L.sleep(3200);
      await L.click(s, p.locator('#frail [data-fw="sages"]'), C); await L.sleep(3000);
    });
  },
  // 9. A quiz question, then two cards of Fill in the chart
  async quiz(s) {
    const p = s.page;
    await L.record(s, "R_quiz", async () => {
      await wide(s); await L.focus(s, "#practiceBtn", { pad: 200, fmt: "tall" }); await L.sleep(800);
      await L.click(s, p.locator("#practiceBtn"), C);
      await L.sleep(1000); await L.focus(s, "#pwin", { pad: 10 });
      await L.click(s, p.locator('#pgames [data-g="quiz"]'), C); await L.sleep(2400);
      await L.click(s, p.locator('#pgames .adg-opt[data-k="1"]'), C); await L.sleep(3200);   // a wrong answer: the reason shows
      await p.evaluate(() => { const b = [...document.querySelectorAll("#pgames button")].find((x) => /back|games|‹/i.test(x.textContent)); b && b.click(); }); await L.sleep(1000);
      await L.click(s, p.locator('#pgames [data-g="chart"]'), C); await L.sleep(1800);
      const plan = await p.evaluate(() => {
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
      for (const x of plan.slice(0, 2)) await drag(s, p.locator(`#pgames .adg-card[data-i="${x.i}"]`), p.locator(`#pgames .slot[data-r="${x.r}"][data-c="${x.c}"]`));
      await L.sleep(1800);
    });
  },
  // 9b. (2026-12-07) The games in place: "Fill it in" on a chart, "Build it" on a sugya diagram
  async play(s) {
    const p = s.page, ch = `${node("s2")} .ado-chartw`;
    const chartPlan = () => p.evaluate(() => {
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
    // off the record: which box the diagram's first pieces go in, from its own Build it button
    const dg = await showDiagram(s, 0);
    await dg.locator(".ado-play").click(); await L.sleep(2200);
    const plan = [];
    const nP = await p.locator("#pgames .adg-piece").count();
    for (let i = 0; i < Math.min(nP, 8) && plan.length < 2; i++) {
      const r = await p.locator("#pgames .adg-piece").nth(i).getAttribute("data-r"); if (r == null) continue;
      const nS = await p.locator("#pgames .adg-dslot").count();
      for (let k = 0; k < nS; k++) {
        const before = await p.locator("#pgames .adg-prog").textContent();
        const card = p.locator(`#pgames .adg-piece[data-r="${r}"]`).first(); if (!(await card.count())) break;
        await card.click(); await L.sleep(120); await p.locator("#pgames .adg-dslot").nth(k).click(); await L.sleep(800);
        if ((await p.locator("#pgames .adg-prog").textContent()) !== before) { plan.push({ r, k }); break; }
      }
    }
    console.log("  plan", JSON.stringify(plan));
    await p.locator("#pwinClose").click(); await L.sleep(800);
    await p.evaluate(() => view.open("s2"));
    await L.scrollToEl(s, "#outPane", ch, 0.08, 10); await L.sleep(800);
    await L.record(s, "R_play", async () => {
      await L.focus(s, ch, { pad: 40 }); await L.sleep(1500);
      await L.click(s, p.locator(`${ch} .ado-play`).first(), C); L.mark(s, "fill"); await L.sleep(1800);
      await L.focus(s, "#pwin", { pad: 10 }); await L.sleep(800);
      for (const x of (await chartPlan()).slice(0, 2)) await drag(s, p.locator(`#pgames .adg-card[data-i="${x.i}"]`), p.locator(`#pgames .slot[data-r="${x.r}"][data-c="${x.c}"]`));
      await L.sleep(1200);
      await L.click(s, p.locator("#pwinClose"), C); await L.sleep(600); await wide(s);
      const d = await showDiagram(s, 0); await L.sleep(600);
      await L.focus(s, `#outline .ado-diagram >> nth=0`, { pad: 30 }); await L.sleep(1200);
      await L.click(s, d.locator(".ado-play"), C); L.mark(s, "build"); await L.sleep(1800);
      await L.focus(s, "#pwin", { pad: 10 }); await L.sleep(1500);
      for (const x of plan) {
        const card = p.locator(`#pgames .adg-piece[data-r="${x.r}"]`).first();
        await card.evaluate((el) => el.scrollIntoView({ block: "center" })); await L.sleep(500);
        const slot = p.locator("#pgames .adg-dslot").nth(x.k);
        await slot.evaluate((el) => el.scrollIntoView({ block: "nearest" })); await L.sleep(400);
        await drag(s, card, slot); L.mark(s, "placed"); await L.sleep(1000);
      }
      await L.sleep(1600); L.mark(s, "end");
    });
  },
  // 10. Resources from the YCT Torah Library
  async resources(s) {
    const p = s.page;
    await L.record(s, "R_resources", async () => {
      await wide(s); await L.focus(s, "#resBtn", { pad: 200, fmt: "tall" }); await L.sleep(800);
      await L.click(s, p.locator("#resBtn"), C); await L.sleep(2500);
      await L.focus(s, "#rwin", { pad: 10 }); await L.sleep(1500);
      await L.glide(s, p.locator("#rwin"), 800);
      for (let i = 0; i < 24; i++) { await p.mouse.wheel(0, 30); await L.sleep(70); }
      await L.sleep(2500);
    });
  },
  // 11. Help: the ? menu, the guide and a Show me, then the diagrams walkthrough
  async help(s) {
    const p = s.page;
    await L.record(s, "R_help", async () => {
      await wide(s); await L.focus(s, "#helpBtn", { pad: 260, fmt: "tall" }); await L.sleep(800);
      await L.click(s, p.locator("#helpBtn"), C); await L.sleep(2600);
      await L.click(s, p.locator('#helpMenu [data-m="guide"]'), C); await L.sleep(2200);
      await L.focus(s, "#helpPanel", { fmt: "tall" }); await L.sleep(1000);
      const ch = p.locator("#helpHome a, #helpHome button", { hasText: "Sugya diagrams" }).first();
      if (await ch.count()) { await L.click(s, ch, C); await L.sleep(2400); }
      const show = p.locator("#helpPanel button:visible", { hasText: "Show me" }).first();
      if (await show.count()) { await L.click(s, show, C); await L.sleep(500); await wide(s); await L.sleep(3000); }
      await L.click(s, p.locator("#helpClose"), { ms: 800 }); await L.sleep(900);
      await L.click(s, p.locator("#helpBtn"), C); await L.sleep(1200);
      await L.click(s, p.locator('#helpMenu [data-walk="diagrams"]'), C); await L.sleep(2600);
      for (let i = 0; i < 2; i++) {
        const nx = p.locator(".tourcard button, .tour button", { hasText: /^Next/ }).first();
        if (!(await nx.count())) break;
        await L.click(s, nx, C); await L.sleep(3200);
      }
    });
  },
};

const want = process.argv.slice(2);
for (const [k, fn] of Object.entries(TAKES)) {
  if (want.length && !want.includes(k)) continue;
  const s = await L.open();
  await L.load(s, DAF);
  console.log(k);
  try { await fn(s); await L.still(s, `R_${k}_end`); } catch (e) { console.log("  FAILED:", e.message.split("\n")[0]); await L.still(s, `R_${k}_fail`); } finally { await s.browser.close(); }
}
