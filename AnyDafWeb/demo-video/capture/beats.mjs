// Calm takes: one short clip per feature ("beat"), recorded at an unhurried pace and meant to play at about 1x.
// Every edit (90 s, 60 s, 30 s...) is built from these. Each clip saves its click times (<clip>.marks.json)
// and where the camera should look (<clip>.cam.json).
//   node capture/beats.mjs                 all beats
//   node capture/beats.mjs chart quiz      just these
import * as L from "./lib.mjs";

const DAF = "#Bava_Metzia/3/Example";
const head = (id) => `#outline .ado-node[data-id="${id}"] > .ado-head`;
const fold = (id) => `${head(id)} .ado-fold`;
const node = (id) => `#outline .ado-node[data-id="${id}"]`;
const OUT = [0, 60, 940, 840];   // the outline column, roughly
const C = { ms: 1000, pause: 250 };   // a calm click

async function drag(s, from, to) {
  await L.glide(s, from, 900); await L.sleep(250);
  await s.page.mouse.down(); await L.sleep(150);
  await L.glide(s, to, 1300); await L.sleep(150);
  await s.page.mouse.up(); await L.sleep(900);
}

const BEATS = {
  // a section opens to its summary, its steps and an insight from the shiur
  async outline(s) {
    const p = s.page;
    await L.record(s, "C_outline", async () => {
      await L.focus(s, OUT); await L.sleep(1500);
      await L.focus(s, head("s1"), { pad: 60 });
      await L.click(s, p.locator(fold("s1")), C);
      await L.sleep(500); await L.focus(s, node("s1"), { pad: 20 });
      await L.sleep(2100);
      await L.glide(s, [420, 600], 1300); await L.sleep(2100);
    });
  },
  // the daf summary at the end, and a link back to its section
  async summary(s) {
    const p = s.page;
    await L.record(s, "C_summary", async () => {
      await L.focus(s, OUT); await L.sleep(1000);
      await L.click(s, p.locator("#outHead [data-sum]"), C);
      await L.sleep(1200); await L.focus(s, "#outline .ado-sum", { pad: 20 });
      await L.sleep(2400);
      const link = p.locator('.ado-sgo[data-goto="s4"]').first();
      await L.glide(s, link, 1200); await L.sleep(600);
      await L.click(s, link, { ms: 300, pause: 200 });
      await L.sleep(900); await L.focus(s, node("s4"), { pad: 20 });
      await L.sleep(2100);
    });
  },
  // a chart: the cases side by side, an icon for each ruling, and the key
  async chart(s) {
    const p = s.page, ch = `${node("s2")} .ado-chartw`;
    await p.evaluate(() => view.open("s2"));
    await L.scrollToEl(s, "#outPane", ch, 0.08, 10); await L.sleep(800);
    await L.record(s, "C_chart", async () => {
      await L.focus(s, ch, { pad: 30 }); await L.sleep(1200);
      await L.glide(s, [180, 300], 1000); await L.sleep(900);
      await L.glide(s, [520, 300], 2000); await L.sleep(900);    // across a row
      await L.glide(s, [560, 470], 1600); await L.sleep(1000);   // down the ruling column
      await L.glide(s, [200, 520], 1200); await L.sleep(1800);   // the key
    });
  },
  // an illustration: the case, then each opinion's ruling
  async illustration(s) {
    const p = s.page, ill = `${node("s3")} .ado-ill`;
    await p.evaluate(() => view.open("s3"));
    await L.scrollToEl(s, "#outPane", ill, 0.05, 10); await L.sleep(800);
    await L.record(s, "C_illustration", async () => {
      await L.focus(s, ill, { pad: 20 }); await L.sleep(1400);
      await L.glide(s, [330, 280], 1200); await L.sleep(1800);   // the case
      await L.glide(s, [400, 450], 1200); await L.sleep(2200);   // the rulings
    });
  },
  // a key term's definition, then a measure on the scale of weights and coins
  async reference(s) {
    const p = s.page, t = p.locator(`${node("s2")} .ado-term`).first();
    const mid = await p.evaluate(() => { const m = document.querySelector("#outline .mu"); const n = m && m.closest(".ado-node"); return n ? n.dataset.id : null; });
    await p.evaluate((mid) => { view.open("s2"); if (mid) view.open(mid); }, mid);
    await L.scrollToEl(s, "#outPane", head("s2"), 0.02, 10); await L.sleep(800);
    await L.record(s, "C_reference", async () => {
      await L.focus(s, t, { pad: 160 }); await L.sleep(500);
      await L.click(s, t, C);
      await L.sleep(500); await L.focus(s, "#gwin", { pad: 20 });
      await L.sleep(2100);
      await L.click(s, p.locator("#gwinClose"), { ms: 700 });
      await L.scrollToEl(s, "#outPane", "#outline .mu", 0.45, 900);
      const mu = p.locator("#outline .mu").first();
      await L.focus(s, mu, { pad: 160 });
      await L.click(s, mu, C);
      await L.sleep(600); await L.focus(s, ".mpop", { pad: 20 });
      await L.sleep(1200);
      await L.click(s, p.locator('.mpop g[data-k="sela"]').first(), C);
      await L.sleep(1900);
    });
  },
  // a key term: its definition in the glossary box, which lists all the daf's terms; then the list at the top of the outline
  async terms(s) {
    const p = s.page, t = p.locator(`${node("s2")} .ado-term`).first();
    await p.evaluate(() => { prefs.terms = true; applyTerms(); view.open("s2"); });
    await L.scrollToEl(s, "#outPane", head("s2"), 0.02, 10); await L.sleep(800);
    // 16:9 moves in on the top of the box (the term's entry); 9:16 shows the whole box
    const gwin = async () => { const b = await p.locator("#gwin").boundingBox(); if (!b) return;
      await L.focus(s, [b.x, b.y, b.width, Math.min(b.height, 340)], { pad: 20, fmt: "wide" }); await L.focus(s, "#gwin", { pad: 20, fmt: "tall" }); };
    await L.record(s, "C_terms", async () => {
      await L.focus(s, t, { pad: 160 }); await L.sleep(500);
      await L.click(s, t, C);
      await L.sleep(500); await gwin();
      await L.sleep(3600);
      // down the box: every key term on the daf
      const list = p.locator("#glist");
      await L.glide(s, list, 700); await L.sleep(200);
      for (let i = 0; i < 20; i++) { await p.mouse.wheel(0, 40); await L.sleep(60); }
      await L.sleep(1800);
      await L.click(s, p.locator("#gwinClose"), { ms: 700 });
      await L.scrollToEl(s, "#outPane", "#terms", 0.02, 900);
      await L.sleep(300); await L.focus(s, "#terms", { pad: 120 });
      await L.sleep(1200);
      const chip = p.locator("#terms [data-t]").nth(2);
      await L.glide(s, chip, 1100); await L.sleep(400);
      await L.click(s, chip, C);
      await L.sleep(500); await gwin();
      await L.sleep(2600);
    });
  },
  // a sage: his card, his teachers and students, and the diagram re-centring on one of them
  async sages(s) {
    const p = s.page, sg = p.locator(`${node("s2")} .ado-sage`).first();
    await p.evaluate(() => view.open("s2"));
    await L.scrollToEl(s, "#outPane", head("s2"), 0.02, 10); await L.sleep(800);
    await L.record(s, "C_sages", async () => {
      await L.focus(s, sg, { pad: 160 }); await L.sleep(900);
      await L.click(s, sg, C);
      await L.sleep(700); await L.focus(s, "#swin", { pad: 20 });
      await L.sleep(1900);
      await L.click(s, p.locator('.relbtn[data-rel="rabbi-yose-b-chalafta"]'), C);
      await L.sleep(800); await L.focus(s, ".sgx", { pad: 10 });
      await L.sleep(1900);
      await L.click(s, p.locator('.sgx-n[data-go="rabbi-akiva"]').first(), C);
      await L.sleep(2900);
    });
  },
  // a quiz question, its reason, and its place on the daf
  async quiz(s) {
    const p = s.page;
    await L.record(s, "C_quiz", async () => {
      await L.focus(s, [0, 0, 1600, 900], { fmt: "wide" }); await L.focus(s, "#practiceBtn", { pad: 200, fmt: "tall" }); await L.sleep(800);
      await L.click(s, p.locator("#practiceBtn"), C);
      await L.sleep(1000); await L.focus(s, "#pwin", { pad: 10 });
      await L.click(s, p.locator('#pgames [data-g="quiz"]'), C);
      await L.sleep(2100);
      await L.click(s, p.locator('#pgames .adg-opt[data-k="0"]'), C);
      await L.sleep(2700);
      const b = p.locator("#pgames .adg-after [data-daf]");
      await L.click(s, b, C);
      await L.sleep(900); await L.focus(s, [0, 0, 1600, 900], { fmt: "wide" });
      await L.sleep(400); await L.focus(s, "#gem", { fmt: "tall" });
      await L.sleep(2400);
    });
  },
  // fill in the chart: drag a few cards into place
  async fillchart(s) {
    const p = s.page;
    await p.locator("#practiceBtn").click(); await L.sleep(800);
    await p.locator('#pgames [data-g="chart"]').click(); await L.sleep(1500);
    const plan = await p.evaluate(() => {
      const strip = (t) => String(t).replace(/\*+/g, "").replace(/\s+/g, " ").trim();
      const cap = document.querySelector("#pgames .adg-cap").textContent.trim();
      const all = []; (function walk(ns) { (ns || []).forEach((n) => { (n.charts || (n.chart ? [n.chart] : [])).forEach((c) => all.push(c)); walk(n.children || n.sections); }); })(D.outline.sections);
      const c = all.find((x) => cap.startsWith(strip(x.caption).slice(0, 30))) || all[0];
      const cards = [...document.querySelectorAll("#pgames .adg-card")], used = new Set();
      return [...document.querySelectorAll("#pgames .slot")].map((sl) => {
        const want = strip(c.rows[+sl.dataset.r][+sl.dataset.c]);
        const k = cards.find((x) => !used.has(x) && (strip(x.textContent) === want || strip(x.textContent).startsWith(want.slice(0, 18))));
        if (k) used.add(k);
        return { r: sl.dataset.r, c: sl.dataset.c, i: k ? k.dataset.i : null };
      }).filter((x) => x.i != null);
    });
    await L.record(s, "C_fillchart", async () => {
      await L.focus(s, "#pwin", { pad: 10 }); await L.sleep(1500);
      for (const x of plan.slice(0, 2)) await drag(s, p.locator(`#pgames .adg-card[data-i="${x.i}"]`), p.locator(`#pgames .slot[data-r="${x.r}"][data-c="${x.c}"]`));
      await L.sleep(1600);
    });
  },
  // tap a section: the Gemara moves to it; then Hebrew, English or both
  async textsync(s) {
    const p = s.page;
    await L.record(s, "C_textsync", async () => {
      await L.focus(s, [0, 0, 1600, 900], { fmt: "wide" }); await L.focus(s, head("s2"), { pad: 120, fmt: "tall" }); await L.sleep(900);
      await L.click(s, p.locator(`${head("s2")} .ado-t`), C);
      await L.sleep(500); await L.focus(s, "#gem", { fmt: "tall" });
      await L.sleep(1800);
      await L.click(s, p.locator('#langSeg button[data-l="he"]'), C); await L.sleep(1600);
      await L.click(s, p.locator('#langSeg button[data-l="both"]'), C); await L.sleep(1900);
    });
  },
  // tap a line of Gemara: the outline moves to it
  async linesync(s) {
    const p = s.page;
    const gem = await p.evaluate(() => { const s = secs.find((x) => x.id === "s15"); return D.items.map((it) => it.l).filter((l) => D.order[l] >= s.a && D.order[l] <= s.b)[1]; });
    await L.record(s, "C_linesync", async () => {
      const item = p.locator(`#text .item:has(.lab:text-is("${gem}"))`);
      await L.focus(s, [0, 0, 1600, 900], { fmt: "wide" }); await L.focus(s, item, { pad: 40, fmt: "tall" }); await L.sleep(900);
      await L.click(s, item.locator(".he"), C);
      await L.sleep(900); await L.focus(s, head(await p.evaluate(() => current)), { pad: 200, fmt: "tall" });
      await L.sleep(2200);
    });
  },
  // the daf page: tap a line and the outline follows; the Rambam in the margin opens in place
  async dafpage(s) {
    const p = s.page;
    await p.locator('#paneSeg button[data-p="page"]').click(); await L.sleep(2500);
    const tap = await p.evaluate(() => {
      const L = layOf(amudShown), cur = secs.find((x) => x.id === current);
      const ls = Object.keys(L.g).filter((l) => { const o = D.order[l]; return o != null && !(o >= cur.a && o <= cur.b); });
      return ls.map((l) => [l, Math.abs(L.g[l][0][1] - 0.4)]).sort((a, b) => a[1] - b[1])[0][0];
    });
    await L.record(s, "C_dafpage", async () => {
      const r = p.locator(`#pageLay rect.g[data-l="${tap}"]`).first();
      await L.focus(s, [0, 0, 1600, 900], { fmt: "wide" }); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(1000);
      await L.click(s, r, C);
      await L.sleep(900); await L.focus(s, head(await p.evaluate(() => current)), { pad: 200, fmt: "tall" });
      await L.sleep(1900);
      const rm = p.locator("#pageImg a[data-ref^='Mishneh Torah']").first();
      await L.focus(s, "#gem", { fmt: "tall" });
      await L.click(s, rm, C);
      await L.sleep(700); await L.focus(s, "dialog.xsrc[open]", { pad: 20 });
      await L.sleep(2400);
    });
  },
  // the sources in the Gemara's margin (Hullin 88a.10): the verse, a Shas source, the Rambam
  async xrefs(s) {
    const p = s.page;
    await L.load(s, "#Hullin/88");
    await p.evaluate(() => { xrSetMode("margin"); setPane("text"); });
    await L.sleep(1800);
    await p.evaluate(() => [...document.querySelectorAll("#text .item")].find((x) => x.querySelector(".lab")?.textContent.trim() === "88a.10").scrollIntoView({ block: "center" }));
    await L.sleep(1200);
    const item = p.locator('#text .item:has(.lab:text-is("88a.10"))');
    const open = async (ref) => {
      await L.click(s, item.locator(`.xmg a[data-ref="${ref}"]`), C);
      await L.sleep(800); await L.focus(s, "dialog.xsrc[open]", { pad: 20 });
      await L.sleep(2400);
      await L.click(s, p.locator("dialog.xsrc[open] .xsrc-close"), { ms: 700, pause: 200 });
      await L.sleep(400); await L.focus(s, item, { pad: 30 }); await L.sleep(500);
    };
    await L.record(s, "C_xrefs", async () => {
      await L.focus(s, item, { pad: 30 }); await L.sleep(1500);
      await open("Leviticus 17:13");
      await open("Sifra, Acharei Mot, Chapter 11 11");
      await open("Mishneh Torah, Ritual Slaughter 14:11");
    });
  },
  // term match, the memory game: a miss, then two pairs
  async memory(s) {
    const p = s.page;
    await p.locator("#practiceBtn").click(); await L.sleep(800);
    await p.locator('#pgames [data-g="match"]').click(); await L.sleep(1500);
    // which sense card belongs to which term card (from the daf's key terms)
    const pairs = await p.evaluate(() => {
      const n = (t) => String(t).replace(/\*+/g, "").replace(/\s+/g, " ").trim();
      const cs = [...document.querySelectorAll("#pgames .adg-flip")];
      const sense = (t) => n(t.sense || String(t.definition).split(/(?<=[.!?])\s/)[0]);
      return cs.filter((c) => c.classList.contains("term")).map((c) => {
        const name = n(c.querySelector(".front b").textContent), t = (D.keyTerms || []).find((x) => n(x.term) === name);
        const m = t && cs.find((x) => x.classList.contains("sense") && n(x.querySelector(".front").textContent) === sense(t));
        return m ? [+c.dataset.n, +m.dataset.n] : null;
      }).filter(Boolean);
    });
    const card = (i) => p.locator(`#pgames .adg-flip[data-n="${i}"]`);
    const [a, b, c] = pairs;
    await L.record(s, "C_memory", async () => {
      await L.focus(s, "#pwin", { pad: 10 }); await L.sleep(1400);
      await L.click(s, card(a[0]), C); await L.sleep(700);
      await L.click(s, card(b[1]), C); await L.sleep(2900);   // not a pair: both turn back
      await L.click(s, card(a[0]), C); await L.sleep(600);
      await L.click(s, card(a[1]), C); await L.sleep(2400);   // a pair: its definition shows below
      await L.click(s, card(c[0]), C); await L.sleep(600);
      await L.click(s, card(c[1]), C); await L.sleep(2400);
    });
  },
  // the daf page: tap a section in the outline and the daf goes there; tap a passage on the daf and the outline follows
  async dafsync(s) {
    const p = s.page;
    await p.locator('#paneSeg button[data-p="page"]').click(); await L.sleep(2500);
    const sec = await p.evaluate(() => (secs.find((x) => x.am === "3b" && x.id.split(".").length === 1) || secs.find((x) => x.am === "3b")).id);
    await L.record(s, "C_dafsync", async () => {
      await L.focus(s, [0, 0, 1600, 900], { fmt: "wide" }); await L.focus(s, head(sec), { pad: 160, fmt: "tall" }); await L.sleep(1200);
      await L.click(s, p.locator(`${head(sec)} .ado-t`), C);
      await L.sleep(700); await L.focus(s, "#gem", { fmt: "tall" });
      await L.sleep(2600);
      const tap = await p.evaluate(() => {
        const L = layOf(amudShown), cur = secs.find((x) => x.id === current), box = document.querySelector("#pageImg").getBoundingClientRect();
        const ls = Object.keys(L.g).filter((l) => { const o = D.order[l]; return o != null && !(o >= cur.a && o <= cur.b); })
          .filter((l) => { const r = document.querySelector(`#pageLay rect.g[data-l="${l}"]`)?.getBoundingClientRect(); return r && r.top > box.top + 80 && r.bottom < box.bottom - 80; });
        return ls[Math.floor(ls.length / 2)];
      });
      await L.click(s, p.locator(`#pageLay rect.g[data-l="${tap}"]`).first(), C);
      await L.sleep(900); await L.focus(s, head(await p.evaluate(() => current)), { pad: 200, fmt: "tall" });
      await L.sleep(2600);
    });
  },
  // the daf page's margin (Bava Metzia 3a): a Shas source, scrolled for its context; then the Shulchan Arukh. All zoomed out (16:9); 9:16 follows the window.
  async links(s) {
    const p = s.page;
    await p.locator('#paneSeg button[data-p="page"]').click(); await L.sleep(1500);
    await p.evaluate(() => showAmud("3a")); await L.sleep(2500);
    await p.evaluate(() => { document.querySelector("#pageImg").scrollTop += 320; }); await L.sleep(800);
    const a = (ref) => p.locator(`#pageImg a[data-ref^="${ref}"]`).first();
    const body = "dialog.xsrc[open] .xsrc-body";
    const wheel = async (dy, steps = 14) => { for (let i = 0; i < steps; i++) { await p.mouse.wheel(0, dy / steps); await L.sleep(45); } };
    const close = async () => { await L.click(s, p.locator("dialog.xsrc[open] .xsrc-close"), { ms: 700, pause: 200 }); await L.sleep(500); await L.focus(s, "#gem", { fmt: "tall" }); };
    await L.record(s, "C_links", async () => {
      await L.focus(s, [0, 0, 1600, 900], { fmt: "wide" }); await L.focus(s, "#gem", { fmt: "tall" }); await L.sleep(1300);
      await L.click(s, a("Shevuot 42b"), C);
      await L.sleep(700); await L.focus(s, "dialog.xsrc[open]", { pad: 10, fmt: "tall" }); await L.sleep(1600);
      await L.glide(s, p.locator(body), 600); await L.sleep(200);
      await wheel(-700); await L.sleep(1200); await wheel(1400, 24); await L.sleep(1200); await wheel(-700); await L.sleep(1300);
      await close(); await L.sleep(400);
      await L.click(s, a("Shulchan Arukh, Choshen Mishpat 87:1"), C);
      await L.sleep(700); await L.focus(s, "dialog.xsrc[open]", { pad: 10, fmt: "tall" }); await L.sleep(2800);
    });
  },
  // a word on the daf: its meaning and its dictionary entry (Hullin 88a)
  async words(s) {
    const p = s.page;
    await L.load(s, "#Hullin/88");
    await p.evaluate(() => { setPane("page"); showAmud("88a"); });
    await L.sleep(3500);
    await L.record(s, "C_words", async () => {
      await L.focus(s, "#gem", { pad: 0 }); await L.sleep(800);
      const r = p.locator('#pageLay rect.g[data-l="88a.10"]').first();
      await L.glide(s, r, 1200); await L.sleep(500);
      await p.mouse.down({ button: "right" }); await L.sleep(60); await p.mouse.up({ button: "right" });
      await L.sleep(1000); await L.focus(s, "dialog.xsrc[open]", { pad: 20 });
      await L.sleep(1400);
      await L.click(s, p.locator(".hw", { hasText: "זֶבֶל" }).first(), C);
      await L.sleep(2800);
      // a word from the verse the baraita quotes: its BDB entry, at that verse
      await L.click(s, p.locator("dialog.xsrc[open] .hw", { hasText: "וְכִסָּהוּ" }).first(), C);
      await L.sleep(3800);
    });
  },
};

const want = process.argv.slice(2);
for (const [k, fn] of Object.entries(BEATS)) {
  if (want.length && !want.includes(k)) continue;
  const s = await L.open();
  await L.load(s, DAF);
  console.log(k);
  try { await fn(s); await L.still(s, `C_${k}_end`); } catch (e) { console.log("  FAILED:", e.message.split("\n")[0]); await L.still(s, `C_${k}_fail`); } finally { await s.browser.close(); }
}
