# Narration: the 2-minute cut (calm120)

Record each line as its own file, named by its id (`title.m4a`, `f1.m4a`, `s1.m4a` … `end.m4a`). A scene too short for its line slows down to fit, but the Features cards (the `f` lines) don't stretch: they last about 2 seconds, so say those briskly, or leave them out and the cards run silent. Read the end line slowly, a beat between the words, as they appear one by one.

- **title**: This is iTalmud: the Illustrated Talmud.
- **f1** (Features card): Study outline.
- **s1** (outline): Every daf comes with a study outline. Open a section to see its steps, and insights from the shiur.
- **s2** (summary): At the end, a summary of the whole daf, each point linked back to its section.
- **s3** (outline and daf page): Tap a section, and the daf page goes there. Tap a passage on the daf, and the outline follows.
- **f2** (Features card): Charts and illustrations.
- **s4** (chart): Charts set the cases side by side, with an icon for every ruling.
- **s5** (illustration): Illustrations draw each case, and how each opinion rules on it.
- **f3** (Features card): Terms, measures, sages. *(record again: the card now lists them in the video's order)*
- **terms** (key terms; also the 30-second Reference cut): Tap a key term for its definition and halakhic significance, along with how it is used on the daf. All key terms from the page appear in the glossary box and at the top of the outline.
- **measures** (measures; also the 30-second Reference cut): Click on a measure to see it on a scale, or a currency to see its buying power.
- *(s6, the old terms-and-measures line, is no longer used)*
- **s7** (sages): Tap a sage to meet him, and explore his teachers and students.
- **f4** (Features card): Quizzes and games.
- **s8** (quiz): Test yourself with a quiz on every daf. Each answer links to its place on the daf.
- **s9** (fill in the chart): Rebuild a chart, card by card.
- **s10** (term match): Or play term match: flip two cards to pair each term with its meaning.
- **f5** (Features card): Links to Tanakh, Shas and halakha.
- **s11** (links on the daf page): Every passage on the daf links to its sources: the verses in Tanakh, parallels in Shas, and rulings in the Rambam and Shulchan Arukh. Each one opens right on the page, in its context.
- **f6** (Features card): Word definitions.
- **s12** (words): And every word opens to its meaning, and its dictionary entry: Jastrow for the Gemara, and for a verse, Brown-Driver-Briggs.
- **end**: The Talmud. Explicated. Annotated. Illustrated. italmud dot com.

For the 1-minute cut, the first sentence of the terms line on its own:

- **terms_short** (1-minute cut): Tap a key term for its definition and halakhic significance, along with how it is used on the daf.

For the 30-second cuts, one line each for their opening cards (any length: the card waits for it):

- **topic_study** (opening card, 30-second Study): Study outlines, charts and illustrations.
- **topic_reference** (opening card, 30-second Reference): Terms, measures, sages, definitions.
- **topic_practice** (opening card, 30-second Practice): Quizzes and games.

Then:

```bash
python3 voice/import.py <folder> --edit calm120
```

```bash
npm run rendercalmv
```

To render only some cuts: `npm run rendercalmv -- calm30study calm30reference calm30practice`, or `npm run rendercalmv -- --skip calm120`.
