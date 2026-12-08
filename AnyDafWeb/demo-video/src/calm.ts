// The calm edits: built from one-feature takes (capture/beats.mjs) played at about 1x, one caption per feature.
// The camera follows the targets each take logged (src/beats.gen.json, from capture/collect.mjs).
import { Key, Scene } from "./cut";
import GEN from "./beats.gen.json";

type Gen = { dur: number; marks: number[]; focus: (number | string)[][] };
const G = GEN as Record<string, Gen>;

// rate: this beat's own speed (else the edit's); hold: seconds to hold its last frame
export type Beat = { image?: string; zoom?: [number, number]; origin?: string; dur?: number; voiceIn?: number; fadeIn?: number; textIn?: number; textOut?: number; capW?: number; capCenter?: boolean; kicker: string; caption: string; from?: number; to?: number; rate?: number; hold?: number; clip?: string; minW?: number };
export const BEATS: Record<string, Beat> = {
  outline:      { kicker: "Study Outline", caption: "Every daf has a study outline. Open a section for its steps and the shiur's insights." },
  summary:      { kicker: "Study Outline", caption: "A summary of the whole daf, each point linked to its section." },
  chart:        { kicker: "Charts & illustrations", caption: "Charts set the cases side by side, with an icon for each ruling." },
  illustration: { kicker: "Charts & illustrations", caption: "Illustrations draw each case, and how each opinion rules on it." },
  reference:    { kicker: "Terms, measures, sages", caption: "Tap a key term for its definition, or a measure to see it on a scale." },
  terms:        { kicker: "Terms, measures, sages", caption: "Tap a key term for its definition, its halakhic significance and how the daf uses it. Every key term is in the glossary and at the top of the outline.", minW: 700 },
  // the second half of the reference take: a measure on the scale, a coin's buying power
  measures:     { kicker: "Terms, measures, sages", caption: "Tap a measure to see it on a scale, or a coin to see its buying power.", clip: "C_reference", from: 6.4, to: 13.2 },
  sages:        { kicker: "Terms, measures, sages", caption: "Tap a sage to meet him, his teachers and his students." },
  quiz:         { kicker: "Quizzes & games", caption: "A quiz on every daf. Each answer links to its place on the daf." },
  fillchart:    { kicker: "Quizzes & games", caption: "Or rebuild a chart: drag each card to its place." },
  textsync:     { kicker: "Outline and Talmud in step", caption: "Tap a section, and the Gemara goes there, in Hebrew, English or both." },
  linesync:     { kicker: "Outline and Talmud in step", caption: "Tap a line of Gemara, and the outline follows." },
  dafsync:      { kicker: "Study Outline", caption: "Tap a section, and the daf page goes there. Tap a passage on the daf, and the outline follows." },
  memory:       { kicker: "Quizzes & games", caption: "Or play term match: flip two cards to pair each term with its meaning.", rate: 1.4 },
  links:        { kicker: "Links to Tanakh, Shas and Halakha", caption: "Every passage on the daf links to its sources: the verses in Tanakh, parallels in Shas, and rulings in Rambam and Shulchan Arukh. Each opens in place, in its context.", rate: 1.35 },
  xrefs:        { kicker: "Links to Tanakh, Shas and Halakha", caption: "Every line links to its sources: the verse in Tanakh, the parallels in Shas, Rambam and Shulchan Arukh." },
  dafpage:      { kicker: "Links to Tanakh, Shas and Halakha", caption: "On the daf page too, the sources in the margin. Tap a passage, and the outline goes there." },
  // a Gemara word (Jastrow), then a word from the verse the baraita quotes (BDB); a little slower than the rest
  // ---- round 2 (R_ takes, capture/round2.mjs): the feature clips ----
  r_open:   { kicker: "Study outline", caption: "Beside the daf, an outline of its sugyot. Open any section for its steps and the shiur's insights.", clip: "R_opening" },
  r_chart:  { kicker: "Charts", caption: "Charts set the cases side by side, with an icon for each ruling. Tap a heading and the Gemara goes there.", clip: "R_chart" },
  r_ill:    { kicker: "Illustrations", caption: "Illustrations draw each case, and how each opinion rules on it.", clip: "R_illustration" },
  r_dg1:    { kicker: "Sugya diagrams", caption: "A sugya diagram shows the shape of the argument: the positions, the challenges and defenses, and what stands.", clip: "R_diagrams" },
  r_dg2:    { kicker: "Sugya diagrams", caption: "Click any box, and its line lights up in the Gemara, or on the printed daf.", clip: "R_diagrams" },
  r_dg3:    { kicker: "Sugya diagrams", caption: "Each sugya gets the shape that fits it. Here, a question and the answers tried in turn.", clip: "R_diagrams" },
  r_lk1:    { kicker: "Links in the Gemara", caption: "Turn on Links in the text, and the Gemara itself links its sages, measures and terms.", clip: "R_links" },
  r_lk2:    { kicker: "Links in the Gemara", caption: "Tap a sage for his card, his teachers and his students.", clip: "R_links" },
  r_lk3:    { kicker: "Links in the Gemara", caption: "Tap a coin or a measure to see what it was worth, or how big it was.", clip: "R_links" },
  r_lk4:    { kicker: "Links in the Gemara", caption: "The links are on the printed daf too. Tap a term for its definition.", clip: "R_links" },
  r_words:  { kicker: "Every word", caption: "Right-click any word on the daf for its meaning and its dictionary entry: here, BDB at the verse being quoted.", clip: "R_words", hold: 0.8 },
  r_src1:   { kicker: "Every source", caption: "Dots beside a line show its sources. Each opens in place: here, Rambam in its chapter.", clip: "R_sources" },
  r_src2:   { kicker: "Every source", caption: "A source in Shas opens too, with a link to go to that daf.", clip: "R_sources" },
  r_listen: { kicker: "Listen", caption: "Listen to the shiur, and the Gemara follows the line being read. A section pill jumps ahead.", clip: "R_listen" },
  r_ly1:    { kicker: "Arrange the page", caption: "The outline, charts, illustrations and diagrams are separate tools. Switch each on or off.", clip: "R_layouts" },
  r_ly2:    { kicker: "Arrange the page", caption: "Or put the visuals in a panel of their own, beside the outline.", clip: "R_layouts" },
  r_ly3:    { kicker: "Arrange the page", caption: "Or put the daf at the center, with the study tools as windows to move and dock.", clip: "R_layouts" },
  r_quiz:   { kicker: "Quizzes & games", caption: "A quiz on every daf, with the reason behind each answer.", clip: "R_quiz" },
  r_fill:   { kicker: "Quizzes & games", caption: "Or rebuild a chart: drag each card to its place.", clip: "R_quiz" },
  r_res:    { kicker: "Resources", caption: "Articles, teshuvot and shiurim from the YCT Torah Library, for the daf you're on.", clip: "R_resources" },
  // ---- round 2: the 90-second overview (narrated; each caption is its narration line) ----
  o_open:   { kicker: "Study outline", caption: "Every daf opens with an outline: the sugya's logic, step by step, kept in step with the page.", clip: "R_opening" },
  o_chart:  { kicker: "Charts", caption: "Charts lay out who holds what, case by case.", clip: "R_chart" },
  o_ill:    { kicker: "Illustrations", caption: "Illustrations put the case in front of you.", clip: "R_illustration" },
  o_dg1:    { kicker: "Sugya diagrams", caption: "And sugya diagrams show the shape of the argument: the question, the answers, what stands and what falls.", clip: "R_diagrams" },
  o_dg2:    { kicker: "Sugya diagrams", caption: "Click any step, and the daf shows you where it's said.", clip: "R_diagrams" },
  o_links:  { kicker: "Links in the Gemara", caption: "Tap a sage to learn who he was. Tap a coin to see what it was worth. Right in the text.", clip: "R_links" },
  o_listen: { kicker: "Listen", caption: "Listen to the shiur, and the text follows along.", clip: "R_listen" },
  // ---- the daf at the center (A_ takes, capture/dafalone.mjs) ----
  p_print:  { kicker: "The daf", caption: "The printed daf. Its margins point to Tanakh, Shas, Rambam and Shulchan Arukh: the first hyperlinks.", clip: "", image: "stills/bm3a_print.jpg", zoom: [0.93, 1.02], dur: 7.6 },
  p_what:   { kicker: "The daf", caption: "But what if it *really were* hyperlinked?", clip: "", image: "stills/bm3a_print.jpg", zoom: [1.02, 1.3], origin: "50% 22%", dur: 4.6, textOut: 1.2, capW: 820 },
  l_reveal: { kicker: "The daf", caption: "Well, now it is.", clip: "B_linked", rate: 1.0, fadeIn: 1.2, textIn: 1.0, voiceIn: 1.1, capW: 820, capCenter: true },
  a_print:  { kicker: "The daf", caption: "The printed daf. Its margins point to Tanakh, Shas, Rambam and Shulchan Arukh: the first hyperlinks.", clip: "A_print", rate: 1.0 },
  // one caption box from here to the answer: the question fades out before the linked page dissolves in, the answer after
  a_what:   { kicker: "The daf", caption: "But what if it *really were* hyperlinked?", clip: "A_print", rate: 1.0, hold: 1.8, textOut: 1.2, capW: 820 },
  // the linked page dissolves in over the printed one
  a_reveal: { kicker: "The daf", caption: "Well, now it is.", clip: "A_print", rate: 1.0, fadeIn: 1.2, textIn: 1.0, voiceIn: 1.1, capW: 820, capCenter: true },
  a_page:   { kicker: "The daf", caption: "The daf we know, as printed: Gemara, Rashi and Tosafot, and beside each line, its sources.", clip: "A_page", rate: 1.1 },
  a_ein:    { kicker: "Ein Mishpat", caption: "Ein Mishpat, now as links: Rambam and Shulchan Arukh open right on the page, in Hebrew and English.", clip: "A_ein" },
  a_verse:  { kicker: "Torah Or", caption: "Torah Or: the verse the Gemara quotes, in its chapter, with its translation.", clip: "A_verse" },
  a_shas:   { kicker: "Mesoret HaShas", caption: "Mesoret HaShas: the parallel opens as its own daf, with the matching passage outlined.", clip: "A_shas" },
  a_shas2:  { kicker: "Mesoret HaShas", caption: "Or as text, from Sefaria.", clip: "A_shas" },
  a_tos:    { kicker: "Rashi & Tosafot", caption: "Even Rashi's and Tosafot's citations are links. See the very Gemara Tosafot is pointing to.", clip: "A_tosafot" },
  a_tos2:   { kicker: "Rashi & Tosafot", caption: "As the printed page, or as the text.", clip: "A_tosafot" },
  a_sage:   { kicker: "Sages", caption: "Tap a sage's name on the daf and see who he was, his teachers and his students.", clip: "A_links" },
  a_term:   { kicker: "Terms", caption: "Tap a halakhic term for what it means, and how this daf uses it.", clip: "A_links" },
  a_term2:  { kicker: "Terms", caption: "Every key term on the daf is in the glossary: what it means, and the role it plays on this daf.", clip: "A_links" },
  a_coin:   { kicker: "Weights, measures, coins", caption: "Tap a weight, a measure or a coin, and see it and how it was used in Talmudic times.", clip: "A_links" },
  a_outline:{ kicker: "Study tools", caption: "When you want more, the study tools open as windows. An outline of the sugya…", clip: "A_outline" },
  a_dock:   { kicker: "Study tools", caption: "…and the visuals: open one over the daf, or dock it beside the daf.", clip: "A_visuals" },
  a_chart:  { kicker: "Charts", caption: "Charts set the cases side by side, each ruling marked.", clip: "A_visuals" },
  a_ill:    { kicker: "Illustrations", caption: "Illustrations put the case in front of you.", clip: "A_visuals" },
  // two diagrams, simple then complex (capture/dafalone.mjs dgtwo)
  g_dg1:    { kicker: "Sugya diagrams", caption: "A simple sugya: two positions, each challenged and defended. Click a box, and its line lights up on the daf.", clip: "B_dgtwo" },
  g_dg1x:   { kicker: "Sugya diagrams", caption: "And sugya diagrams, which map every sugya. Some are simple: two positions, each challenged and defended.", clip: "B_dgtwo" },
  // a double-click on a line of the daf turns it over: the Hebrew with its English (capture/dafalone.mjs flip; 2026-12-04)
  b_flip:   { kicker: "The daf, translated", caption: "Double-click any line, and it turns over: the Hebrew, with its translation, or the English alone.", clip: "B_flip" },
  // the second half's quick recap of the linked daf
  t_reveal: { kicker: "The daf", caption: "The classic daf, fully linked: every source, word, term and sage, a tap away.", clip: "B_linked", rate: 1.0 },
  t_words:  { kicker: "The daf", caption: "Tap anything on the page, and it opens in place.", clip: "B_words" },
  // a word right-clicked on the printed daf (Jastrow), then a word of the verse the baraita quotes (BDB); Hullin 88a (capture/dafalone.mjs words)
  b_words:  { kicker: "Every word", caption: "Right-click any word for its meaning and its dictionary entry: Jastrow for the Gemara, BDB for a verse it quotes.", clip: "B_words" },
  g_dg2:    { kicker: "Sugya diagrams", caption: "Others are more complex. Here, one question and four answers: three rejected, one that stands.", clip: "B_dgtwo" },
  g_dg3:    { kicker: "Sugya diagrams", caption: "Click down a column: one answer, challenged three times and defended twice. The daf follows every step.", clip: "B_dgtwo" },
  // (2026-12-07) a box marks just its words; Color the sugya; Build the sugya; print and export
  b_dgc1:   { kicker: "Sugya diagrams", caption: "Click a box, and just its words light up on the daf: the challenge, then the answer that meets it.", clip: "B_dgcolor" },
  b_dgc2:   { kicker: "Sugya diagrams", caption: "Color the sugya marks every step at once, each in its box's color: the whole argument, mapped on the daf.", clip: "B_dgcolor" },
  r_dgc1:   { kicker: "Sugya diagrams", caption: "Click a box, and just its words light up in the Gemara: the challenge, then the answer that meets it.", clip: "R_dgcolor" },
  r_dgc2:   { kicker: "Sugya diagrams", caption: "Color the sugya marks every step at once, each in its box's color.", clip: "R_dgcolor" },
  r_dgc3:   { kicker: "Sugya diagrams", caption: "The same colors run across the printed daf.", clip: "R_dgcolor" },
  r_fillin: { kicker: "Charts", caption: "Every chart has its own game: tap Fill it in, and rebuild it right where it is.", clip: "R_play" },
  r_buildit:{ kicker: "Sugya diagrams", caption: "Build it turns any diagram into a game: drag each piece of the Gemara into its box.", clip: "R_play" },
  b_buildit:{ kicker: "Sugya diagrams", caption: "Build it turns any diagram into a game: drag each piece of the Gemara into its box.", clip: "B_play" },
  b_play:   { kicker: "Interactive", caption: "Every chart and diagram comes alive. Build it puts the sugya together, piece by piece.", clip: "B_play" },
  b_fill:   { kicker: "Interactive", caption: "Fill it in rebuilds the chart.", clip: "B_play" },   // (2026-12-07) its own line, from the turn to the chart
  r_play:   { kicker: "Quizzes & games", caption: "Every chart and sugya diagram has its own game, right where it is: Fill it in, or Build it.", clip: "R_play" },
  r_build:  { kicker: "Quizzes & games", caption: "Build the sugya: drag each piece of the Gemara into its box in the diagram.", clip: "R_build" },
  r_pr1:    { kicker: "Print and export", caption: "Print an amud, a daf, or up to three, with just what you want: the outline, the visuals, the Gemara, the shiur.", clip: "R_print" },
  r_pr2:    { kicker: "Print and export", caption: "As a PDF, a Word file you can edit, or PowerPoint slides.", clip: "R_print" },
  r_pr3:    { kicker: "Print and export", caption: "Or just one chart, illustration or sugya diagram, for a worksheet or a slide.", clip: "R_print" },
  a_dg1:    { kicker: "Sugya diagrams", caption: "And every sugya, mapped: its positions, challenges and defenses.", clip: "A_visuals" },
  a_dg2:    { kicker: "Sugya diagrams", caption: "Click down a column, and the daf follows, line by line, each step in its own color.", clip: "A_visuals", rate: 1.1 },
  words:        { kicker: "Word Definitions", caption: "Right-click a line on the daf, then tap any word for its meaning and its entry in the dictionary: Jastrow for the Gemara, BDB for a verse.", rate: 1.2, hold: 0.8 },
};

// ---------- the camera, from a take's targets ----------
const TALL_ASPECT = 1080 / (1920 - 360);   // the 9:16 video window under the caption
const MOVE = 0.9;                          // seconds the camera takes to reach a new target
function frame(r: number[], fmt: "wide" | "tall", minW = 1000): Omit<Key, "t"> {
  const [x, y, w, h] = r, cx = x + w / 2, cy = y + h / 2;
  if (fmt === "wide") {
    const cw = Math.max(w * 1.15, h * (16 / 9) * 1.05, minW);
    return cw > 1450 ? { x: 800, y: 450, w: 1600 } : { x: cx, y: cy, w: cw };
  }
  // 9:16: keep the text readable on a phone; a wide target is cut, a tall one is shown from its top
  const cw = Math.min(620, Math.max(500, w * 1.06)), visH = cw / TALL_ASPECT;
  const fx = w * 1.06 <= cw ? cx : x < 60 ? x + cw / 2 - 10 : cx;
  const fy = h * 1.04 <= visH ? cy : y + visH / 2 - 10;
  return { x: fx, y: fy, w: cw };
}
function camera(clip: string, fmt: "wide" | "tall", minW?: number): Key[] {
  const fs = (G[clip]?.focus || []).filter((f) => f.length < 6 || f[5] === fmt);
  const keys: Key[] = [];
  fs.forEach((f, i) => {
    const [t, ...r] = f as number[], k = frame(r.slice(0, 4), fmt, minW);
    if (i === 0) { keys.push({ t: 0, ...k }); return; }
    keys.push({ ...keys[keys.length - 1], t: Math.max(t, keys[keys.length - 1].t + 0.01) }, { t: t + MOVE, ...k });
  });
  return keys.length ? keys : [{ t: 0, x: 800, y: 450, w: 1600 }];
}

// 16:9: hold the whole screen until `at` (seconds of the take), then move in to wherever the take's camera is by then
function openWide(keys: Key[], at: number): Key[] {
  const FULL = { x: 800, y: 450, w: 1600 }, k = [...keys].reverse().find((x) => x.t <= at + MOVE) || keys[0];
  return [{ t: 0, ...FULL }, { t: at, ...FULL }, { t: at + MOVE, x: k.x, y: k.y, w: k.w }, ...keys.filter((x) => x.t > at + MOVE)];
}

// name, or name@from-to to play only part of the take, or name@a-b,c-d to play two parts of it (cut together);
// a trailing "|wide" starts the scene on the whole screen (16:9) and moves in a second later
// take: another recording of the same take (A_print -> B_print), its times shifted by the difference of the two takes' first marks
export const beatScene = (spec0: string, rate: number, take?: string): Scene => {
  const [spec, opt] = spec0.split("|"), [name, part] = spec.split("@");
  const b = { ...BEATS[name] };
  let clip = b.clip || "C_" + name, shift = 0;
  if (take && /^A_/.test(clip) && G[take + clip.slice(1)]) {
    const alt = take + clip.slice(1); shift = (G[alt].marks[0] ?? 0) - (G[clip].marks[0] ?? 0); clip = alt;
  }
  const g = G[clip];
  // a part may carry its own speed: "47.9-54.6*1.7"
  const partRate: (number | undefined)[] = [];
  const parts = part ? part.split(",").map((x, i) => { const [span, pr] = x.split("*"); partRate[i] = pr ? Number(pr) : undefined;
    return span.split("-").map((v) => Math.max(0, Number(v) + shift)); }) : [[b.from ?? 0.3, b.to ?? Math.max(1, (g?.dur || 8) - 0.15)]];
  if (name === "reference" && parts.length === 1 && parts[0][1] < 6.5) b.caption = "Tap a key term for its definition.";
  if (name === "terms" && parts.length === 1 && parts[0][1] < 10) b.caption = "Tap a key term for its definition, its halakhic significance and how the daf uses it.";
  // a glimpse (under 4 s of the take): a caption short enough to read in that time
  if (name === "chart" && parts.length === 1 && parts[0][1] - parts[0][0] < 4) b.caption = "Charts set the cases side by side.";
  if (b.image) {   // a still: one segment of its own length
    return { clip, kicker: b.kicker, caption: b.caption, image: b.image, zoom: b.zoom, origin: b.origin, segs: [{ from: 0, to: b.dur ?? 5, rate: 1 }], wide: [], tall: [],
      ...(b.textOut ? { textOut: Math.round(b.textOut * 30) } : {}), ...(b.capW ? { capW: b.capW } : {}) } as Scene;
  }
  const r = b.rate ?? rate, to = parts[parts.length - 1][1];
  return {
    clip, kicker: b.kicker, caption: b.caption, ...(b.fadeIn ? { fadeIn: Math.round(b.fadeIn * 30) } : {}), ...(b.textIn ? { textIn: Math.round(b.textIn * 30) } : {}), ...(b.textOut ? { textOut: Math.round(b.textOut * 30) } : {}), ...(b.capW ? { capW: b.capW } : {}), ...(b.capCenter ? { capCenter: true } : {}), ...(b.voiceIn != null ? { voiceIn: b.voiceIn } : {}),
    segs: [...parts.map(([from, t], i) => ({ from, to: t, rate: partRate[i] ?? r })),
      // a hold: the last frame, played very slowly
      ...(b.hold ? [{ from: to - 0.03, to, rate: 0.03 / b.hold }] : [])],
    wide: opt === "wide" ? openWide(camera(clip, "wide", b.minW), parts[0][0] + 1.0) : camera(clip, "wide", b.minW), tall: camera(clip, "tall"),
  };
};

// features: a Features card before each feature; endPad: with narration, the end card holds this long after the end line
// topic: a card after the title naming what this cut shows (the 30-second cuts each show one part of the whole)
// words: the end card's three words (default: Explicated. Annotated. Illustrated.)
export type Edit = { scenes: Scene[]; titleS: number; endS: number; features?: boolean; endPad?: number; topic?: string; words?: string[] };
const edit = (names: string[], rate: number, titleS = 2.6, endS = 5.6, features = false, endPad?: number, topic?: string, take?: string): Edit => ({ scenes: names.map((n) => beatScene(n, rate, take)), titleS, endS, features, endPad, topic });

export const CALM: Record<string, Edit> = {
  // about two minutes: every feature, each introduced by the Features card
  calm120: edit(["outline", "summary@0.8-11.6", "dafsync@1.0-10.6", "chart@0.8-10.6", "illustration", "terms@1.5-8.6,11.2-16.9", "measures", "sages", "quiz@0.5-16.3", "fillchart@0.3-5.6", "memory@0.5-14.0", "links@0.3-19.2", "words"], 1.25, 2.6, 5.6, true),
  calm90: edit(["outline", "summary@0.8-11.6", "chart@0.8-11.6", "illustration", "reference", "sages", "quiz@0.5-16.3", "textsync", "dafpage", "words"], 1.25),
  // the short cuts are trimmed so each scene runs about as long as its narrated line
  calm60: edit(["outline", "chart@0.8-7.8", "illustration", "terms@1.5-8.2", "sages@1.5-11.6", "quiz@1.2-14.0", "links@0.3-19.2", "words@0.6-7.4,9.6-14.4|wide"], 1.2, 2.6, 5.6, false, 0.8),
  // three 30-second cuts, each with its own features
  calm30study: edit(["outline", "chart@0.8-7.8", "illustration"], 1.2, 2.2, 5.0, false, 0.8, "Study Outlines,\nCharts and Illustrations"),
  calm30reference: edit(["terms@1.5-8.6,11.2-16.9", "measures", "sages@1.5-9.6", "words@0.6-7.4,9.6-14.4|wide"], 1.25, 2.2, 5.0, false, 0.8, "Terms, Measures,\nSages, Definitions"),
  calm30practice: edit(["quiz@1.2-13.6", "fillchart@0.3-5.6", "memory@2.2-14.0"], 1.3, 2.2, 5.0, false, 0.8, "Quizzes and Games"),
};

// ---- round 2: the feature clips (30–60 s each), ending on "Illustrated. Interactive. In reach." ----
export const REACH = ["Illustrated.", "Interactive.", "In reach."];
const clip = (names: string[], topic: string, rate = 1.15, take?: string): Edit => ({ ...edit(names, rate, 2.2, 5.0, false, 0.8, topic, take), words: REACH });
export const FEATURE_CLIPS: Record<string, Edit> = {
  f1study:     clip(["r_open@0.3-3.6,10.2-24.6", "r_chart@0.5-16.0", "r_fillin@2.0-14.6", "r_ill@0.5-8.3", "r_dg1@0.3-11.0"], "Study Outlines,\nCharts and Illustrations"),
  f2diagrams:  clip(["r_dg1@0.3-10.9", "r_dgc1@1.0-12.6", "r_dgc2@12.6-22.3", "r_dgc3@22.3-28.3", "r_dg3@24.0-33.1", "r_buildit@19.8-32.0"], "Sugya Diagrams"),
  f3links:     clip(["r_lk1@0.3-11.4", "r_lk2@11.4-23.2", "r_lk3@23.2-29.0", "r_lk4@29.0-40.1"], "Sages, Measures and Terms,\nRight in the Gemara"),
  f4words:     clip(["r_words@0.5-13.7", "r_src1@0.3-12.4", "r_src2@12.4-23.1"], "Every Word,\nEvery Source"),
  f5listen:    clip(["r_listen@0.5-20.2"], "Learn Along\nwith the Shiur"),
  f6layouts:   clip(["r_ly1@0.3-17.8", "r_ly2@17.8-32.5", "r_ly3@32.5-60.4"], "Arrange the Page\nYour Way", 1.3),
  f7practice:  clip(["r_quiz@0.3-14.3", "r_fill@14.3-25.4", "r_build@6.0-23.4*1.2", "r_play@2.0-15.2,19.8-36.0*1.5", "r_res@0.5-11.3"], "Quizzes, Games\nand Resources"),
  f8print:     clip(["r_pr1@1.8-16.2", "r_pr2@16.2-23.4", "r_pr3@23.4-32.0"], "Print and Export"),
};
Object.assign(CALM, FEATURE_CLIPS);
// sugya diagrams, simple then complex, on the daf-at-the-center layout (author, 2026-12-03)
CALM.diagrams2 = clip(["g_dg1@0.3-12.4", "g_dg2@12.4-22.6", "g_dg3@22.6-37.2*1.4", "b_dgc1@1.6-12.8", "b_dgc2@12.8-25.4", "b_buildit@21.0-38.5"], "Sugya Diagrams,\nSimple and Complex");
// the overview: voice lines title, s1..s7, end (voice/overview/SCRIPT.md); public/voice/overview
CALM.overview = { ...edit(["o_open@0.3-3.6,10.2-21.0", "o_chart@0.5-11.5", "o_ill@0.5-8.3", "o_dg1@0.3-10.9", "o_dg2@10.9-23.8", "o_links@11.4-20.6,23.2-29.0", "o_listen@4.5-20.2"], 1.15, 2.6, 5.6, false, 0.8), words: REACH };

// ---- the daf at the center: about two minutes, the classic page fully linked, then the tools as windows ----
CALM.dafcenter = clip(["a_print@1.8-6.6", "a_what@6.6-10.1", "a_reveal@10.4-16.4", "a_ein@0.3-7.0,9.0-22.5", "a_verse@0.3-9.3", "a_shas@0.3-11.3", "a_shas2@11.3-15.4",
  "a_tos@0.3-11.7", "a_tos2@11.7-15.7", "a_sage@0.3-16.5", "a_term@16.5-25.2", "a_coin@25.2-29.7",
  "a_outline@1.0-9.7", "a_dock@0.5-8.5", "a_chart@8.5-18.4", "a_ill@18.4-29.5", "a_dg1@29.5-35.5", "a_dg2@35.5-62.2"], "The Classic Daf,\nFully Linked", 1.3);
// the video uses the B_ takes, the daf zoomed in further (B_ takes: capture/dafalone.mjs with DA_ZOOM=2.5 DA_PREFIX=B)
const DAFCENTER = ["p_print", "p_what", "l_reveal@6.7-12.4", "a_ein@0.3-13.2", "a_verse@0.3-9.3", "a_shas@0.3-11.3", "a_shas2@11.7-15.4",
  "a_tos@0.3-9.9", "a_tos2@12.0-15.7", "a_sage@0.3-16.5", "a_term@16.5-29.9", "a_term2@29.9-43.4", "a_coin@43.4-48.0",
  "a_outline@1.0-9.7", "a_dock@0.5-8.5", "a_chart@8.5-18.4", "a_ill@18.4-29.5", "a_dg1@29.5-35.5", "a_dg2@35.5-47.9,47.9-54.6*1.7"];
// (2026-12-03) two terms, the B_links take re-recorded: the second term is narrated by its own line, "term2"
CALM.dafcenter = clip(DAFCENTER, "The Classic Daf,\nFully Linked", 1.3, "B");   // chosen: the daf at 250% (author, 2026-12-03)
// second version: the diagrams part from the two-diagram take (simple, then complex), narrated s17-s19
// (2026-12-04) plus a word lookup (Jastrow, then BDB), and the links reordered: word, terms, sage, coin
const at = (n: string) => DAFCENTER.find((b) => b.startsWith(n + "@"))!;
CALM.dafcenter2 = clip([...DAFCENTER.slice(0, 9), "b_flip@0.3-17.7", "b_words@0.3-16.3*1.15", at("a_term"), at("a_term2"), at("a_sage"), at("a_coin"),
  ...DAFCENTER.slice(13, -2), "g_dg1x@0.3-12.4", "g_dg2@12.4-22.6", "g_dg3@22.6-37.2*1.4", "b_dgc2@12.8-25.4", "b_play@1.5-20.5*1.5", "b_fill@21.8-40.0*1.5"], "The Classic Daf,\nFully Linked", 1.3, "B");

// (2026-12-04) the second version in two halves: the linked daf alone, and the study tools with a quick recap of the daf first
CALM.dafcenterLinked = clip([...DAFCENTER.slice(0, 9), "b_flip@0.3-17.7", "b_words@0.3-16.3*1.15", at("a_term"), at("a_term2"), at("a_sage"), at("a_coin")], "The Classic Daf,\nFully Linked", 1.3, "B");
CALM.dafcenterTools = clip(["t_reveal@6.7-12.4", "t_words@2.6-9.0", ...DAFCENTER.slice(13, -2), "g_dg1x@0.3-12.4", "g_dg2@12.4-22.6", "g_dg3@22.6-37.2*1.4", "b_dgc2@12.8-25.4", "b_play@1.5-20.5*1.5", "b_fill@21.8-40.0*1.5"],
  "The Study Tools,\nAround the Daf", 1.3, "B");

