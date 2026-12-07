// Screenshots for the user's guide, from the live site.
//   node guide/shots.mjs            all
//   node guide/shots.mjs chart quiz just these
// Writes guide/img/<name>.png. Uses the demo video's browser setup (capture/lib.mjs).
import * as L from "../demo-video/capture/lib.mjs";
import fs from "node:fs";
import path from "node:path";

const OUT = path.join(path.dirname(new URL(import.meta.url).pathname), "img");
fs.mkdirSync(OUT, { recursive: true });
const DAF = "#Bava_Metzia/3/Example";
const node = (id) => `#outline .ado-node[data-id="${id}"]`;
const head = (id) => `${node(id)} > .ado-head`;

const clean = (p) => p.evaluate(() => document.querySelectorAll("body > div").forEach((d) => { if (+d.style.zIndex >= 2147483646) d.remove(); }));
// The whole screen, with the feature ringed in amber and the rest dimmed a little, so the reader sees where it is.
async function shot(s, name, target, { pad = 8 } = {}) {
  const p = s.page; await clean(p); await L.sleep(400);
  const f = path.join(OUT, `${name}.png`);
  if (!target) { await p.screenshot({ path: f }); return; }
  const b = Array.isArray(target) ? { x: target[0], y: target[1], width: target[2], height: target[3] } : await p.locator(target).first().boundingBox();
  await p.evaluate(({ x, y, w, h }) => {
    const d = document.createElement("div"); d.id = "__ring";
    Object.assign(d.style, { position: "fixed", left: x + "px", top: y + "px", width: w + "px", height: h + "px", border: "4px solid #e8a020",
      borderRadius: "10px", boxShadow: "0 0 0 9999px rgba(20,20,30,.22)", zIndex: 2147483647, pointerEvents: "none", boxSizing: "border-box" });
    document.body.appendChild(d);
  }, { x: Math.max(2, b.x - pad), y: Math.max(2, b.y - pad), w: Math.min(s.width - 4, b.width + 2 * pad), h: Math.min(s.height - 4, b.height + 2 * pad) });
  await p.screenshot({ path: f });
  await p.evaluate(() => document.getElementById("__ring")?.remove());
}
const tap = (p, sel) => p.locator(sel).first().click();

const SHOTS = {
  async overview(s) {
    const p = s.page;
    await p.evaluate(() => view.open("s1"));
    await L.sleep(800); await shot(s, "overview");
  },
  async folded(s) { await shot(s, "folded", "#outPane", { pad: 0 }); },
  async settings(s) {
    const p = s.page; await tap(p, "#moreBtn"); await L.sleep(800);
    await shot(s, "settings", "#more");
  },
  async chart(s) {
    const p = s.page, ch = `${node("s2")} .ado-chartw`;
    await p.evaluate(() => view.open("s2")); await L.scrollToEl(s, "#outPane", ch, 0.05, 10); await L.sleep(900);
    await shot(s, "chart", ch);
  },
  async illustration(s) {
    const p = s.page, ill = `${node("s3")} .ado-ill`;
    await p.evaluate(() => view.open("s3")); await L.scrollToEl(s, "#outPane", ill, 0.04, 10); await L.sleep(900);
    await shot(s, "illustration", ill);
  },
  async term(s) {
    const p = s.page;
    await p.evaluate(() => view.open("s2")); await L.scrollToEl(s, "#outPane", head("s2"), 0.02, 10); await L.sleep(600);
    await tap(p, `${node("s2")} .ado-term`); await L.sleep(1000);
    await shot(s, "term", "#gwin");
  },
  async sage(s) {
    const p = s.page;
    await p.evaluate(() => view.open("s2")); await L.scrollToEl(s, "#outPane", head("s2"), 0.02, 10); await L.sleep(600);
    await tap(p, `${node("s2")} .ado-sage`); await L.sleep(1200);
    await shot(s, "sage", "#swin");
    await tap(p, '.relbtn[data-rel="rabbi-yose-b-chalafta"]'); await L.sleep(1600);
    await shot(s, "relationships", ".sgx");
  },
  async measure(s) {
    const p = s.page;
    const mid = await p.evaluate(() => { const m = document.querySelector("#outline .mu"); const n = m && m.closest(".ado-node"); return n ? n.dataset.id : null; });
    await p.evaluate((mid) => { view.open("s2"); if (mid) view.open(mid); }, mid);
    await L.scrollToEl(s, "#outPane", "#outline .mu", 0.4, 10); await L.sleep(600);
    await tap(p, "#outline .mu"); await L.sleep(1000);
    await tap(p, '.mpop g[data-k="sela"]').catch(() => {}); await L.sleep(1000);
    await shot(s, "measure", ".mpop");
  },
  async gemara(s) {
    const p = s.page;
    await tap(p, '#langSeg button[data-l="both"]'); await L.sleep(1200);
    await shot(s, "gemara", "#gem", { pad: 0 });
  },
  async dafpage(s) {
    const p = s.page;
    await tap(p, '#paneSeg button[data-p="page"]'); await L.sleep(3500);
    await shot(s, "dafpage", "#gem", { pad: 0 });
  },
  async audio(s) {
    const p = s.page;
    await tap(p, "#aListen"); await L.sleep(1500);
    await p.evaluate(() => { const a = document.getElementById("aud"); if (a) a.pause(); });
    await shot(s, "audio", "#abar");
  },
  async words(s) {
    const p = s.page;
    await L.load(s, "#Hullin/88");
    await p.evaluate(() => { setPane("page"); showAmud("88a"); }); await L.sleep(3500);
    const r = await p.locator('#pageLay rect.g[data-l="88a.10"]').first().boundingBox();
    await p.mouse.click(r.x + r.width / 2, r.y + r.height / 2, { button: "right" }); await L.sleep(1800);
    await p.locator(".hw", { hasText: "זֶבֶל" }).first().click(); await L.sleep(2500);
    await shot(s, "words", "dialog.xsrc[open]");
  },
  async margin(s) {
    const p = s.page;
    await L.load(s, "#Hullin/88");
    await p.evaluate(() => { xrSetMode("margin"); setPane("text"); }); await L.sleep(1800);
    await p.evaluate(() => [...document.querySelectorAll("#text .item")].find((x) => x.querySelector(".lab")?.textContent.trim() === "88a.10").scrollIntoView({ block: "center" }));
    await L.sleep(1200);
    const it = await p.locator('#text .item:has(.lab:text-is("88a.10"))').first().boundingBox(), g = await p.locator("#gem").boundingBox();
    await shot(s, "margin", [it.x, it.y, g.x + g.width - it.x - 14, it.height], { pad: 16 });
    await p.locator('#text .item:has(.lab:text-is("88a.10")) .xmg a[data-ref^="Mishneh Torah"]').first().click(); await L.sleep(2000);
    await shot(s, "source", "dialog.xsrc[open]");
  },
  async games(s) {
    const p = s.page;
    await tap(p, "#refMenuBtn"); await L.sleep(400); await tap(p, '#refMenu [data-r="games"]'); await L.sleep(1000);
    await shot(s, "games", "#pwin");
    await tap(p, '#pgames [data-g="quiz"]'); await L.sleep(1200);
    await tap(p, '#pgames .adg-opt[data-k="0"]'); await L.sleep(1200);
    await shot(s, "quiz", "#pwin");
  },
  async resources(s) {
    const p = s.page;
    await tap(p, "#refMenuBtn"); await L.sleep(400); await tap(p, '#refMenu [data-r="res"]'); await L.sleep(4000);
    await shot(s, "resources", "#rwin");
  },
  async sageschart(s) {
    const p = s.page;
    await p.evaluate(() => document.getElementById("sagesBtn").click()); await L.sleep(2500);   // the Shas-wide chart (All sages)
    await shot(s, "sageschart");
  },
  // a diagram with a box clicked: its line marked on the daf page beside it
  async diagram(s) {
    const p = s.page;
    await p.evaluate(() => { const d = document.querySelector("#outline .ado-diagram"); const n = d.closest(".ado-node"); view.open(n.dataset.id); setPane("page"); });
    await L.sleep(900);
    await p.evaluate(() => document.querySelector("#outline .ado-diagram").scrollIntoView({ block: "start" }));
    await L.sleep(700);
    await p.evaluate(() => document.querySelector("#outline .ado-diagram .ado-dbox[data-line]").click());
    await L.sleep(1800);
    await shot(s, "diagram", "#outline .ado-diagram");
  },
  // Color the sugya: every box's words in its color, on the daf page beside the diagram
  async colorsugya(s) {
    const p = s.page;
    await p.evaluate(() => { const d = document.querySelector("#outline .ado-diagram"); view.open(d.closest(".ado-node").dataset.id); setPane("page"); });
    await L.sleep(1500);
    await p.evaluate(() => document.querySelector("#outline .ado-diagram").scrollIntoView({ block: "start" }));
    await L.sleep(800);
    await p.evaluate(() => document.querySelector("#outline .ado-diagram .ado-dall").click());
    await L.sleep(2500);
    await shot(s, "colorsugya", "#outline .ado-diagram .ado-dall");
  },
  // the Print or export window
  async print(s) {
    const p = s.page;
    await tap(p, "#printBtn"); await L.sleep(1200);
    await shot(s, "print", "#prDlg");
  },
  // Build the sugya: the game, a couple of pieces placed
  async buildsugya(s) {
    const p = s.page;
    await tap(p, "#refMenuBtn"); await L.sleep(400); await tap(p, '#refMenu [data-r="games"]'); await L.sleep(1000);
    await tap(p, '#pgames [data-g="dg"]'); await L.sleep(2500);
    await shot(s, "buildsugya", "#pwin");
  },
  // Settings → Text → Links in the text: sages, measures and terms linked in the Gemara
  async textlinks(s) {
    const p = s.page;
    await p.evaluate(() => { prefs.textLinks = true; savePrefs(); renderDaf(D); setPane("text"); });
    await L.sleep(1500);
    await p.evaluate(() => { const a = [...document.querySelectorAll("#text .item .ado-sage")].find((x) => x.getClientRects().length && x.closest(".item").querySelector(".he .ado-sage,.he [data-hl]")) || [...document.querySelectorAll("#text .item .ado-sage")].find((x) => x.getClientRects().length);
      const it = a.closest(".item"); it.id = "__tl"; it.scrollIntoView({ block: "center" }); a.click(); });
    await L.sleep(1200);
    await shot(s, "textlinks", "#__tl", { pad: 6 });
  },
  // Layout → Text: the daf in the middle, the outline and visuals as windows from the strip
  async textlayout(s) {
    const p = s.page;
    await p.evaluate(() => { setView("text"); setPane("page"); });
    await L.sleep(1200);
    for (const k of ["outline", "visuals"]) { await p.evaluate((k) => document.querySelector(`#frail [data-fw="${k}"]`).click(), k); await L.sleep(900); }
    await shot(s, "textlayout", "#frail", { pad: 4 });
  },
  async hebrew(s) {
    const p = s.page;
    await p.goto(L.SITE + "/?lang=he#Bava_Metzia/3", { waitUntil: "networkidle" }); await L.sleep(4000);
    await p.addStyleTag({ content: "#dedLine,#dedDlg{display:none!important}" });
    await shot(s, "hebrew");
  },
};

const want = process.argv.slice(2);
for (const [k, fn] of Object.entries(SHOTS)) {
  if (want.length && !want.includes(k)) continue;
  const s = await L.open({ width: 1440, height: k === "settings" ? 1100 : 860, scale: 2 });
  await L.load(s, DAF);
  console.log(k);
  try { await fn(s); } catch (e) { console.log("  FAILED:", e.message.split("\n")[0]); await s.page.screenshot({ path: path.join(OUT, `_fail_${k}.png`) }); } finally { await s.browser.close(); }
}

// the phone layout
if (!want.length || want.includes("phone")) {
  const s = await L.open({ width: 390, height: 780, scale: 3, mobile: true });
  await L.load(s, DAF);
  console.log("phone");
  try { await s.page.evaluate(() => view.open("s1")); await L.sleep(800); await shot(s, "phone"); } catch (e) { console.log("  FAILED:", e.message); } finally { await s.browser.close(); }
}
