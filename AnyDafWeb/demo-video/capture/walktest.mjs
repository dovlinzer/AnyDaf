// Runs a walkthrough (or the tour) headless and lists each step shown, with whether its part was ringed.
//   node capture/walktest.mjs diagrams [print …] [--site URL]
import { chromium } from "playwright";
const args = process.argv.slice(2), si = args.indexOf("--site");
const SITE = si >= 0 ? args.splice(si, 2)[1] : "http://localhost:7830";
const names = args.length ? args : ["diagrams"];
const b = await chromium.launch({ channel: "chrome", headless: true });
for (const name of names) {
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
  await ctx.addInitScript(() => { try { localStorage.setItem("adw", JSON.stringify({ tourSeen: true, hintDiag: 1, layout: "both" })); } catch (e) {} });
  const p = await ctx.newPage(); const errs = [];
  p.on("pageerror", (e) => errs.push(e.message)); p.on("dialog", (d) => d.dismiss());
  await p.goto(SITE + "/#Bava_Metzia/3/Example"); await p.waitForTimeout(5000);
  await p.evaluate((n) => startTour(n === "tour" ? undefined : n), name);
  let last = "", out = [];
  for (let k = 0; k < 45; k++) {
    let key = "";
    for (let w = 0; w < 80; w++) { await p.waitForTimeout(250); key = await p.evaluate(() => { const c = document.querySelector(".tourcard"); return c ? c.querySelector("h3").textContent + " | " + c.querySelector(".n").textContent : null; }); if (!key || key !== last) break; }
    if (!key) { out.push("(ended)"); break; }
    last = key; await p.waitForTimeout(500);
    const ring = await p.evaluate(() => { const r = document.querySelector(".tourring"); return !!r && r.style.display !== "none"; });
    out.push(key + (ring ? "" : "   <-- no ring"));
    if (process.env.SHOTS) await p.screenshot({ path: `${process.env.SHOTS}/${name}_${String(k).padStart(2, "0")}.png` });
    const done = await p.evaluate(() => { const n = document.querySelector(".tourcard .next"); const d = n.textContent === "Done"; n.click(); return d; });
    if (done) break;
  }
  console.log("== " + name + "\n" + out.join("\n") + (errs.length ? "\nERRORS: " + errs.join("; ") : ""));
  await ctx.close();
}
await b.close();
