// Collects every read-aloud string (data-say) the renderer puts on chart cells and diagram boxes, per daf.
// node capture/say_collect.mjs OUT.json key ...   (site served at http://localhost:7830; English outlines only)
import { chromium } from 'playwright';
import fs from 'fs';
const [out, ...keys] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome' }); const p = await b.newPage();
await p.goto('http://localhost:7830/print.html', { waitUntil: 'domcontentloaded' });
await p.waitForFunction(() => window.AnyDafOutline);
const res = {};
for (const k of keys) {
  const r = await p.evaluate(async (k) => {
    const f = await fetch('data/' + k + '.json'); if (!f.ok) return null;
    const d = await f.json(); if (!d.outline || d.outline.lang === 'he') return null;
    const el = document.createElement('div'); document.body.appendChild(el);
    try {
      window.AnyDafOutline.render(el, { outline: d.outline, glance: false, collapsible: false });
      return [...el.querySelectorAll('[data-say]')].flatMap((x) => [x.getAttribute('data-say'), x.getAttribute('data-say-seq')].filter(Boolean));
    } catch (e) { return { error: String(e) }; } finally { el.remove(); }
  }, k);
  if (r) res[k] = r; else console.log('skip', k);
}
fs.writeFileSync(out, JSON.stringify(res, null, 1)); await b.close();
const n = Object.values(res).filter(Array.isArray).flat();
console.log(Object.keys(res).length, 'dafim', n.length, 'strings', new Set(n).size, 'unique', [...new Set(n)].join('').length, 'chars');
