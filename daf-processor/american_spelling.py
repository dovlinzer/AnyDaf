"""American spelling, everywhere readers see our English (author's rule, 2026-12-02).

The outline and diagram passes ask for it (RULE, spliced into their prompts) and flag what slips through
(british(text) in check_output / check). The site's own text (app.html, the renderer, the guide) follows the
same rule. Not for Sefaria's text (the Gemara's translation, sages' bios), which we show as Sefaria has it.
"""
import re

# British form (lower case, whole word) -> American. Words that are only British in some senses
# (practise/practice, storey/story, metre in poetry) are left out, as are proper names (Tyre) and "spelt" (a grain).
BRITISH = {
    "colour": "color", "colours": "colors", "coloured": "colored", "colouring": "coloring", "colourful": "colorful",
    "centre": "center", "centres": "centers", "centred": "centered", "centring": "centering", "re-centre": "re-center",
    "favour": "favor", "favours": "favors", "favoured": "favored", "favourable": "favorable", "favourite": "favorite",
    "honour": "honor", "honours": "honors", "honoured": "honored", "honouring": "honoring", "honourable": "honorable",
    "labour": "labor", "labourer": "laborer", "labourers": "laborers",
    "neighbour": "neighbor", "neighbours": "neighbors", "neighbouring": "neighboring",
    "behaviour": "behavior", "behaviours": "behaviors", "rumour": "rumor", "humour": "humor", "endeavour": "endeavor",
    "odour": "odor", "flavour": "flavor", "vigour": "vigor", "rigour": "rigor", "fervour": "fervor", "splendour": "splendor",
    "defence": "defense", "defences": "defenses", "offence": "offense", "offences": "offenses", "pretence": "pretense",
    "licence": "license", "licences": "licenses",
    "analyse": "analyze", "analysed": "analyzed", "analyses": "analyzes", "analysing": "analyzing",
    "organise": "organize", "organised": "organized", "organising": "organizing", "organisation": "organization",
    "recognise": "recognize", "recognised": "recognized", "recognising": "recognizing",
    "realise": "realize", "realised": "realized", "realising": "realizing",
    "summarise": "summarize", "summarised": "summarized", "summarising": "summarizing",
    "emphasise": "emphasize", "emphasised": "emphasized", "emphasising": "emphasizing",
    "apologise": "apologize", "criticise": "criticize", "criticised": "criticized", "characterise": "characterize",
    "characterised": "characterized", "categorise": "categorize", "prioritise": "prioritize", "minimise": "minimize",
    "maximise": "maximize", "legitimise": "legitimize", "standardise": "standardize",
    "cancelled": "canceled", "cancelling": "canceling", "cancellable": "cancelable",
    "labelled": "labeled", "labelling": "labeling", "modelled": "modeled", "modelling": "modeling",
    "travelled": "traveled", "travelling": "traveling", "traveller": "traveler", "travellers": "travelers",
    "fulfil": "fulfill", "fulfils": "fulfills", "fulfilment": "fulfillment", "enrol": "enroll", "skilful": "skillful",
    "judgement": "judgment", "judgements": "judgments", "acknowledgement": "acknowledgment",
    "catalogue": "catalog", "dialogue": "dialog" , "programme": "program", "programmes": "programs",
    "grey": "gray", "greyish": "grayish", "whilst": "while", "amongst": "among",
    "towards": "toward", "afterwards": "afterward", "learnt": "learned", "dreamt": "dreamed", "spilt": "spilled",
    "metre": "meter", "metres": "meters", "litre": "liter", "litres": "liters", "centimetre": "centimeter",
    "centimetres": "centimeters", "kilometre": "kilometer", "kilometres": "kilometers", "fibre": "fiber",
    "theatre": "theater", "sceptic": "skeptic", "sceptical": "skeptical", "mould": "mold", "plough": "plow",
    "ploughing": "plowing", "ploughed": "plowed", "jewellery": "jewelry", "ageing": "aging", "cheque": "check",
    "manoeuvre": "maneuver", "draught": "draft", "kerb": "curb", "gaol": "jail", "tyre": "tire",
}
# "dialogue" and "towards"/"afterwards" are common in American writing too; they are listed so the site
# is consistent, not because they are wrong.
_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, BRITISH), key=len, reverse=True)) + r")\b", re.I)

RULE = ("- American spelling throughout: color, center, honor, neighbor, defense, analyze, recognize, "
        "canceled, labeled, judgment, gray, toward. Never the British forms (colour, centre, honour, defence, "
        "analyse, cancelled, judgement, grey, towards).")


def british(text: str) -> dict:
    """British spellings in text: {word as written: count}. Skips "Tyre" the city (capitalised, not 'tyre')."""
    found = {}
    for m in _RE.finditer(text or ""):
        w = m.group(0)
        if w == "Tyre":
            continue
        found[w] = found.get(w, 0) + 1
    return found


def americanize(text: str) -> str:
    """Replace British spellings with American, keeping an initial capital."""
    def sub(m):
        w = m.group(0)
        if w == "Tyre":
            return w
        a = BRITISH[w.lower()]
        return a[0].upper() + a[1:] if w[0].isupper() else a
    return _RE.sub(sub, text or "")
