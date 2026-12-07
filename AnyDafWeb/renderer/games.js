/* AnyDaf study games — shared by the web app and (later) the phone WebViews.
 *
 *   const g = AnyDafGames.mount(el, { outline, keyTerms, sages, title }, { lang, still });
 *   (still: no animations; the page decides, from its setting and the system's reduce motion. Toggling
 *   the class "adg-still" on el later works too.)
 *   g.destroy();
 *
 * Nothing is stored and nothing is at stake: right answers light up, wrong ones bounce back.
 * Games draw only on what the daf's data already holds (no API calls). See GAMES.md.
 *
 *   Fill in the chart  outline sections' `chart` (empty cells, cards to drag or tap into place)
 *   Term match         `keyTerms` (term + hebrew  <->  sense), memory-card style
 *   Who said it        chart rows that are parties (sages, schools) matched to the position each holds in one column
 *   Quiz               multiple-choice questions written for the daf (data.quiz: q, options with the right one first, why, id)
 *   Build the sugya    a sugya diagram beside its Gemara, cut into pieces; drag each piece into its box (diagramSets)
 *   Kosher or pasul    short verdict cells of the charts (chart.tones, else the renderer's cellTone): swipe or tap the ruling
 */
(function (global) {
  "use strict";
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const md = (s) => esc(s).replace(/\*\*((?:[^*]|\*[^*]+\*)+)\*\*/g, "<b>$1</b>").replace(/\*([^*]+)\*/g, "<i>$1</i>").replace(/\n/g, "<br>");
  const plain = (s) => String(s ?? "").replace(/\*+/g, "").trim();
  const shuffle = (a) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const WORDS = {
    en: { title: "Practice", back: "‹ All games", chart: "Fill in the chart", chartD: "Drag each card to its place in the chart.", match: "Term match", matchD: "Flip two cards: a term and what it means.",
      none: "Nothing to practice here yet.", again: "Play again", next: "Next chart", done: "Done!", slips: (n) => n ? `${n} slip${n > 1 ? "s" : ""}` : "no slips",
      tray: "Cards", hint: "Tap a card, then tap its place, or drag it there.", pairs: "pairs found", tries: "tries", chartN: (i, n) => `Chart ${i} of ${n}`, all: "All matched",
      kp: "Kosher or pasul", kpD: "Swipe right or left, or tap, for each case.", round: (i, n) => `${i} of ${n}`, right: "Right!", wrong: "Not quite", score: (a, n) => `${a} of ${n} right`, swipe: "← swipe →",
      who: "Who said it", whoD: "Match each sage or school to the position they hold.", whoQ: "Who holds this?", roundN: (i, n) => `Round ${i} of ${n}`, nextR: "Next round", review: "See it in the outline:", next1: "Next ›", peek: "See it in the outline", onDaf: "Show in the daf", according: "According to", section: "Outline section", navPrev: "Previous", navNext: "Skip to the next", skipped: (n) => n ? ` ${n} skipped.` : "", quiz: "Quiz", quizD: "Multiple-choice questions on the daf's main points.", qN: (i, n) => `Question ${i} of ${n}`,
      dg: "Build the sugya", dgD: "Drag each piece of the Gemara into its box in the sugya diagram.", dgN: (i, n) => `Diagram ${i} of ${n}`, nextD: "Next diagram",
      dgHint: "Drag each piece of the Gemara (or tap it, then tap its box) into the box of the diagram it belongs to. Gray text is connecting text, not a box of its own.",
      dgGemara: "The Gemara", easy: "Boxes filled in", hard: "Some boxes blank",
      placed: (a, n) => `${a} of ${n} pieces placed`, fold: (n) => `⋯ ${n} lines of Gemara not in the diagram (show)`, langs: ["א", "אA", "A"], langT: ["Hebrew", "Hebrew and English", "English"] },
    he: { title: "תרגול", back: "› כל המשחקים", chart: "השלימו את הטבלה", chartD: "גררו כל כרטיס למקומו בטבלה.", match: "התאמת מושגים", matchD: "הפכו שני כרטיסים: מושג והפירוש שלו.",
      none: "אין עדיין מה לתרגל כאן.", again: "שוב", next: "הטבלה הבאה", done: "סיימתם!", slips: (n) => n ? `${n} טעויות` : "בלי טעויות",
      tray: "כרטיסים", hint: "הקישו על כרטיס ואז על מקומו, או גררו אותו.", pairs: "זוגות", tries: "ניסיונות", chartN: (i, n) => `טבלה ${i} מתוך ${n}`, all: "הכול הותאם",
      kp: "כשר או פסול", kpD: "החליקו ימינה או שמאלה, או הקישו, על כל מקרה.", round: (i, n) => `${i} מתוך ${n}`, right: "נכון!", wrong: "לא בדיוק", score: (a, n) => `${a} מתוך ${n} נכונות`, swipe: "← החליקו →",
      who: "מי אמר", whoD: "התאימו כל חכם או בית מדרש לעמדה שלו.", whoQ: "מי סבור כך?", roundN: (i, n) => `סבב ${i} מתוך ${n}`, nextR: "הסבב הבא", review: "ראו בסכמה:", next1: "‹ הבא", peek: "ראו בסכמה", onDaf: "הצגה בדף", according: "לדעת", section: "פרק בסכמה", navPrev: "הקודם", navNext: "דלגו לבא", skipped: (n) => n ? ` ${n} דולגו.` : "", quiz: "חידון", quizD: "שאלות אמריקאיות על עיקרי הדף.", qN: (i, n) => `שאלה ${i} מתוך ${n}`,
      dg: "בניית הסוגיה", dgD: "גררו כל קטע מהגמרא לתיבה שלו בתרשים הסוגיה.", dgN: (i, n) => `תרשים ${i} מתוך ${n}`, nextD: "התרשים הבא",
      dgHint: "גררו כל קטע מהגמרא (או הקישו עליו ואז על התיבה) לתיבה שלו בתרשים. טקסט אפור הוא טקסט מקשר, בלי תיבה משלו.",
      dgGemara: "הגמרא", easy: "תיבות מלאות", hard: "חלק מהתיבות ריקות",
      placed: (a, n) => `${a} מתוך ${n} קטעים במקומם`, fold: (n) => `⋯ ${n} שורות גמרא שאינן בתרשים (הצגה)`, langs: ["א", "אA", "A"], langT: ["עברית", "עברית ואנגלית", "אנגלית"] },
  };

  // Small line icons for the games menu, drawn in currentColor so they follow the theme.
  const S = (b) => `<svg class="adg-ico" viewBox="0 0 40 40" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${b}</svg>`;
  const ICONS = {
    quiz: S('<rect x="5" y="6" width="30" height="22" rx="5"/><path d="M14 34l3-6h6"/><path d="M16.5 13.5a3.5 3.5 0 1 1 5 3.2c-1 .5-1.5 1.2-1.5 2.3"/><circle cx="20" cy="23.3" r=".6" fill="currentColor"/>'),
    chart: S('<rect x="5" y="7" width="30" height="26" rx="3"/><path d="M5 15h30M5 24h30M15 7v26M25 7v26"/><rect x="17.5" y="17.5" width="5" height="4" rx="1" fill="currentColor" stroke="none" opacity=".45"/>'),
    match: S('<rect x="5" y="9" width="14" height="22" rx="3" transform="rotate(-8 12 20)"/><rect x="21" y="9" width="14" height="22" rx="3" transform="rotate(8 28 20)"/><path d="M10 20h4M26 18v4M24 20h4"/>'),
    who: S('<circle cx="13" cy="15" r="5"/><path d="M4 33c1-6 5-9 9-9s8 3 9 9"/><path d="M23 6h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-7l-4 3v-3h-1a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z"/>'),
    dg: S('<rect x="13" y="4" width="14" height="8" rx="2"/><rect x="4" y="27" width="13" height="8" rx="2"/><rect x="23" y="27" width="13" height="8" rx="2" stroke-dasharray="3 2.5"/><path d="M20 12v7M10.5 27v-4.5h19V27M20 19v3.5"/>'),
    kp: S('<rect x="4" y="9" width="15" height="22" rx="3"/><rect x="21" y="9" width="15" height="22" rx="3"/><path d="M8 20l3 3 5-6" stroke="var(--g-ok)"/><path d="M25 16l7 8M32 16l-7 8" stroke="var(--g-no)"/>'),
  };

  // Every chart with the section it sits in: id (so a game can send the reader there) and a short trail of
  // section titles (the context a bare chart row lacks).
  function chartSections(outline) {
    const out = [];
    (function walk(ns, trail) { (ns || []).forEach((n) => {
      const t = trail.concat(plain(n.title));
      // newer outlines state the case in the chart's title (the caption is then a note); the games show it as the setup
      if (n.chart && (n.chart.rows || []).length) out.push({ c: { ...n.chart, caption: n.chart.title || n.chart.caption || "" }, id: n.id, crumb: t.slice(-2).join(" › "), title: plain(n.title) });
      walk(n.children || n.sections, t); }); })(outline && outline.sections, []);
    return out;
  }
  const charts = (outline) => chartSections(outline).filter((x) => x.c.rows.length >= 2 && (x.c.columns || []).length >= 3);

  // Who-said-it rounds: a chart whose every row is a party (a sage or a school) and a column whose cells
  // (the positions) are all different and short. Rows that name a case are not parties, so the chart is skipped.
  const PARTY = /^(R\.|Rabbi|Rav\b|Rabbah|Rava\b|Abaye|Beit|Bet\b|Tanna|Chachamim|The Sages|Ulla|Shmuel|Rebbi|Ravina|Rabban|Reish|Resh|Rebbe|Tosefta|Mishnah|Gemara|Rashi|Tosafot|Rambam)/i;
  function partyRounds(outline, sages) {
    const names = new Set((sages || []).map((x) => plain(x.en).replace(/\s*\[.*?\]/g, "").trim()).filter(Boolean)), out = [];
    chartSections(outline).forEach(({ c, id, crumb }) => {
      if (c.rows.length < 2 || !c.rows.every((r) => PARTY.test(plain(r[0])) || names.has(plain(r[0])))) return;
      const labs = c.rows.map((r) => plain(r[0]));
      if (new Set(labs).size !== labs.length) return;
      for (let ci = 1; ci < c.columns.length; ci++) {
        const cells = c.rows.map((r) => r[ci]);
        if (new Set(cells.map(plain)).size === cells.length && cells.every((t) => t && plain(t).split(/\s+/).length <= 18 && !/\n/.test(t)))
          out.push({ id, crumb, q: plain(c.columns[ci]), caption: c.caption, pairs: c.rows.map((r) => ({ who: r[0], pos: r[ci] })).slice(0, 5) });
      }
    });
    return out;
  }

  // Verdict items: chart cells that state a ruling. The card gives the section, the chart's caption, and the
  // row and column the cell sits under; the answer is the cell's tone, and the two buttons are named for what
  // the ruling is about (Betrothed / Not betrothed, Valid / Not valid ...), found in the cell itself first and
  // then in its column heading, the caption and the section title. Where no such pair can be found the cell is
  // left out: a bare Yes / No leaves the reader guessing what is being asked.
  const DYADS = [[/betroth/i, "Betrothed", "Not betrothed"], [/divorc/i, "Divorced", "Not divorced"], [/valid/i, "Valid", "Not valid"],
    [/acquir/i, "Acquired", "Not acquired"], [/effective|take[s]? effect/i, "Takes effect", "Does not take effect"], [/permit|forbid|prohibit|allowed/i, "Permitted", "Forbidden"]];
  const dyadIn = (...texts) => { for (const t of texts) { const d = DYADS.find(([re]) => re.test(t || "")); if (d) return d; } return null; };
  const GENERIC_COL = /^(ruling|result|outcome|verdict|law|halakha|conclusion|ruling and basis)\b/i;
  // Columns that explain a ruling (Reason, Why it fails, Basis, ...) hold sentences, not verdicts; a
  // "ruling" word inside one says nothing about the case, so they are never quizzed.
  const EXPLAINS = /^(reason|reasoning|why|basis|because|feature|further|other side|one side|explanation|argument|proof|source|derivation|rationale|logic|objection|answer|challenge|the anomaly|anomaly|evidence|premise)/i;
  function verdicts(outline) {
    const O = global.AnyDafOutline, out = [];
    chartSections(outline).forEach(({ c, id, crumb, title }) => {
      c.rows.forEach((r, ri) => r.forEach((x, ci) => {
        if (!ci || /\n/.test(x)) return;
        const lead = plain(x).split(/[:;]/)[0];
        // a cell is a verdict when it is short, or when it opens with the verdict and then gives its reason
        if (plain(x).split(/\s+/).length > 7 && !(lead.split(/\s+/).length <= 4 && dyadIn(lead))) return;
        const given = Array.isArray(c.tones) ? (c.tones[ri] || [])[ci] : undefined;
        const tone = given !== undefined ? given : (O && O.cellTone ? O.cellTone(O.md(x)) : null);
        if (tone !== "ok" && tone !== "no") return;
        const head = plain(c.columns[ci]);
        if (EXPLAINS.test(head)) return;
        const d = dyadIn(lead, head, c.caption, title);
        if (!d) return;
        const who = plain(r[0]);
        out.push({ id, crumb, caption: plain(c.caption), who, party: PARTY.test(who), what: GENERIC_COL.test(head) ? "" : head, ok: tone === "ok", said: x, labels: [d[1], d[2]] });
      }));
    });
    return out;
  }

  // Sugya diagrams with their pieces of Gemara. Each box (and each dispute outcome) that names a line, and
  // perhaps phrases of it (`ph`, the flip cards' split of the line), is a target, and its stretch of text is one
  // piece. Boxes that cover the very same text share a piece: once it is in one of them a fresh copy appears for the
  // next. Boxes whose stretches overlap without being the same (a whole line and part of it) each get their own
  // piece, so that text shows twice. Text no box covers stays as gray connecting text, from the first line the
  // diagram names to the last. Diagrams with fewer than 3 targets are skipped.
  function diagramSets(outline, items) {
    const out = [], byL = new Map((items || []).map((it, i) => [it.l, i]));
    (function walk(ns) { (ns || []).forEach((n) => {
      (n.diagrams || []).forEach((d0, k) => {
        const d = JSON.parse(JSON.stringify(d0)), boxes = [];
        const tag = (x) => {
          if (Array.isArray(x)) return x.forEach(tag);
          if (!x || typeof x !== "object") return;
          if (typeof x.text === "string" && x.text) { x._gid = boxes.length; boxes.push(x); }
          Object.keys(x).forEach((k) => { if (k !== "_gid") tag(x[k]); });
        };
        tag(d);
        if (d.clash && d.clash_line) { d._clashGid = boxes.length; boxes.push({ kind: "clash", text: d.clash, line: d.clash_line }); }
        const atomsOf = (i) => { const it = items[i];
          return Array.isArray(it.ph) && it.ph.length ? it.ph.map((p) => ({ he: p[0] || "", en: p[1] || "" })) : [{ he: it.he || "", en: it.en || "" }]; };
        const ranges = new Map();   // item index -> Map("a-z" -> {a, z, owners})
        const targets = [];
        boxes.forEach((b, g) => {
          const i = byL.get(b.line); if (i == null) return;
          const n = atomsOf(i).length;
          let a = 1, z = n;
          if (Array.isArray(b.ph) && n > 1 && b.ph[0] >= 1 && b.ph[1] >= b.ph[0] && b.ph[1] <= n) { a = +b.ph[0]; z = +b.ph[1]; }
          if (!ranges.has(i)) ranges.set(i, new Map());
          const m = ranges.get(i), k = a + "-" + z;
          if (!m.has(k)) m.set(k, { a, z, owners: new Set() });
          m.get(k).owners.add(g); targets.push(g);
        });
        if (targets.length < 3) return;
        const idx = [...ranges.keys()], lo = Math.min(...idx), hi = Math.max(...idx), lines = [];
        const join = (at, a, z) => ({ he: at.slice(a - 1, z).map((x) => x.he).join(" "), en: at.slice(a - 1, z).map((x) => x.en).join(" ") });
        for (let i = lo; i <= hi; i++) {
          const at = atomsOf(i), rs = [...(ranges.get(i) || new Map()).values()].sort((p, q) => p.a - q.a || q.z - p.z), toks = [];
          for (let k = 1; k <= at.length; k++) {
            rs.filter((r) => r.a === k).forEach((r) => toks.push({ owners: r.owners, ...join(at, r.a, r.z) }));
            if (!rs.some((r) => r.a <= k && k <= r.z)) {
              const last = toks[toks.length - 1];
              if (last && !last.owners.size) { last.he += " " + at[k - 1].he; last.en += " " + at[k - 1].en; }
              else toks.push({ owners: new Set(), he: at[k - 1].he, en: at[k - 1].en });
            }
          }
          lines.push(toks);
        }
        out.push({ d, boxes, targets, lines, id: n.id, k, title: plain(d.title || n.title) });
      });
      walk(n.children || n.sections); }); })(outline && outline.sections);
    return out;
  }

  // Drag-or-tap placing of tray cards onto slots, shared by the games that match cards to places.
  // place(card, slot) returns true when the card was placed. A press that doesn't move is a tap:
  // tap a card, then tap its place (also by keyboard); pointer events make dragging work on touch too.
  function placer(tray, slots, place) {
    let picked = null, drag = null;
    const select = (card) => { tray.querySelectorAll(".sel").forEach((x) => x.classList.remove("sel")); picked = card; if (card) card.classList.add("sel"); };
    const tryIt = (card, slot) => { if (place(card, slot)) select(null); };
    tray.addEventListener("click", (e) => { const k = e.target.closest(".adg-card"); if (k && !drag) select(picked === k ? null : k); });
    slots.forEach((s) => { s.onclick = () => { if (picked) tryIt(picked, s); }; s.onkeydown = (e) => { if ((e.key === "Enter" || e.key === " ") && picked) { e.preventDefault(); tryIt(picked, s); } }; });
    tray.addEventListener("keydown", (e) => { const k = e.target.closest(".adg-card"); if (k && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); select(picked === k ? null : k); } });
    tray.addEventListener("pointerdown", (e) => {
      const k = e.target.closest(".adg-card"); if (!k) return;
      e.preventDefault();   // no text selection in the page behind while dragging (a tap still clicks)
      drag = { k, x: e.clientX, y: e.clientY, ghost: null, moved: false }; k.setPointerCapture(e.pointerId);
    });
    tray.addEventListener("pointermove", (e) => {
      if (!drag) return;
      if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
      if (!drag.moved) { drag.moved = true; const g = drag.k.cloneNode(true); g.classList.add("adg-ghost"); tray.classList.forEach((c) => { if (/^adg-l\d$/.test(c)) g.classList.add(c); }); g.style.width = drag.k.offsetWidth + "px"; document.body.appendChild(g); drag.ghost = g; drag.k.classList.add("lifted"); }
      drag.ghost.style.left = e.clientX - drag.ghost.offsetWidth / 2 + "px"; drag.ghost.style.top = e.clientY - 16 + "px";
      const over = slotAt(e.clientX, e.clientY); slots.forEach((s) => s.classList.toggle("over", s === over));
    });
    const slotAt = (x, y) => slots.find((s) => { const r = s.getBoundingClientRect(); return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; });
    const endDrag = (e) => {
      if (!drag) return; const d = drag; drag = null; slots.forEach((s) => s.classList.remove("over"));
      if (d.ghost) { tray._from = d.ghost.getBoundingClientRect(); d.ghost.remove(); d.k.classList.remove("lifted"); tryIt(d.k, slotAt(e.clientX, e.clientY)); }
    };
    tray.addEventListener("pointerup", endDrag); tray.addEventListener("pointercancel", () => { if (drag && drag.ghost) drag.ghost.remove(); if (drag) drag.k.classList.remove("lifted"); drag = null; });
  }

  function mount(el, data, opts = {}) {
    const lang = opts.lang === "he" ? "he" : "en", W = WORDS[lang];
    el.classList.add("adg"); el.classList.toggle("adg-still", !!opts.still); el.setAttribute("dir", lang === "he" ? "rtl" : "ltr"); if (lang === "he") el.lang = "he";
    const chartList = charts(data.outline);
    const terms = (data.keyTerms || []).filter((t) => t.term && (t.sense || t.definition));
    const verdictList = verdicts(data.outline), roundList = partyRounds(data.outline, data.sages);
    const quiz = (data.quiz || []).filter((x) => x && x.q && (x.options || []).length >= 2);
    const dgList = global.AnyDafOutline && global.AnyDafOutline.diagram ? diagramSets(data.outline, data.items) : [];
    const games = [
      { id: "quiz", name: W.quiz, desc: W.quizD, ok: quiz.length > 0, start: () => quizGame() },
      { id: "dg", name: W.dg, desc: W.dgD, ok: dgList.length > 0, start: () => dgGame(0) },
      { id: "chart", name: W.chart, desc: W.chartD, ok: chartList.length > 0, start: () => chartGame(0) },
      { id: "match", name: W.match, desc: W.matchD, ok: terms.length >= 3, start: matchGame },
      { id: "who", name: W.who, desc: W.whoD, ok: roundList.length > 0, start: () => whoGame() },
      { id: "kp", name: W.kp, desc: W.kpD, ok: verdictList.length >= 4, start: kosherGame },
    ].filter((g) => g.ok);
    let teardown = null;
    // After a game, "See this in the outline" buttons for what was missed (or, for charts, always).
    const reviewHTML = (m) => m.size ? `<div class="adg-rev">${[...m.values()].every((t) => t === W.peek) ? "" : `<span>${W.review}</span>`}${[...m].map(([id, t]) => `<button type="button" class="adg-btn" data-rev="${esc(id)}">${esc(t)}</button>`).join("")}</div>` : "";
    // ‹ › in a game's bar: move to the preceding or following round (a chart that is too hard, material not yet covered)
    const navHTML = () => `<span class="adg-nav"><button type="button" data-nav="-1" aria-label="${W.navPrev}" title="${W.navPrev}">‹</button><button type="button" data-nav="1" aria-label="${W.navNext}" title="${W.navNext}">›</button></span>`;
    const wireNav = (prev, next) => el.querySelectorAll("[data-nav]").forEach((b) => b.onclick = () => (+b.dataset.nav < 0 ? prev : next)());
    const whereHTML = (crumb) => `<p class="adg-where">(${W.section}: ${esc(String(crumb).split(" › ").pop())})</p>`;
    const wireReview = (root) => root.querySelectorAll("[data-rev]").forEach((b) => b.onclick = () => opts.onReview && opts.onReview(b.dataset.rev));
    const clear = () => { if (teardown) teardown(); teardown = null; if (opts.onWide) opts.onWide(false); };

    function menu() {
      clear();
      el.innerHTML = `<div class="adg-menu"><p class="adg-sub">${esc(data.title || "")}</p>${games.length ? games.map((g) =>
        `<button type="button" class="adg-game" data-g="${g.id}">${ICONS[g.id] || ""}<b>${esc(g.name)}</b><span>${esc(g.desc)}</span></button>`).join("") : `<p>${W.none}</p>`}</div>`;
      el.querySelectorAll("[data-g]").forEach((b) => b.onclick = () => games.find((g) => g.id === b.dataset.g).start());
    }
    function shell(name, inner, side = "") {
      clear();
      el.innerHTML = `<div class="adg-bar"><button type="button" class="adg-back">${W.back}</button><b>${esc(name)}</b><span class="adg-side">${side}</span></div><div class="adg-body">${inner}</div>`;
      el.querySelector(".adg-back").onclick = menu;
      return el.querySelector(".adg-body");
    }

    // ---------- Fill in the chart ----------
    function chartGame(idx) {
      const item = chartList[idx], c = item.c, cols = c.columns, rows = c.rows;
      // every body cell is a blank, but never more than ~9, so a card tray stays easy to scan
      let cells = [];
      rows.forEach((r, ri) => r.forEach((x, ci) => { if (ci) cells.push({ ri, ci, text: x }); }));
      const given = new Set();
      if (cells.length > 9) shuffle(cells).slice(0, cells.length - 9).forEach((x) => given.add(x.ri + "," + x.ci));
      const blanks = cells.filter((x) => !given.has(x.ri + "," + x.ci));
      let slips = 0, placed = 0;
      const body = shell(W.chart,
        `<p class="adg-cap">${md(c.caption)}</p><p class="adg-hint">${W.hint}</p>
         <div class="adg-chart"><table><thead><tr>${cols.map((h) => `<th scope="col">${md(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((r, ri) =>
           `<tr>${r.map((x, ci) => ci === 0 ? `<th scope="row">${md(x)}</th>` : given.has(ri + "," + ci) ? `<td class="given">${md(x)}</td>`
             : `<td class="slot" data-r="${ri}" data-c="${ci}" tabindex="0"></td>`).join("")}</tr>`).join("")}</tbody></table></div>
         <div class="adg-tray" aria-label="${W.tray}"></div><div class="adg-end" hidden></div>${whereHTML(item.crumb)}`,
        chartList.length > 1 ? `<span>${W.chartN(idx + 1, chartList.length)}</span>${navHTML()}` : "");
      if (chartList.length > 1) wireNav(() => chartGame((idx + chartList.length - 1) % chartList.length), () => chartGame((idx + 1) % chartList.length));
      const tray = body.querySelector(".adg-tray");
      // cards are distinct texts; two blanks with the same text share one card each, any slot with that text accepts it
      shuffle(blanks).forEach((b, i) => { const k = document.createElement("div"); k.className = "adg-card"; k.dataset.i = i; k.dataset.t = plain(b.text); k.tabIndex = 0; k.innerHTML = md(b.text); tray.appendChild(k); });
      const slots = [...body.querySelectorAll(".slot")];
      const want = (s) => plain(rows[+s.dataset.r][+s.dataset.c]);
      function tryPlace(card, slot) {
        if (!card || !slot || slot.classList.contains("full")) return false;
        if (want(slot) === card.dataset.t) {
          slot.innerHTML = card.innerHTML; slot.classList.add("full", "good"); card.remove(); placed++;
          if (placed === blanks.length) finish();
          return true;
        }
        slips++; slot.classList.add("bad"); card.classList.add("bad"); setTimeout(() => { slot.classList.remove("bad"); card.classList.remove("bad"); }, 450);
        return false;
      }
      function finish() {
        const e = body.querySelector(".adg-end"); e.hidden = false; tray.hidden = true; body.querySelector(".adg-hint").hidden = true;
        const more = idx + 1 < chartList.length;
        e.innerHTML = `<p><b>${W.done}</b> ${W.slips(slips)}.</p><button type="button" class="adg-btn" id="adgAgain">${W.again}</button>${more ? `<button type="button" class="adg-btn pri" id="adgNext">${W.next}</button>` : ""}${reviewHTML(new Map([[item.id, W.peek]]))}`; wireReview(e);
        e.querySelector("#adgAgain").onclick = () => chartGame(idx);
        if (more) e.querySelector("#adgNext").onclick = () => chartGame(idx + 1);
      }
      placer(tray, slots, tryPlace);
      teardown = () => { document.querySelectorAll(".adg-ghost").forEach((g) => g.remove()); };
    }

    // ---------- Build the sugya ----------
    // The diagram, drawn as in the outline, beside the Gemara cut into pieces; each piece goes into its box.
    // A right drop flies into the box (its Hebrew shown there) and colors the piece in the box's color, with a
    // check mark; a piece two boxes share leaves a fresh copy behind for the second. Hard: about half the boxes
    // show only what kind of step they are, and their text appears once their pieces are in.
    let dgLevel = "easy", dgLang = 0;   // the pieces start in Hebrew only
    function dgGame(idx) {
      const S0 = dgList[idx], O = global.AnyDafOutline;
      const d = JSON.parse(JSON.stringify(S0.d));
      const boxes = []; (function re(x) { if (Array.isArray(x)) return x.forEach(re); if (!x || typeof x !== "object") return;
        if (x._gid != null) boxes[x._gid] = x; Object.keys(x).forEach((k) => re(x[k])); })(d);
      boxes[d._clashGid] = boxes[d._clashGid] || null;
      // hard: blank about half the target boxes (never the context band, never a ruling outcome)
      const hidden = new Set();
      if (dgLevel === "hard") {
        const outs = new Set(); (d.cases || []).forEach((c) => (c.outcomes || []).forEach((o) => o && outs.add(o._gid)));
        const can = S0.targets.filter((g) => boxes[g] && boxes[g].kind !== "context" && !outs.has(g) && g !== d._clashGid);
        shuffle(can).slice(0, Math.max(1, Math.round(can.length / 2))).forEach((g) => { hidden.add(g); const b = boxes[g]; b._t = b.text; b._who = b.who; b.text = ""; delete b.who; delete b.he; delete b.assign; });
      }
      const runs = []; S0.lines.forEach((rs) => rs.forEach((r) => runs.push({ ...r, placed: new Set(), slips: 0 })));
      const pieces = runs.filter((r) => r.owners.size), total = pieces.reduce((a, r) => a + r.owners.size, 0);
      let slips = 0, done = 0;
      const langBtns = W.langs.map((t, k) => `<button type="button" data-lang="${k}" aria-pressed="${k === dgLang}" title="${W.langT[k]}">${t}</button>`).join("");
      const lvBtns = ["easy", "hard"].map((k) => `<button type="button" data-lv="${k}" aria-pressed="${k === dgLevel}">${W[k]}</button>`).join("");
      const body = shell(W.dg, `<p class="adg-hint">${W.dgHint}</p>
        <div class="adg-dgtools"><span class="adg-seg" role="group">${lvBtns}</span><span class="adg-prog"></span></div>
        <div class="adg-dg"><div class="adg-dgfig ado"></div><div class="adg-dgtext"><div class="adg-dghead"><b>${W.dgGemara}</b><span class="adg-seg" role="group">${langBtns}</span></div><div class="adg-tray adg-dgtray"></div></div></div>
        <div class="adg-end" hidden></div>`, dgList.length > 1 ? `<span>${W.dgN(idx + 1, dgList.length)}</span>${navHTML()}` : "");
      if (opts.onWide) opts.onWide(true);
      if (dgList.length > 1) wireNav(() => dgGame((idx + dgList.length - 1) % dgList.length), () => dgGame((idx + 1) % dgList.length));
      body.querySelectorAll("[data-lv]").forEach((b) => b.onclick = () => { dgLevel = b.dataset.lv; dgGame(idx); });
      const fig = body.querySelector(".adg-dgfig");
      fig.innerHTML = O.diagram(d, null, lang);
      fig.querySelectorAll(".ado-dall,.ado-dscr").forEach((x) => x.remove());
      fig.addEventListener("click", (e) => e.stopPropagation());   // the page's own diagram clicks (mark the line) stay out of the game
      const slotOf = new Map();
      fig.querySelectorAll("[data-gid]").forEach((el) => { const g = +el.dataset.gid; if (!S0.targets.includes(g)) return; slotOf.set(g, el); el.classList.add("adg-dslot"); el.tabIndex = 0;
        if (hidden.has(g)) { el.classList.add("adg-dblank"); const t = el.querySelector(".ado-dtext"); if (t) t.innerHTML = `<span class="adg-dq">?</span>`; }
        el.insertAdjacentHTML("beforeend", `<div class="adg-dland" hidden></div>`); });
      const color = (g) => (getComputedStyle(slotOf.get(g)).getPropertyValue("--c") || "").trim() || "#B7791F";
      const tray = body.querySelector(".adg-dgtray");
      const pieceHTML = (r) => dgLang === 0 ? `<span class="he" lang="he" dir="rtl">${esc(r.he)}</span>` : dgLang === 2 ? `<span class="en">${md(r.en)}</span>`
        : `<span class="he" lang="he" dir="rtl">${esc(r.he)}</span><span class="en">${md(r.en)}</span>`;
      // a piece placed in a box stays where it is, in the box's color (stripes for two boxes) with a check mark;
      // if another box still needs the same text, a fresh copy of it appears right after
      const shade = (r) => { const cs = [...r.placed].map(color);
        return cs.length === 1 ? `background:color-mix(in srgb, ${cs[0]} 17%, var(--panel,#fff));--pc:${cs[0]}`
          : `background:repeating-linear-gradient(135deg, ${cs.map((c, k) => `color-mix(in srgb, ${c} 20%, var(--panel,#fff)) ${k * 10}px ${(k + 1) * 10}px`).join(", ")});--pc:${cs[0]}`; };
      const chunkHTML = (i, fresh) => { const r = runs[i], left = r.owners.size - r.placed.size;
        return (r.placed.size ? `<span class="adg-used" style="${shade(r)}">${pieceHTML(r)}<span class="adg-ok" aria-hidden="true">✓</span></span>` : "")
          + (left ? `<span class="adg-card adg-piece${fresh ? " adg-new" : ""}" data-r="${i}" tabindex="0">${pieceHTML(r)}</span>` : ""); };
      function drawText() {
        tray.className = `adg-tray adg-dgtray adg-l${dgLang}`;
        tray.setAttribute("dir", dgLang === 2 ? "ltr" : "rtl");
        let n = 0;
        const html = S0.lines.map((rs) => { const glue = rs.every((r) => !r.owners.size);
          return { glue, h: `<p class="adg-dgline">${rs.map(() => { const r = runs[n], i = n++;
            if (!r.owners.size) return `<span class="adg-glue">${pieceHTML(r)}</span>`;
            return `<span class="adg-chunk" data-c="${i}">${chunkHTML(i)}</span>`; }).join(" ")}</p>` }; });
        // a long stretch with no box of its own (the diagram's lines can sit far apart) folds away behind a button
        let out = "";
        for (let i = 0; i < html.length;) {
          let j = i; while (j < html.length && html[j].glue) j++;
          if (j - i > 2) { out += `<button type="button" class="adg-fold" dir="${lang === "he" ? "rtl" : "ltr"}">${W.fold(j - i)}</button><div class="adg-folded" hidden>${html.slice(i, j).map((x) => x.h).join("")}</div>`; i = j; }
          else if (j > i) { out += html.slice(i, j).map((x) => x.h).join(""); i = j; }
          else { out += html[i].h; i++; }
        }
        tray.innerHTML = out;
        tray.querySelectorAll(".adg-fold").forEach((b) => b.onclick = () => { b.nextElementSibling.hidden = false; b.remove(); });
      }
      body.querySelectorAll("[data-lang]").forEach((b) => b.onclick = () => { dgLang = +b.dataset.lang; body.querySelectorAll("[data-lang]").forEach((x) => x.setAttribute("aria-pressed", String(x === b))); drawText(); });
      const prog = body.querySelector(".adg-prog"), progress = () => { prog.textContent = W.placed(done, total); };
      drawText(); progress();
      const complete = (g) => pieces.every((r) => !r.owners.has(g) || r.placed.has(g));
      // the box's landing strip lists its pieces in Gemara order; the one just placed waits (hidden) for its flight
      function land(g, ri) {
        const el = slotOf.get(g), L = el.querySelector(".adg-dland");
        L.hidden = false; L.innerHTML = runs.map((r, i) => r.placed.has(g) ? `<span lang="he" dir="rtl" data-r="${i}"${i === ri ? ' class="adg-wait"' : ""}>${esc(r.he)}</span>` : "").join(" ");
        return L.querySelector(".adg-wait");
      }
      function arrived(g, span) {
        if (span) span.classList.remove("adg-wait");
        const el = slotOf.get(g);
        if (!complete(g)) { el.classList.add("adg-pop"); setTimeout(() => el.classList.remove("adg-pop"), 500); return; }
        el.classList.add("full", "good");
        if (hidden.has(g)) { const b = boxes[g]; el.classList.remove("adg-dblank"); const t = el.querySelector(".ado-dtext"); if (t) t.innerHTML = O.md(b._t);
          if (b._who) { const k = el.querySelector(".ado-dkick"); if (k) k.insertAdjacentHTML("afterbegin", `<span class="ado-dwho">${O.md(b._who)}</span> · `); } }
        el.classList.add("adg-pop"); setTimeout(() => el.classList.remove("adg-pop"), 600);
      }
      // a copy of the piece flies from where it was dropped (or from its place in the text) into the box
      function fly(from, html, to, cb) {
        const t = to && to.getBoundingClientRect();
        if (!from || !t || !t.width || el.classList.contains("adg-still")) return cb();   // "adg-still": the reader asked games to follow reduce motion
        const f = document.createElement("div"); f.className = "adg-fly"; f.innerHTML = html;
        Object.assign(f.style, { left: from.left + "px", top: from.top + "px", width: Math.min(from.width, 360) + "px" });
        document.body.appendChild(f);
        const fr = f.getBoundingClientRect(), sx = Math.min(1, t.width / fr.width), sy = Math.min(1, Math.max(t.height, 18) / fr.height);
        void f.offsetWidth;   // start from here, then move (a reflow rather than animation frames, which a hidden tab skips)
        f.style.transform = `translate(${t.left - fr.left}px, ${t.top - fr.top}px) scale(${sx}, ${sy})`; f.style.opacity = ".35";
        let ok = false; const end = () => { if (ok) return; ok = true; f.remove(); cb(); };
        f.addEventListener("transitionend", end); setTimeout(end, 700);
      }
      function tryPlace(card, slot) {
        if (!card || !slot) return false;
        const i = +card.dataset.r, r = runs[i], g = +slot.dataset.gid;
        if (r.owners.has(g) && !r.placed.has(g)) {
          const from = tray._from || card.getBoundingClientRect(); tray._from = null;
          const flying = `<span class="he" lang="he" dir="rtl">${esc(r.he)}</span>`;
          r.placed.add(g); done++; progress();
          const span = land(g, i);
          const wrap = card.closest(".adg-chunk"); wrap.innerHTML = chunkHTML(i, true);
          const u = wrap.querySelector(".adg-used"); if (u) { u.classList.add("adg-just"); setTimeout(() => u.classList.remove("adg-just"), 700); }
          fly(from, flying, span, () => { arrived(g, span); if (done === total) finish(); });
          return true;
        }
        tray._from = null;
        if (r.placed.has(g)) return false;
        slips++; r.slips++; slot.classList.add("bad"); card.classList.remove("adg-shiver"); void card.offsetWidth; card.classList.add("adg-shiver");
        setTimeout(() => { slot.classList.remove("bad"); card.classList.remove("adg-shiver"); }, 650);
        // after three misses with one piece, its box (one still waiting for it) pulses
        if (r.slips >= 3) { const want = [...r.owners].find((x) => !r.placed.has(x)); const w = slotOf.get(want);
          if (w) { w.classList.add("adg-hintbox"); w.scrollIntoView({ block: "nearest", behavior: "smooth" }); setTimeout(() => w.classList.remove("adg-hintbox"), 1800); } }
        return false;
      }
      function finish() {
        const e = body.querySelector(".adg-end"); e.hidden = false; body.querySelector(".adg-hint").hidden = true;
        const more = idx + 1 < dgList.length;
        e.innerHTML = `<p><b>${W.done}</b> ${W.slips(slips)}.</p><button type="button" class="adg-btn" id="adgAgain">${W.again}</button>${more ? `<button type="button" class="adg-btn pri" id="adgNext">${W.nextD}</button>` : ""}${reviewHTML(new Map([[S0.id, W.peek]]))}`; wireReview(e);
        e.querySelector("#adgAgain").onclick = () => dgGame(idx);
        if (more) e.querySelector("#adgNext").onclick = () => dgGame(idx + 1);
        e.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
      placer(tray, [...slotOf.values()], tryPlace);
      teardown = () => { document.querySelectorAll(".adg-ghost").forEach((g) => g.remove()); };
    }

    // ---------- Term match ----------
    function matchGame() {
      const pick = shuffle(terms).slice(0, 6);
      const cards = shuffle(pick.flatMap((t, i) => [
        { i, kind: "term", html: `<b>${esc(t.term)}</b>${t.hebrew && t.hebrew !== t.term ? `<span lang="he" class="he">${esc(t.hebrew)}</span>` : ""}` },
        { i, kind: "sense", html: md(t.sense || String(t.definition).split(/(?<=[.!?])\s/)[0]) }]));
      let open = [], found = 0, tries = 0, lock = false;
      const body = shell(W.match, `<div class="adg-grid" style="--n:${pick.length > 4 ? 3 : 2}">${cards.map((c, n) =>
        `<button type="button" class="adg-flip ${c.kind}" data-n="${n}" aria-label="card ${n + 1}"><span class="face back">?</span><span class="face front">${c.html}</span></button>`).join("")}</div>
        <p class="adg-note" aria-live="polite"></p><div class="adg-end" hidden></div>`, `<span class="adg-sc"></span>`);
      const sc = el.querySelector(".adg-sc"), note = body.querySelector(".adg-note");
      const score = () => { sc.textContent = `${found}/${pick.length} ${W.pairs} · ${tries} ${W.tries}`; }; score();
      body.querySelector(".adg-grid").addEventListener("click", (e) => {
        const b = e.target.closest(".adg-flip"); if (!b || lock || b.classList.contains("up") || b.classList.contains("got")) return;
        b.classList.add("up"); open.push(b);
        if (open.length < 2) return;
        tries++; const [a, c] = open, A = cards[+a.dataset.n], C = cards[+c.dataset.n];
        if (A.i === C.i && A.kind !== C.kind) {
          found++; open = []; [a, c].forEach((x) => { x.classList.remove("up"); x.classList.add("got"); });
          const t = pick[A.i]; note.innerHTML = `<b>${esc(t.term)}</b> — ${esc(String(t.definition || "").split(/(?<=[.!?])\s/).slice(0, 2).join(" "))}`;
          if (found === pick.length) { const en = body.querySelector(".adg-end"); en.hidden = false; en.innerHTML = `<p><b>${W.all}</b> · ${tries} ${W.tries}</p><button type="button" class="adg-btn pri" id="adgAgain">${W.again}</button>`; en.querySelector("#adgAgain").onclick = matchGame; }
        } else { lock = true; [a, c].forEach((x) => x.classList.add("miss")); setTimeout(() => { [a, c].forEach((x) => x.classList.remove("up", "miss")); open = []; lock = false; }, 2400); }
        score();
      });
    }

    // ---------- Who said it ----------
    function whoGame(rounds, r = 0) {
      rounds = rounds || shuffle(roundList).slice(0, 3);
      const R = rounds[r]; let slips = 0, placed = 0; if (!r) whoGame.slips = 0;
      const body = shell(W.who, `<p class="adg-cap">${md(R.caption)}</p>
        <p class="adg-q">${W.whoQ} <b>${md(R.q)}</b></p><p class="adg-hint">${W.hint}</p>
        <div class="adg-who-slots">${shuffle(R.pairs).map((p) => `<div class="adg-pos"><p>${md(p.pos)}</p><div class="slot" data-w="${esc(plain(p.who))}" tabindex="0" aria-label="${W.whoQ}"></div></div>`).join("")}</div>
        <div class="adg-tray" aria-label="${W.tray}"></div><div class="adg-end" hidden></div>${whereHTML(R.crumb)}`, rounds.length > 1 ? `<span>${W.roundN(r + 1, rounds.length)}</span>${navHTML()}` : "");
      if (rounds.length > 1) wireNav(() => whoGame(rounds, (r + rounds.length - 1) % rounds.length), () => whoGame(rounds, (r + 1) % rounds.length));
      const tray = body.querySelector(".adg-tray"), slots = [...body.querySelectorAll(".slot")];
      shuffle(R.pairs).forEach((p) => { const k = document.createElement("div"); k.className = "adg-card"; k.dataset.t = plain(p.who); k.tabIndex = 0; k.innerHTML = md(p.who); tray.appendChild(k); });
      placer(tray, slots, (card, slot) => {
        if (!card || !slot || slot.classList.contains("full")) return false;
        if (slot.dataset.w === card.dataset.t) {
          slot.innerHTML = card.innerHTML; slot.classList.add("full", "good"); card.remove();
          if (++placed === R.pairs.length) done();
          return true;
        }
        slips++; whoGame.slips++; slot.classList.add("bad"); card.classList.add("bad"); setTimeout(() => { slot.classList.remove("bad"); card.classList.remove("bad"); }, 450);
        return false;
      });
      function done() {
        const e = body.querySelector(".adg-end"); e.hidden = false; tray.hidden = true; body.querySelector(".adg-hint").hidden = true;
        const more = r + 1 < rounds.length;
        e.innerHTML = `<p><b>${W.done}</b> ${W.slips(more ? slips : whoGame.slips)}.</p>${more ? `<button type="button" class="adg-btn pri" id="adgNext">${W.nextR}</button>` : `<button type="button" class="adg-btn pri" id="adgAgain">${W.again}</button>`}${reviewHTML(new Map([[R.id, W.peek]]))}`;
        if (more) e.querySelector("#adgNext").onclick = () => whoGame(rounds, r + 1); else e.querySelector("#adgAgain").onclick = () => whoGame();
        wireReview(e);
      }
    }

    // ---------- Quiz ----------
    // One question at a time in the daf's order; the options are shuffled (the right one is written first).
    // A right answer lights up green; a wrong one red, with the right one shown. Each answer gives its reason
    // and a way back to the outline section the question comes from, and to its line on the daf page (opts.onDaf).
    function quizGame() {
      const res = []; let i = 0;
      const body = shell(W.quiz, `<div class="adg-quiz"></div><div class="adg-end" hidden></div>`, `<span class="adg-sc"></span>${navHTML()}`);
      const box = body.querySelector(".adg-quiz"), sc = el.querySelector(".adg-sc");
      function show() {
        const it = quiz[i], order = shuffle(it.options.map((o, k) => k));
        box.hidden = false; body.querySelector(".adg-end").hidden = true; sc.textContent = W.qN(i + 1, quiz.length);
        box.innerHTML = `<p class="adg-qq">${md(it.q)}</p><div class="adg-opts">${order.map((k) =>
          `<button type="button" class="adg-opt" data-k="${k}">${md(it.options[k])}</button>`).join("")}</div><div class="adg-after" hidden></div>`;
        box.querySelectorAll(".adg-opt").forEach((b) => b.onclick = () => answer(+b.dataset.k));
      }
      function answer(k) {
        const it = quiz[i]; if (res[i] !== undefined) return; const good = k === 0; res[i] = good;
        box.querySelectorAll(".adg-opt").forEach((b) => { b.disabled = true; const n = +b.dataset.k;
          if (n === 0) b.classList.add("good"); else if (n === k) b.classList.add("bad"); else b.classList.add("dim"); });
        const a = box.querySelector(".adg-after"); a.hidden = false;
        a.innerHTML = `<p class="adg-fb ${good ? "good" : "bad"}"><b>${good ? W.right : W.wrong}</b> ${md(it.why || "")}</p><div class="adg-row">${it.id ? `<button type="button" class="adg-btn" data-rev="${esc(it.id)}">${W.peek}</button>` : ""}${it.line && opts.onDaf ? `<button type="button" class="adg-btn" data-daf="${esc(it.line)}">${W.onDaf}</button>` : ""}<button type="button" class="adg-btn pri" id="adgNext1">${W.next1}</button></div>`;
        wireReview(a); a.querySelectorAll("[data-daf]").forEach((b) => b.onclick = () => opts.onDaf(b.dataset.daf, it.id)); a.querySelector("#adgNext1").onclick = advance; a.querySelector("#adgNext1").focus();
      }
      const advance = () => { i++; i < quiz.length ? show() : finish(); };
      wireNav(() => { if (i > 0) { i--; show(); } }, () => { if (i < quiz.length) advance(); });
      function finish() {
        box.hidden = true; const e = body.querySelector(".adg-end"); e.hidden = false;
        const missed = new Map(); quiz.forEach((it, k) => { if (res[k] === false && it.id) missed.set(it.id, it.crumb || W.peek); });
        const answered = res.filter((x) => x !== undefined).length;
        e.innerHTML = `<p><b>${W.done}</b> ${W.score(res.filter(Boolean).length, answered)}.${W.skipped(quiz.length - answered)}</p><button type="button" class="adg-btn pri" id="adgAgain">${W.again}</button>${reviewHTML(missed)}`;
        e.querySelector("#adgAgain").onclick = quizGame; wireReview(e);
      }
      show();
    }

    // ---------- Kosher or pasul ----------
    function kosherGame() {
      const items = shuffle(verdictList).slice(0, 8), res = [];
      let i = 0, busy = false, streak = 0, timer = null;
      const body = shell(W.kp, `<div class="adg-kp"><p class="adg-hint">${W.swipe}</p><div class="adg-stage"><div class="adg-case" tabindex="0"></div></div>
        <div class="adg-verdicts"><button type="button" class="adg-v no" data-a="no"></button><button type="button" class="adg-v ok" data-a="ok"></button></div>
        <p class="adg-fb" aria-live="polite"></p><div class="adg-after" hidden></div></div><div class="adg-end" hidden></div>`, `<span class="adg-sc"></span>${navHTML()}`);
      const card = body.querySelector(".adg-case"), fb = body.querySelector(".adg-fb"), after = body.querySelector(".adg-after"), sc = el.querySelector(".adg-sc"), btns = [...body.querySelectorAll(".adg-v")];
      function show() {
        const it = items[i]; busy = false; clearTimeout(timer); body.querySelector(".adg-kp").hidden = false; body.querySelector(".adg-end").hidden = true; fb.textContent = ""; fb.className = "adg-fb"; after.hidden = true;
        card.className = "adg-case"; card.style.transform = "";
        card.innerHTML = `<span class="adg-scn">${esc(it.caption)}</span>`
          + (it.party ? `<span class="adg-acc">${W.according} <b>${esc(it.who)}</b></span>` : `<span class="adg-who">${esc(it.who)}</span>`)
          + (it.what ? `<span class="adg-what">${esc(it.what)}</span>` : "")
          + `<span class="adg-where">(${W.section}: ${esc(it.crumb.split(" › ").pop())})</span>`;
        btns[0].textContent = "✗ " + it.labels[1]; btns[1].textContent = "✓ " + it.labels[0];
        btns.forEach((b) => b.disabled = false); sc.textContent = W.round(i + 1, items.length) + (streak > 1 ? " · 🔥 " + streak : "");
      }
      const advance = () => { clearTimeout(timer); if (!card.isConnected) return; i++; i < items.length ? show() : finish(); };
      wireNav(() => { if (i > 0) { i--; show(); } }, () => { if (i < items.length) advance(); });
      function answer(a) {
        if (busy) return; busy = true; const it = items[i], good = (a === "ok") === it.ok, shown = it.labels[it.ok ? 0 : 1];
        btns.forEach((b) => b.disabled = true);
        res[i] = good; streak = good ? streak + 1 : 0;
        card.classList.add(good ? "good" : "bad", it.ok ? "isok" : "isno");
        fb.className = "adg-fb " + (good ? "good" : "bad");
        fb.innerHTML = `<b>${good ? W.right : W.wrong}</b> ${esc(shown)}${plain(it.said).toLowerCase() === shown.toLowerCase() ? "" : " — " + md(it.said)}`;
        if (good) timer = setTimeout(advance, 1100);
        else {   // a miss waits for the reader: read the reason, or go and look at the discussion
          after.hidden = false; after.innerHTML = `<button type="button" class="adg-btn" data-rev="${esc(it.id)}">${W.peek}</button><button type="button" class="adg-btn pri" id="adgNext1">${W.next1}</button>`;
          wireReview(after); after.querySelector("#adgNext1").onclick = advance;
        }
      }
      function finish() {
        body.querySelector(".adg-kp").hidden = true; const e = body.querySelector(".adg-end"); e.hidden = false;
        const missed = new Map(); items.forEach((it, k) => { if (res[k] === false) missed.set(it.id, it.crumb); });
        const answered = res.filter((x) => x !== undefined).length;
        e.innerHTML = `<p><b>${W.done}</b> ${W.score(res.filter(Boolean).length, answered)}.${W.skipped(items.length - answered)}</p><button type="button" class="adg-btn pri" id="adgAgain">${W.again}</button>${reviewHTML(missed)}`;
        e.querySelector("#adgAgain").onclick = kosherGame; wireReview(e);
      }
      btns.forEach((b) => b.onclick = () => answer(b.dataset.a));
      const key = (e) => { if (e.key === "ArrowRight") answer("ok"); else if (e.key === "ArrowLeft") answer("no"); else if (e.key === "Enter" && !after.hidden) advance(); };
      el.addEventListener("keydown", key); teardown = () => { clearTimeout(timer); el.removeEventListener("keydown", key); };
      // swipe: drag the card sideways past 70px
      let sx = null;
      card.addEventListener("pointerdown", (e) => { if (busy) return; sx = e.clientX; card.setPointerCapture(e.pointerId); });
      card.addEventListener("pointermove", (e) => { if (sx == null) return; const dx = e.clientX - sx; card.style.transform = `translateX(${dx}px) rotate(${dx / 25}deg)`;
        card.classList.toggle("lean-ok", dx > 30); card.classList.toggle("lean-no", dx < -30); });
      const up = (e) => { if (sx == null) return; const dx = e.clientX - sx; sx = null; card.classList.remove("lean-ok", "lean-no");
        if (Math.abs(dx) > 70) { card.style.transform = ""; answer(dx > 0 ? "ok" : "no"); } else card.style.transform = ""; };
      card.addEventListener("pointerup", up); card.addEventListener("pointercancel", () => { sx = null; card.style.transform = ""; });
      show();
    }

    menu();
    // Open one game straight away from the page: a sugya diagram (section id + its place among that section's
    // diagrams), a section's chart, or the term match. can() says whether that one is playable.
    const find = (kind, ref) => kind === "dg" ? dgList.findIndex((x) => x.id === ref.id && x.k === (ref.k || 0))
      : kind === "chart" ? chartList.findIndex((x) => x.id === ref.id) : kind === "match" ? (terms.length >= 3 ? 0 : -1) : -1;
    const can = (kind, ref = {}) => find(kind, ref) >= 0;
    function start(kind, ref = {}) {
      const i = find(kind, ref); if (i < 0) return false;
      if (kind === "dg") dgGame(i); else if (kind === "chart") chartGame(i); else matchGame();
      return true;
    }
    return { destroy() { clear(); el.innerHTML = ""; el.classList.remove("adg"); }, menu, can, start, hasGames: games.length > 0 };
  }

  global.AnyDafGames = { mount, _items: { verdicts, partyRounds, diagramSets } };
})(typeof window !== "undefined" ? window : globalThis);
