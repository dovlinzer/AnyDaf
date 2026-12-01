"""Speaker / role colouring for the Gemara, by rules (no API).

Each Gemara line (daf_text) is cut into sentences at Davidson's punctuation (. ? ! ;), and each
sentence gets one role:

  mishnah     the Mishnah (from Davidson's "MISHNA:" to "GEMARA:")
  source      a tannaitic source quoted in the Gemara (baraita, a quoted mishna, "X omer")
  verse       a verse in ״…״, introduced by כתיב / שנאמר / קרא …   (a span inside a sentence)
  question    a sentence ending in "?"
  challenge   an objection: מיתיבי, איתיביה, מתקיף, והא, והתניא, ורמינהו, or a "!" after a question
  answer      the sentences answering a question or challenge (the rest of its line and the next line)
  statement   an amora's teaching: "אמר רב X:", "X אמר:", אתמר
  story       a narrative: הוה עובדא, ההוא גברא, מעשה
  conclusion  תיובתא, תיקו, שמע מינה, הלכתא, קשיא
  (none)      the anonymous Gemara's connecting words

A tannaitic source runs on while its sentences still read as Hebrew (few Aramaic marker words),
since Davidson doesn't mark where a baraita ends.

Output: outline/voices/<Tractate>_<amud>.json = {line_no: [[from_word, to_word, role], ...]}, words
counted by whitespace in the line's Hebrew (as the site splits it).

  python voice_rules.py "Bava Kamma" 27b [Hullin 88a ...]     # write + print a review
  python voice_rules.py --test                                 # the 8 test amudim
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
TEXT = HERE / "daf_text"
OUT = HERE / "outline" / "voices"
TEST = [("Bava Kamma", "10b"), ("Bava Kamma", "27b"), ("Gittin", "56a"), ("Hullin", "88a"),
        ("Ketubot", "17a"), ("Kiddushin", "45b"), ("Menachot", "29b"), ("Sanhedrin", "37a")]

NIKUD = re.compile(r"[֑-ׇ]")


def bare(w):
    """A word without vowels, punctuation or quote marks ("וְהָתַנְיָא:" -> "והתניא")."""
    w = NIKUD.sub("", w).replace("ׇ", "")
    return re.sub(r"[^א-ת]", "", w)


def tokens(s):
    return [bare(w) for w in s.split()]


# Sentence-opening markers (bare words; a prefix ו/ד is allowed where noted by the regex).
CHALLENGE = re.compile(r"^(ו?מיתיבי|מתיב|איתיביה|איתיבוה|מתקיף|מתקפי|ו?רמינהו|ורמי|והא|והתניא|והתנן|ותו|"
                       r"ולטעמיך|קשיא|תיובתא)$")
SOURCE_IN = re.compile(r"^(ו?תניא|ד?תניא|תנו|תנא|ו?תנן|ד?תנן|תני|ת?נ?יא|כדתניא|כדתנן|דתנא|תנינא|ותנן|והתניא|והתנן|"
                       r"מתניתין|מתני|מתנינא)$")
STORY = re.compile(r"^(הוה|ההוא|ההיא|מעשה|ומעשה|הנהו|זימנא|יומא|אתא|אתו|אזל|כי)$")
CONCL = re.compile(r"^(תיובתא|תיקו|שמע|ש|והלכתא|הלכתא|והלכה|וקשיא|קשיא|ותיובתא)$")
# Aramaic narrative verbs that open a sentence of a story ("אזל שדר...", "נקטיה בידיה...").
NARRATIVE = {"אזל", "אזלו", "אזלא", "אתא", "אתו", "אתאי", "שדר", "שדריה", "שדרתה", "שדרינהו", "נפק", "נפקו",
             "נפקא", "קם", "קמו", "סבור", "נקטיה", "ערק", "פתחו", "בעו", "עייל", "עיילו", "שקל", "שקלה",
             "יתבו", "רהט", "חזייה", "חזא", "חזו", "תקע", "איקלע", "איקלעו", "אשכחיה", "אשכחינהו",
             "נח", "הדר", "אהדר", "צר", "אמטיוה", "שמע", "אגמריה", "ויצאו", "נכנס", "נכנסו", "יצא", "יצאו"}
SAY = re.compile(r"^(ו?אמר|אמרי|ואמרי|אמרו|ואמרו|אמר|אמרה|ד?אמר|אתמר|ואתמר|דאתמר|איתמר|ואיתמר|דאיתמר|"
                 r"מתני|מתנו|תרגמה|תרגמא|משני|מתרץ|שלח|שלחו|שדר|יתיב|אוקמה|אוקימנא)$")
# Words that mark a sentence as Aramaic (so it is not the baraita any more).
ARAMAIC = {"דאי", "מאי", "אי", "הא", "לאו", "נמי", "ליה", "להו", "ליהו", "קא", "קמ", "הוה", "הוו",
           "הכי", "היכי", "איכא", "ליכא", "בעי", "דהא", "התם", "הכא", "דקתני", "קתני", "דלמא",
           "אמאי", "מנלן", "מהו", "אמר", "אמרי", "בשלמא", "תינח", "אימא", "לימא", "איבעיא", "פשיטא",
           "טעמא", "מיהו", "דהוה", "קמשמע", "קשמע", "איהו", "איניש", "אינשי", "דכולי", "כולי", "עלמא",
           "דקאמר", "קאמר", "מילתא", "מילי", "דאמר", "דתנן", "דתניא", "תניא", "דידיה", "ביה", "סבר",
           "סברי", "קסבר", "מיבעי", "איבעי", "הוי", "דהוי", "לך", "קשיא", "שאני", "תרווייהו", "מיניה"}

# Davidson's English opens most Gemara moves with a fixed phrase; the line's first one names the
# role of its first Hebrew sentence when the Hebrew alone is unclear.
EN_ROLE = [(r"^(§\s*)?(The Gemara|The Sages|It is|We learned|Come and hear)?.{0,40}?\b(asks|inquires|asked)\b", "question"),
           (r"^(§\s*)?.{0,60}?\b(raised an objection|raises an objection|objects|challenges|raises a contradiction|raised a contradiction|refutes)\b", "challenge"),
           (r"^(§\s*)?.{0,40}?\b(answers|answered|explains|resolves)\b", "answer"),
           (r"^(§\s*)?(The Sages taught|It is taught|It was taught|We learned in a baraita|It is likewise taught|A tanna taught|Rabbi \w+ taught)", "source"),
           (r"^(§\s*)?.{0,30}?\b(concludes|conclusive refutation|shall stand unresolved|is the halakha)\b", "conclusion"),
           (r"^(§\s*)?.{0,40}?\b(relates|related|tells of|incident)\b", "story")]


# Davidson writes his own words (not bold) where the voice changes; the Talmud's words are bold. So each of
# his narrator phrases marks a turn, and how far into the line's bold words it falls says roughly where in
# the Hebrew the turn is. Each is snapped to the nearest sentence start.
CUES = [(r"The Gemara (?:asks|inquires|raises a dilemma|poses a question)|asked:|asks:", "question"),
        (r"The Gemara (?:raises an objection|challenges|raises a contradiction|refutes|rejects)|raised an objection|objects", "challenge"),
        (r"The Gemara (?:answers|responds|resolves|replies)|answered:|answers:", "answer"),
        (r"(?:The Sages taught|It is taught|It was taught|it is taught|is taught in (?:a|another) \*?baraita|"
         r"(?:We|we) learned in (?:a|another) \*?baraita|A tanna taught|taught a \*?baraita)", "source"),
        (r"The Gemara concludes|conclusive refutation|shall stand unresolved|The Gemara rules", "conclusion"),
        (r"The Gemara (?:relates|tells)|[Tt]here was an incident", "story"),
        (r"The Gemara (?:explains|clarifies|comments|notes|suggests|proves|cites|states|discusses|analyzes|returns|"
         r"continues|elaborates|says|infers|offers|interprets|resumes|now)|The mishna (?:teaches|states)", "gemara")]


def en_cues(en, sents, n_words):
    """{sentence index: role} from Davidson's narrator phrases in the line's English.

    The turn phrases ("The Gemara answers", "raises an objection") count only where Davidson writes them
    himself (not bold); a baraita's opening is often the Talmud's own words in bold ("The Sages taught"),
    so the source phrases are looked for in the whole text."""
    if not en or not sents:
        return {}
    words = []                                   # (word, bold) in order
    for p in re.split(r"(\*\*.*?\*\*)", en):
        b = p.startswith("**")
        words += [(w, b) for w in p.replace("**", "").split()]
    bold_total = sum(1 for _, b in words if b) or 1
    plain = " ".join(w for w, _ in words)
    starts = [a for a, *_ in sents]
    out = {}
    for pat, role in CUES:
        for m in re.finditer(pat, plain):
            k = len(plain[:m.start()].split())       # words before the phrase
            if role != "source" and k < len(words) and words[k][1]:
                continue                             # the Talmud's words, not Davidson's
            est = sum(1 for _, b in words[:k] if b) / bold_total * n_words
            si = min(range(len(starts)), key=lambda i: abs(starts[i] - est))
            if si not in out or out[si] == "gemara":
                out[si] = role
    return out


def en_role(en):
    e = re.sub(r"\*", "", en or "").strip()
    for pat, r in EN_ROLE:
        if re.search(pat, e[:120]):
            return r
    return None
VERSE_IN = re.compile(r"^(ו?כתיב|ד?כתיב|ודכתיב|שנאמר|ושנאמר|שנא|קרא|דקרא|וקרא|אמר|דכתיב|כדכתיב|"
                      r"ת?ל|תלמוד|וכתוב|הכתוב|כתוב|אומר|דאמר|ואומר|דרש|דרשינן|ונאמר|נאמר|כדכתיב)$")
AMORA = {"רב", "רבא", "אביי", "רבה", "רבינא", "מר", "שמואל", "עולא", "אמימר", "רבנא"}
SPEAKER_TITLES = {"רב", "רבי", "רבן", "מר", "רבה", "רבא", "אביי", "שמואל", "רבינא", "עולא", "לוי", "רבנן",
                  "רבה", "ריש", "חזקיה", "זעירי", "חזקיה", "אמימר"}


def sentences(he):
    """Cut a line into sentences at . ? ! ; -> [(word_from, word_to, text, end_mark)]."""
    ws = he.split()
    out, start = [], 0
    for i, w in enumerate(ws):
        m = re.search(r"[.?!;](?=[״\"'”’)\]]*$)", w)
        if m or i == len(ws) - 1:
            out.append((start, i + 1, " ".join(ws[start:i + 1]), m.group(0) if m else ""))
            start = i + 1
    return out


def aramaic_score(toks):
    return sum(1 for t in toks if t in ARAMAIC or (t.startswith("ד") and t[1:] in ARAMAIC))


def opens(toks):
    """The words before the first colon-ending word: the sentence's attribution ("אמר רב פפא")."""
    return toks[:6]


def speech_after_colon(ws, a, b):
    """Index of the first word after the attribution's colon, inside [a, b)."""
    for i in range(a, min(b, a + 8)):
        if ws[i].rstrip("״\"").endswith(":"):
            return i + 1
    return None


def classify(toks, end, raw):
    """Role of one sentence on its own, before context."""
    t0 = toks[0] if toks else ""
    head = toks[:3]
    if any(CHALLENGE.match(t) for t in head[:1]) or (len(toks) > 1 and toks[1] in ("מיתיבי", "מתיב", "איתיביה", "מתקיף")):
        return "challenge"
    if any(CONCL.match(t) for t in head[:1]) and (t0 != "שמע" or (len(toks) > 1 and toks[1].startswith("מינ"))):
        if not (t0 == "קשיא" and end == "?"):
            return "conclusion"
    if end == "?":
        return "question"
    if SOURCE_IN.match(t0) or (len(toks) > 2 and toks[2] in ("אומר", "אומרים") and toks[0] in SPEAKER_TITLES) \
            or (len(toks) > 1 and toks[1] in ("אומר", "אומרים")):
        return "source"
    if t0 in NARRATIVE and end != "?":
        return "story"
    if STORY.match(t0) and t0 in ("הוה", "ההוא", "ההיא", "מעשה", "ומעשה", "הנהו"):
        if t0 != "הוה" or (len(toks) > 1 and toks[1] in ("עובדא", "קאזיל", "יתיב", "קאי", "ליה")):
            return "story"
    # a statement needs a named speaker ("אמר רב פפא", "שמואל אמר", "איתמר"); "אמר ליה" alone is dialogue
    named = t0 in SPEAKER_TITLES or (len(toks) > 1 and toks[1] in SPEAKER_TITLES) \
        or t0 in ("אתמר", "ואתמר", "דאתמר", "איתמר", "ואיתמר", "דאיתמר", "אמרי", "ואמרי")
    if named and (SAY.match(t0) or (len(toks) > 1 and SAY.match(toks[1]))
                  or any(t in ("אמר", "אמרי") for t in toks[1:5])):
        return "statement"
    return None


def verse_spans(ws, a, b):
    """״…״ spans inside [a, b) that a verse-introducing word precedes (within two words)."""
    out, i = [], a
    while i < b:
        if "״" in ws[i][:2] or ws[i].startswith("״"):
            j = i
            while j < b and not (ws[j].rstrip(".,:;?!–").endswith("״") and (j > i or ws[j].count("״") >= 2)):
                j += 1
            j = min(j, b - 1)
            before = [bare(w) for w in ws[max(a, i - 2):i]]
            if any(VERSE_IN.match(x) for x in before):
                out.append((i, j + 1))
            i = j + 1
        else:
            i += 1
    return out


def amud_roles(lines, st):
    """lines: [(n, he, en)] in order; st carries state between amudim. Returns {n: [[from,to,role]]}."""
    res = {}
    in_mishnah, answer_left, in_source = st.get("m", False), st.get("a", 0), st.get("s", False)
    in_story = st.get("n", False)
    for n, he, en in lines:
        mk = re.sub(r"[*\s]", "", en or "")[:6]
        if mk == "MISHNA":
            in_mishnah = True
        elif mk == "GEMARA":
            in_mishnah = False
        ws = he.split()
        spans = []
        if in_mishnah:
            spans.append([0, len(ws), "mishnah"])
            # the Gemara may start mid-line ("גְּמָ׳") — Davidson starts a new line for it, so no split here
            res[n] = spans
            in_source = in_story = False
            continue
        answer_here = answer_left > 0
        hint = en_role(en)
        e0 = re.sub(r"[*§\s]+", " ", en or "").strip()
        if in_source and (e0.startswith("The Gemara") or hint not in (None, "source")):
            in_source = False
        if in_story and (e0.startswith("The Gemara") or hint not in (None, "story")):
            in_story = False
        sents = sentences(he)
        cues = en_cues(en, sents, len(ws))
        pair = None                  # the role an "אילימא ..." sentence passes to its "אלא ..." half
        for si, (a, b, raw, end) in enumerate(sents):
            toks = tokens(raw)
            role = classify(toks, end, raw)
            t0 = toks[0] if toks else ""
            # fixed forms the Gemara uses, decided before anything else:
            # "ואיבעית אימא" gives a second answer; "?!" is rhetorical, a challenge (with the "והא ..." after it);
            # "אילימא ... / אלא ..." tests both readings of one case, so its two halves share one role
            forced = None
            if t0 in ("איבעית", "ואיבעית", "אבעית", "ואבעית"):
                forced = "answer"
            elif raw.rstrip().rstrip("״\"'").endswith("?!"):
                forced = "challenge"
            elif t0 in ("אילימא", "אי") and si + 1 < len(sents) and tokens(sents[si + 1][2])[:1] == ["אלא"]:
                forced = pair = "answer" if (answer_here or (spans and spans[-1][2] in ("question", "challenge"))) else "question"
            elif t0 == "אלא" and pair:
                forced, pair = pair, None
            if forced:
                in_source = in_story = False
                spans.append([a, b, forced])
                if forced == "challenge":
                    answer_left, answer_here = 2, False
                else:
                    answer_here = forced == "answer" or answer_here
                continue
            # a short plain question ("היכי דמי?", "מאי טעמא?") stays a question whatever Davidson calls the move
            if role == "question" and len(toks) <= 4 and cues.get(si) == "challenge":
                cues.pop(si)
            if not role and any(SOURCE_IN.match(t) for t in toks[1:6]):
                role = "source"
            cue = cues.get(si)
            if cue:
                # Davidson marks a turn here: a baraita running before it has ended (a story ends only at
                # a real turn: he comments inside stories too)
                if cue == "gemara":
                    role = role if role in ("source", "question", "challenge", "statement", "conclusion") else None
                    if in_story and role is None:
                        role = "story"
                    elif role in (None, "statement") and answer_here:
                        role = "answer"
                elif cue == "source" and role == "challenge":
                    pass                     # "והא תניא: ..." is a challenge quoting a baraita, split below
                elif not (cue == "answer" and role in ("statement", "challenge")):
                    role = cue
                in_source = role == "source"
                in_story = role == "story" or (in_story and cue == "gemara")
                if role == "challenge":
                    c = speech_after_colon(ws, a, b)
                    rest = tokens(" ".join(ws[c:b])) if c else []
                    if c and c < b and len(rest) > 3 and (cue == "source" or aramaic_score(rest) <= 1):
                        spans += [[a, c, "challenge"], [c, b, "source"]]
                        in_source, answer_left, answer_here = True, 2, False
                        continue
                if role:
                    spans.append([a, b, role])
                    if role in ("question", "challenge"):
                        answer_left, answer_here = 2, False
                    elif role == "answer":
                        answer_here = True
                    continue
            # no turn marked: inside a tannaitic source the sentence is still the source (its own questions
            # and tannaim), unless an amora speaks or it reads as Aramaic
            amora = len(toks) > 1 and (toks[0] in AMORA or toks[1] in AMORA)
            if in_source and not amora and aramaic_score(toks) <= 1 and role != "challenge":
                spans.append([a, b, "source"]); continue
            if si == 0 and hint and role is None:
                role = hint
            # inside a story everything but a named sage's comment is the story, its dialogue too
            if in_story and role not in ("story", "source", "conclusion", "statement"):
                spans.append([a, b, "story"]); continue
            if role == "story":
                in_story = True
            elif role is None and in_story:
                role = "story"
            if role == "source":
                in_source = True
            elif role is None and in_source:
                role = "source" if aramaic_score(toks) == 0 and len(toks) > 2 else None
                if role is None:
                    in_source = False
            elif role is not None:
                in_source = False
            if role in ("question", "challenge"):
                # "!" right after a question is the Gemara pressing it: still the challenge
                answer_left = 2
                answer_here = False
                spans.append([a, b, role])
                # the source a challenge quotes ("מיתיבי: ..." / "מתיב רב כהנא, בן בג בג אומר: ...")
                if role == "challenge":
                    c = speech_after_colon(ws, a, b)
                    rest = tokens(" ".join(ws[c:b])) if c else []
                    if c and c < b and aramaic_score(rest) <= 1 and len(rest) > 3:
                        spans[-1] = [a, c, "challenge"]
                        spans.append([c, b, "source"])
                        in_source = True
                continue
            if role is None and end == "!" and spans and spans[-1][2] == "question":
                spans.append([a, b, "challenge"]); continue
            if role in (None, "statement") and (answer_here or (spans and spans[-1][2] in ("question", "challenge"))):
                role = "answer"
                answer_here = True
            if role:
                spans.append([a, b, role])
        # verses are spans on top of the sentence roles
        for a, b in verse_spans(ws, 0, len(ws)):
            spans = split_in(spans, a, b, "verse")
        res[n] = merge(spans)
        answer_left = max(0, answer_left - 1)
    st.update(m=in_mishnah, a=answer_left, s=in_source, n=in_story)
    return res


def split_in(spans, a, b, role):
    out = []
    for s, e, r in spans:
        if e <= a or s >= b:
            out.append([s, e, r]); continue
        if s < a: out.append([s, a, r])
        if e > b: out.append([b, e, r])
    out.append([a, b, role])
    return sorted(out)


def merge(spans):
    out = []
    for s, e, r in sorted(spans):
        if out and out[-1][2] == r and out[-1][1] == s:
            out[-1][1] = e
        else:
            out.append([s, e, r])
    return out


def tractate_order(book):
    am = json.loads((TEXT / f"{book}.json").read_text())["amudim"]
    key = lambda k: (int(re.match(r"\d+", k).group()), k[-1])
    return am, sorted(am, key=key)


def run(book, amud, show=True):
    am, order = tractate_order(book)
    # the Mishnah state carries over from earlier amudim
    st = {}
    for k in order:
        lines = [(s["n"], s["he"], s.get("en", "")) for s in am[k].get("segments", [])]
        res = amud_roles(lines, st)
        if k == amud:
            OUT.mkdir(parents=True, exist_ok=True)
            (OUT / f"{book.replace(' ', '_')}_{amud}.json").write_text(json.dumps(res, ensure_ascii=False))
            if show:
                review(book, amud, lines, res)
            return res


MARK = {"mishnah": "M", "source": "B", "verse": "V", "question": "Q", "challenge": "C", "answer": "A",
        "statement": "S", "story": "N", "conclusion": "X"}


def review(book, amud, lines, res):
    print(f"\n===== {book} {amud}")
    for n, he, _ in lines:
        ws = he.split()
        parts, i = [], 0
        for s, e, r in res.get(n, []):
            if s > i: parts.append(" ".join(ws[i:s]))
            parts.append(f"[{MARK[r]} " + " ".join(ws[s:e]) + "]")
            i = e
        if i < len(ws): parts.append(" ".join(ws[i:]))
        print(f"{n}: " + NIKUD.sub("", " ".join(parts)))


if __name__ == "__main__":
    args = sys.argv[1:]
    pairs = TEST if args == ["--test"] else list(zip(args[0::2], args[1::2]))
    for b, a in pairs:
        run(b, a)
