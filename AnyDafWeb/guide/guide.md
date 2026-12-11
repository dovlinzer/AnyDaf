<!-- The in-site Help panel's text. Kept in step with the Claude Doc "Illustrated Talmud: User's Guide (draft)"
     (https://claude.ai/artifact/KLFUcaXkAgkHTysDF8EDwp), less its Appendix. [[show:x]] = a "Show me" button
     that runs the action x in app.html's HELP_SHOW. Built into the site by build_prototype.py (build_help.py). -->

@group Start here: getting-started, things-you-might-miss
@group Studying the daf: outline-charts-and-illustrations, sugya-diagrams, arranging-the-page, key-terms-sages-and-measures, the-text-side, dictionaries-and-cross-references
@group More: shiur-and-resources, quizzes-games, printing-and-exporting, settings, hebrew-phones-and-shortcuts
@howto Look up a word -> dictionaries-and-cross-references--word-lookup
@howto Listen to the shiur -> shiur-and-resources--listening-to-the-shiur
@howto Put the daf in the middle -> arranging-the-page--the-daf-at-the-center
@howto See where a line is cited -> dictionaries-and-cross-references--margin-sources
@howto See just the charts and pictures -> arranging-the-page--choosing-your-tools
@howto Find out who a sage was -> key-terms-sages-and-measures--sages
@howto See a sugya's structure on the daf -> sugya-diagrams--color-the-sugya
@howto Print or export the daf -> printing-and-exporting--the-print-button
@howto See a line in English on the daf -> the-text-side--english-on-the-daf

## Getting started

> What's on the screen, and how to choose a daf.

The Illustrated Talmud puts study tools for the daf beside the daf itself: an outline of the sugya's logic, charts, illustrations and sugya diagrams that show each sugya's shape, with key terms and the Sages linked throughout. You choose which tools to see. Next to it you can show the printed Vilna page, the Gemara text with translation, or the written shiur, and you can listen to the shiur while you read.

![The outline beside the Gemara, on Bava Metzia 3](img/overview.png)

*Follow along on the example daf:* [[show:example|Open Bava Metzia 3]]

*New to the site?* [[show:tour|Take the tour]] for a step-by-step look at each part of the page.

**The screen at a glance**

- **Top bar:** the daf menu with ‹ ›, the book button (a menu of Quizzes & Games, Key terms, Sages, Measures and Resources), the gear (Settings), and ? (Help: the user's guide, the tour and the walkthroughs). The daf picker lists each daf's outline versions.
- **Study tools side:** switches for Outline, Charts, Illustrations and Sugya diagrams, then the daf's title and a one-sentence summary, Open all / Collapse all, and the tools you've chosen.
- **Text side:** a header with Daf / Gemara / Shiur, its own masechet, daf and amud pickers, ‹ › to turn the page, and Daf Yomi; the shiur's section pills show under it with the shiur. Under that is the text, and at its foot the Listen button.

**Choosing a daf** [[show:picker]]

- The bar's daf menu lists the dafim that have an outline so far. ‹ › and the ← → keys step through that list.
- The text pane's own pickers reach any daf in Shas. A daf without an outline still shows its page, its Gemara and its shiur.
- **Daf Yomi** (in the text pane's header; *Yomi* on a phone's top row) jumps to today's daf. [[show:dafyomi]]
- Every daf has its own link, e.g. `…/#Bava_Metzia/11`. Copy it from the address bar to share a daf.

## Outline, charts and illustrations

> The outline's structure, and how the charts and illustrations show a daf's cases.

The outline, the charts, the illustrations and the sugya diagrams are four separate ways of summarizing and showing the daf. The outline lays out its argument step by step; the charts and illustrations make its cases visible at a glance; the sugya diagrams show each sugya's shape: the question, the answers, the challenges and how each one ends.

**The outline.** It follows the Gemara's own order and nests each step of the argument under the question it answers. Every heading is a short statement or question that sums up its section.

**Opening and folding sections** [[show:fold]]

- Each heading has an arrow that opens or closes its own text, charts and pictures. Subsection headings always show, so you can scan the whole structure folded.
- **Open all / Collapse all** sit under the daf's summary.
- **Daf summary** opens a recap of the whole daf at the end of the outline, with links back to each section. [[show:summary]]
- Clicking a heading, a Gemara line or a section pill opens that section.
- By default each daf opens folded. To open everything, turn on *Start with sections open* in Settings. To see the classic full outline with an *At a glance* contents list, turn off *Collapsible outline*.

![The outline folded: headings only, each with its arrow](img/folded.png)

**Detail level.** Settings → Study tools offers *Headlines*, *Standard* and *Detailed*. *Shiur insights* adds or hides the points drawn from the shiur, which are marked as such. [[show:detail]]

**Charts.** Wherever the Gemara compares cases, a chart lays them side by side. Each is numbered and titled. The rows are the parties or positions and the columns are the cases, so you can read across for one view or down for one case. [[show:chart]]

- Each outcome gets a small icon: permitted, forbidden, acquires, pays, divides, takes an oath and the like, with a key under the chart.
- The ruling words are set larger, in the outcome's color.
- A share shows each party's portion (½, ½), and a disputed cell carries both outcomes.
- *Icons in charts* in Settings turns the icons off; the words stay.

![A chart: positions in the rows, cases in the columns, an icon for each outcome](img/chart.png)

**Illustrations.** Each daf has several numbered, titled pictures of its cases. [[show:illustration]]

- The people in the case and the sages each have their own figure, so you can tell at a glance who is a party and who is ruling.
- Each opinion speaks in its own bubble, and each outcome sits on the object or person it applies to.
- Rulings are marked in green or red, and an oath or a division in blue or amber.
- Cases run left to right in the order the Gemara gives them, unless the picture shows a real place, such as a courtyard or the Temple, which keeps its own layout.

![An illustration of the case and each opinion's ruling](img/illustration.png)

## Sugya diagrams

> How a sugya diagram shows the shape of a sugya, and how it finds its words in the Gemara.
@walk diagrams

A sugya diagram lays out the shape of one sugya: what is asked, the answers and attempts, the challenges and defenses, and how each line of argument ends. It sits in the outline at the section where its sugya begins. [[show:diagram]]

**Shapes.** Each sugya gets the shape that fits it: a question and the answers tried, one source read several ways, one or more positions each tested by challenges, several sources for one rule, or two sources that contradict.

**Reading a column.** Read each column from the top down. Every reply sits indented under the box it answers, joined to it by a line in the reply's color, so you can follow a challenge to its answer and the answer to the next challenge.

**Colors.** A box's color says what it does: a question, a challenge (red) and the answer or defense that meets it (green), a proof brought in support (olive, with a wide edge) and the deflection that turns it aside (brick red). Teal marks an assumption the Gemara starts from and the new understanding it moves to when the assumption falls. A position takes the color of who holds it (purple for a tanna, amber for an amora). A box from a source names it in its label ("Challenge · Mishnah"). In a column, green and olive are always for the position at its head, red and brick against it.

**How it ends.** Each line of argument ends with how it came out: a ✓ for what stands, *Refuted* for what falls. The halakha, where the sugya rules, is a navy pill below.

**From a box to the Gemara.** Click a box and its words are marked in the box's color on the daf page, in the Gemara and in the shiur, and each one scrolls there. A box marks just its own step, not the whole line, so you can see exactly where the question ends and the answer begins. The outline and the audio stay where they are. A box from a sugya that runs on into the next daf opens that daf at its line. [[show:diagramline|Show me]]

**Color the sugya.** *Color the sugya*, in the diagram's header, marks every box's words at once, each in its box's color, on the daf page, in the Gemara and in the shiur. The whole sugya shows up as one map on the page: the question, the challenges in red, the answers in green. Words that belong to two boxes are striped in both colors. Click it again to clear. [[show:colorsugya|Show me]]

![Color the sugya: every step of the diagram marked in its color on the daf page](img/colorsugya.png)

**Sources.** A *Source* chip in a box points to the passage it draws on (a Mishnah, a baraita, an earlier line of Gemara). Click it to mark those lines in gray, without moving the outline or the audio.

**Wide diagrams.** A diagram with many columns keeps them side by side and scrolls sideways; the arrows in its header step a column at a time. Settings → Study tools → *Stack diagram columns on narrow screens* stacks them instead.

**Hear it.** On Bava Metzia 2 to 11, a chart's or diagram's header has *Listen* and *Read all* buttons, for when hearing works better than reading. With *Listen* on, click a cell or box (or rest the mouse on it for a moment) to hear it; a chart cell says its row and column first. *Read all* goes through the whole chart or diagram in order, saying each row once and then each column and its cell. Choose the voice, and whether pointing alone reads, in Settings → Study tools. English only. [[show:readaloud|Show me]]

**Practice.** *Build it*, in a diagram's header (or *Build the sugya* in Quizzes & Games), gives you the diagram and the Gemara cut into pieces: drag each piece into its box. See Quizzes & Games.

![A diagram of a sugya: a box clicked, and its line marked on the daf beside it](img/diagram.png)

## Arranging the page

> Show only some tools, put the visuals in their own panel, or put the daf at the center.
@walk layouts

**Choosing your tools** [[show:tools]]

- The switches at the top of the study-tools side turn each tool on or off, in any combination. Your choice is remembered.
- With the outline on, each chart and illustration sits in its own section of the outline.
- With the outline off, each chart and illustration shows under its section's heading, with the sections above it and the section's summary line, so you know where it belongs. Click one and the text (and the audio) moves there. Sections with nothing to show are skipped.
- A tool that has nothing on this daf is shown dashed.

**Visuals in their own panel.** The Charts, Illustrations and Sugya diagrams switches sit together in one group with an arrow at its end. On wide screens the arrow splits the study-tools side in two: the outline in one panel, and its charts, illustrations and sugya diagrams in another beside it, with their own switches at the top. The visuals follow the section you're reading, and a ▦, ◩ or ⤳ in an outline heading marks a visual waiting in the other panel. Click a visual and the outline and the text move there. Drag the divider between the panels to share the width. The arrow in the visuals panel's group merges them back into the outline. [[show:vispanel]]

**The daf at the center** [[show:textlayout]]

*Daf*, the default under Settings → Layout → *What the page shows*, fills the page with the daf, the Gemara or the shiur. The study tools wait in a strip down the right side, and each opens as a window over the text:

- **Daf** or **Text** (at the bottom): the other view in a window of its own. With the Gemara or shiur in the center, *Daf* opens the daf page beside it; with the daf page in the center, *Text* opens the Gemara. The window has its own Daf / Gemara / Shiur switch, and a click in one moves the other to the same line. [[show:twopanes]]
- **Visuals:** the charts, illustrations and sugya diagrams, each switched on or off at the top of the window. A visual shown there leaves the outline window, which keeps a mark in its place.
- **Outline:** the outline alone, its visuals left out.
- **Summary:** the daf's summary.
- **All tools:** the outline with its charts, illustrations and sugya diagrams, and the four switches. Opening it closes the Visuals, Outline and Summary windows.
- **Terms, Sages, Measures:** the daf's glossary, its sages, and the weights-and-measures reference.

A button opens its window; if another window covers it, the button brings it to the front; pressed again, it closes it. A new window opens a quarter of the screen wide and full height, on the side where it covers least. Drag a window by its header to move it, drag its corner to resize it, or dock it to the left or right edge. A docked window's inner edge drags to make it wider or narrower (up to most of the screen), and the daf makes room; double-click the edge to return it to a quarter of the screen. Small marks in the Gemara's left margin open the Visuals window at that section. Windows and their places are remembered.

![The daf at the center, with the Outline and Visuals windows open from the strip](img/textlayout.png)

## Key Terms, Sages and Measures

> Tap a term, a sage or an amount to learn more.
@walk links

Key terms, sages' names and amounts are links in the outline, and can be in the Gemara itself: tap one to learn more without leaving the daf.

**Key terms.** The legal concepts the sugya turns on (*chatzer*, *migo*, *ona'ah*…) are highlighted where they first appear. Tap one for its definition, its halakhic significance, and how it is used on this daf. The Key terms window (also from the book button on the bar) lists them all, *As they appear* or A–Z. *Key terms list* in Settings also shows them at the top of the outline. [[show:term]]

![A key term's definition, with every key term on the daf below it](img/term.png)

**Sages.** A sage's name links the first time it appears. Tap it for a card with their era, region, teachers and students, and where they appear in this outline. From the card, *Relationships* opens their teacher–student–family map. [[show:sage]]

![The Sages window: the daf's sages by generation and region, and a sage's card](img/sage.png)

**Measures and money.** Amounts like "four cubits" or "two hundred zuz" are underlined with dots. Tap one to see it on a scale, or a coin's buying power. Choose *U.S.* or *Metric* in Settings. [[show:measure]]

![A coin on the scale of coins, with what it bought](img/measure.png)

**Links in the text.** Turn on Settings → Text → *Links in the text*, and the same links appear in the Gemara: [[show:textlinks]]

- Sages' names, weights and measures, and money in the Gemara's English and in the shiur.
- The same names and amounts in the Hebrew and Aramaic, and the key terms the line turns on (found by their Hebrew, since the translation words them differently from line to line).
- On the daf page, the printed words themselves, underlined in amber. Tap one there, or in the text, for the sage's card, the measure, or the term's definition. The outline and the audio stay put.

![A sage's name linked in the Gemara, and his card](img/textlinks.png)

**The Sages chart.** *Sages* in the book button's menu on the bar (or *All sages* in a Sages window) opens a chart of all the Tannaim and Amoraim by generation and region. Click a sage for their relationship map: teachers, students, colleagues and family, which re-centers on whoever you click next. *Sages chart: show every sage* in Settings lists every name in each box. [[show:sageschart]]

![The Sages chart, by generation](img/sageschart.png)

![A sage's relationship map: teachers above, students below, colleagues beside](img/relationships.png)

**Weights, measures and money.** *Measures* in the book button's menu opens the full reference: lengths, areas, volumes, weights, and coins with their buying power. Click any one item and every other item is shown in relation to it. [[show:ruler]]

## The text side

> The printed daf, the Gemara and the written shiur, kept in step.

The text side shows one of three views, chosen in its header, and stays in step with the outline as you read.

| View | What it shows | Language button |
| --- | --- | --- |
| Daf | The printed Vilna page, live: lines and comments respond to taps | — |
| Gemara | The Gemara line by line, with Sefaria's translation | א Hebrew/Aramaic · אA both · A English |
| Shiur | The written shiur, with each quoted passage of Gemara | — |

[[show:daf|Show the Daf]] [[show:gemara|Show the Gemara]] [[show:shiur|Show the Shiur]]

![The Gemara view: Hebrew/Aramaic and English, with section pills and margin sources](img/gemara.png)

**About the translation.** The English is the William Davidson translation (Koren Publishers), as Sefaria publishes it, with one change. Davidson translates *shoteh* (שוטה) as “imbecile” (in a few places “insane”), a word that is both offensive and imprecise. We translate this term as “a person with psychosis” instead; where the Gemara uses the word as an insult, “fool”; and of an animal, “disoriented.” Each changed word is underlined with dots: click it to see the original wording and a link to the line on Sefaria.

**Staying in step.** Scroll the outline and the text follows to the section you are reading. Click a Gemara line, a shiur quote or a line on the daf page, and the outline jumps to its section. *Follow the outline* in Settings turns the first direction off.

**Section pills.** The pills in the text header are the shiur's sections. They show with the shiur, and everywhere if *Section pills* is on in Settings → Layout. A pill moves the text, the outline and the audio together. Drag the strip, or scroll it with the wheel, to see more. [[show:pills]]

**The daf page.** [[show:daf]]

- The current section's Gemara lines are outlined in blue. The line the shiur is reading is outlined in teal.
- ‹ › beside the page turn an amud at a time, and carry on into the next or previous daf.
- Zoom with the size slider at the foot of the pane, and drag to pan.
- Right-click a word (on a touch screen, press and hold) to read that Gemara line, Rashi or Tosafot in a window, in Hebrew, English or both, with the word looked up. A plain tap moves the outline and the audio.
- The references the Vilna prints in brackets inside Rashi and Tosafot (another daf, a verse, a mishnah) are links. On the page they're underlined in amber, and in the window they're amber: click one to open the source, and ‹ Back returns to the comment.
- A source in another Gemara (from the margin sources or from Rashi and Tosafot) can open as the daf page, with its lines outlined: switch with Daf / Text at the top of the window, use ‹ › for the next amud and − + to zoom. Settings → Text → "Gemara references open as" picks which comes first.

![The daf page: the current section outlined, sources in the margin](img/dafpage.png)

**English on the daf.** Double-click a line of the daf page (on a phone or tablet, double-tap it) and it lifts off the page and turns over to show the Hebrew with its English. The אA / A switch on the card shows the English alone. On the sample dafim the card turns over just the phrase you clicked, the words between two of the translator's punctuation marks, with its translation; Settings → Text → *The whole line* turns over the full line instead. Double-click it again, or click the card's ×, to put it back; only one card is turned at a time. Settings → Text → *English on the daf page* turns this off. [[show:flip]]

**Moving between dafim.** The Gemara and the shiur end with *Previous daf* and *Next daf* buttons.

**The daf beside the text.** In the *Daf* layout, the *Daf* (or *Text*) button at the bottom of the strip at the right opens the other view in a window, for example the daf page beside the Gemara. A click in one moves the other to the same line. [[show:twopanes]]

**Sizing.** Each side has a text-size slider at its foot. Drag the dividers to resize the columns; double-click a divider to reset it. *Swap sides* in Settings puts the text on the left.

## Dictionaries and Cross-References

> Look up any word, and read the sources cited beside each line.
@walk gemara

Most lookups open in a window on the page, so you never lose your place.

**Word lookup.** Right-click (or press and hold) a Hebrew or Aramaic word on the daf page, or in the Gemara or shiur pane. Its line opens in a window with that word already looked up, and every other word there is clickable too. [[show:words|Try it on Hullin 88a]]

- On dafim with a saved word glossary, a Gemara word first shows what it means in this line, the dictionary entry opened at that sense, and a link to the sage when it is a name.
- *More from the dictionaries* shows every entry that could fit, with prefixes and suffixes worked out for you.
- Words in a verse quoted by the Gemara are glossed by their meaning in the verse itself.
- *Report a mistake* sends a note on a wrong gloss.

![A Gemara line opened from the daf page, with a word's Jastrow and Klein entries](img/words.png)

**Margin sources.** Gemara lines show where they are cited elsewhere. [[show:marginpage|Show me on the daf]] [[show:margin|on the Gemara]]

- **Halakha** (blue): Rambam and Shulchan Arukh rulings, grouped by the words of the Gemara they rule on.
- **Shas** (amber): parallel passages in other Gemarot, the Mishnah, Tosefta and Midrash.
- **Verse:** the verses quoted on the line.

![Margin sources beside a Gemara line: Rambam, Shulchan Arukh, Sifra, and the verse](img/margin.png)

Any source opens in a window with its full chapter, the cited passage marked. A Gemara source also offers *Go to this daf*. Ctrl/Cmd-click opens it on Sefaria instead. In Settings, *Margin sources* chooses *Dots beside the line* (the default: a click on a line's dots opens its sources), *Under the line* (pills), *In the margin* (a column beside the text, which folds with its arrow), or *Off*. *Rambam references* switches book names between English and Hebrew. On the daf page, colored dots in the gutter mark lines with sources; click one to open the margin panel. [[show:sourcepage|Open a source from the daf]]

![A Rambam opened in place, the cited halakha marked](img/source.png)

## Quizzes & Games

> Six ways to review the daf.

**Quizzes & Games** (in the book button's menu on the bar) reviews the daf you are on. Each game ends with links back to the outline sections it drew from. [[show:games]]

| Game | How it works |
| --- | --- |
| Quiz | Multiple-choice questions on the daf's main points, each with an explanation |
| Fill in the chart | Drag each card into its place in one of the daf's charts |
| Term match | Flip two cards at a time to pair a key term with its meaning |
| Kosher or pasul | Swipe right or left (or tap) to rule on each case |
| Who said it | Match each sage or school to the position they hold |
| Build the sugya | Drag each piece of the Gemara into its box in a sugya diagram. *Boxes filled in* shows every box's text; *Some boxes blank* hides about half, which fill in as you place their pieces. A piece that belongs to two boxes shows *+1 more box* until it is in both |

**Play where you are.** Some games start right from what they practice: *Fill it in* beside a chart's title, *Build it* in a sugya diagram's header, and *Match terms* on the key-term lists. Each opens that one game, on that chart or diagram.

[[show:buildsugya|Try Build the sugya]]

![Build the sugya: the diagram beside the Gemara, cut into pieces](img/buildsugya.png)

![The Quizzes & Games window](img/games.png)

![A quiz question answered, with links to its place in the outline and on the daf](img/quiz.png)

## Shiur and Resources

> Listen to the shiur, and find more from the YCT Torah Library.
@walk listen

**Listening to the shiur.** Press **Listen** at the foot of the text side to open the audio panel. The shiur then plays with the text following along: the line being read is marked in the Gemara, the shiur and on the daf page. [[show:listen]]

- **Controls:** play/pause, back 15 and ahead 15 seconds, a scrubber along the panel's top, and playback speed. × closes the panel and stops the audio.
- **Start anywhere:** click any Gemara line, shiur quote or line on the daf page. While playing, the audio jumps there; while stopped, the shiur is set to start there.
- **Skimming:** scroll the text while listening, and that side stops following. *Back to the audio* returns you to the line being read. Pressing play also brings it back.
- **Changing daf:** the audio keeps playing when you turn to another daf. The panel offers *Go to it* or *Play this daf instead*.
- **Lock screen:** on phones and tablets the shiur can be paused and skipped from the lock screen.
- A daf whose shiur covers each amud separately plays straight from the first recording into the second.

![The audio panel](img/audio.png)

**Resources** (in the book button's menu) lists what the YCT Torah Library has on this daf: articles, teshuvot from psak.yctorah.org, and audio shiurim and podcasts. Items are grouped as on this daf, within two dafim, or elsewhere in the tractate, and open on the library's site. [[show:resources]]

![Resources from the YCT Torah Library](img/resources.png)

## Printing and exporting

> Take the outline, the visuals or the Gemara with you: PDF, Word or PowerPoint.
@walk print

**The print button** on the bar (the printer) opens *Print or export* for the daf you are on. It needs a daf with an outline. [[show:print|Show me]]

**What to print.** *This amud*, *This daf*, or a run of up to three *Dafim*. Or *One visual*: a single illustration, chart or sugya diagram, as an image (PNG), a PDF, or a drawing (SVG) you can enlarge without blurring.

**What to include.** The outline, charts, illustrations, sugya diagrams, the daf summary, the key terms, the Gemara text and the written shiur, each on or off. The outline prints at the detail level you have chosen in Settings, with or without the shiur insights. Charts, pictures and diagrams can sit in the outline where they belong or all come after it, in the daf's order or grouped by type. Each visual is fitted to its page: shrunk, turned to landscape, or (a long diagram) split between pages. The Gemara, the shiur and the visuals each start a new page.

**Formats.** *PDF* (Letter or A4, portrait or landscape) is ready to print. *Word* gives real headings, bullets and tables you can edit, with the pictures and diagrams as images. *PowerPoint* makes a slide for each chart, picture, diagram and summary; it is offered for the visuals, the summary and the key terms, so to choose it, uncheck the outline, the Gemara text and the written shiur. *Download* makes the file; a window shows while it is prepared.

![The Print or export window](img/print.png)

## Settings

> Every setting, tab by tab.
@walk settings

The gear on the bar opens Settings; ×, Esc or a click elsewhere closes it. Its choices are in five tabs, **Layout**, **Study tools**, **Text**, **Reference** and **Feedback**, each with a line under it saying what it does. Every choice is remembered in your browser. [[show:settings]]

![The Settings panel](img/settings.png)

**Layout**

- **What the page shows** (*Daf*, the default): *Daf* puts the daf, Gemara or shiur in the center, with the study tools as windows opened from a strip at the right, and turns on Links in the text. *Outlines and Visuals* shows the study tools alone, and *Both* puts them beside the text; these two turn Links in the text off. You can still change Links in the text yourself.
- **Section pills** (off): the shiur's sections as pills above the Gemara and the daf page. With the shiur they always show.
- **Swap sides:** puts the text on the other side of the page.

**Study tools**

- **Detail** (*Standard*): *Headlines* shows each section's heading and summary line without its points, *Standard* its main points, *Detailed* the finer points as well.
- **Shiur insights** (on): points drawn from the recorded shiur, marked as such, beside the Gemara's own.
- **Collapsible outline** (on): every heading shows, each with an arrow that opens its section. Off shows the whole outline at once, with an *At a glance* contents list.
- **Start with sections open** (off): each daf opens with every section open rather than folded.
- **Key terms / All terms on the daf** (*Key terms*): *Key terms* links the few concepts the sugya turns on. *All terms* adds the daf's other legal terms, background and everyday words, in the glossary and as links.
- **Key terms list at the top of the outline** (off): lists the daf's key terms above the outline.
- **Icons in charts** (on): an icon on each outcome in a chart. The words show either way.

**Text**

- **Follow the outline** (on): the text moves to each section as you read the outline. Off leaves the text where you put it.
- **Links in the text** (off): sages, measures and key terms linked in the Gemara's English and Hebrew, in the shiur, and on the daf page.
- **English on the daf page** (on): double-click (on a phone or tablet, double-tap) a line on the daf page and it lifts off the page and turns over to show its English (with the Hebrew above it; the אA / A switch on the card shows the English alone). Double-click another line and the first turns back; double-click the open one, its ×, or Esc puts it back.
- **The outline’s section on the daf page** (Corner marks): while an outline or visuals window is open, the section you are reading is marked on the daf page with a bracket where it begins and ends (Corner marks), framed (Border), or left unmarked (Off).
- **A phrase / The whole line** (A phrase): what a double-click turns over. A phrase is the words between two of the translator's punctuation marks, with only its own translation (on the sample dafim so far; elsewhere the whole line).
- **Margin sources** (*Dots beside the line*): where each line's sources show: dots beside the line that open them, pills under the line, a column in the margin, or off.
- **Rambam references** (*English*): Rambam book names in English or in Hebrew transliteration.

**Reference**

- **Measures** (*U.S.*): U.S. or metric units for weights and measures. Links to the reference as a page of its own.
- **Sages chart: show every sage** (off): every name in each box of the Sages chart, not only the best known.
- **Illustrated sages** (off): a sage's relationships drawn as figures, with sayings from Pirkei Avot beside the picture. Links to the chart as a page of its own.

**Feedback**

- **Flags on headings** (off): a flag beside each heading, to send us a note on that section.
- **Your notes on this daf:** the notes you've sent.

The switches for Outline, Charts, Illustrations and Sugya diagrams are at the top of the study-tools side, not in Settings.

Settings also links to two pages worth bookmarking: the [Sages chart](sages.html) and the [weights, measures and money reference](reference).

## Hebrew, phones and shortcuts

> The Hebrew interface, using a phone, and keyboard keys.

**Hebrew interface.** Adding `?lang=he` to the address reloads the site in Hebrew at the same daf. In Hebrew: [[show:lang]]

- The page reads right to left, with tractates and dafim named in Hebrew.
- Outlines are in Hebrew, with the pictures mirrored to read right to left.
- The Gemara shows Steinsaltz's Hebrew explanation in place of the English (א / א+ביאור / ביאור).
- The English shiur and audio are hidden.
- A daf with only an English outline offers to show it.

![The Hebrew interface: a Hebrew outline beside the Gemara with Steinsaltz](img/hebrew.png)

Add `?lang=he` or `?lang=en` to a link to open it in that language.

**On a phone.** One side shows at a time. The top row has the daf menu with ‹ ›, Yomi, the book button, ? and the gear; the panel's own top line has Study / Daf / Gemara / Shiur with the masechet, daf and amud pickers, and the page's ‹ › sit beside the zoom slider. The tool switches scroll sideways at the top of the study side. A phone held sideways gets the same layout. Switching sides keeps your place, and the audio panel runs across the foot of the screen.

![On a phone: Study / Daf / Gemara / Shiur at the top of the panel](img/phone.png)

**Keyboard.**

| Key | Action |
| --- | --- |
| ← → | Previous / next daf (swapped in Hebrew) |
| Esc | Close Settings or a window |
| Double-click a divider | Reset the column width |

## Things you might miss

> Quick tips.

1. **Click a box in a sugya diagram** to see the words of Gemara it comes from, marked on the daf page and in the text.
2. **Color the sugya** marks the whole sugya on the daf at once, every step in its box's color.
3. **Double-click a line of the daf page** to turn it over and read it in English.
4. **Print or export** an outline, a chart or a sugya diagram as a PDF, a Word file or slides.
5. **Right-click a word** on the daf page or in the Gemara (or long-press it) to see its meaning, with its whole line in translation.
6. **Click any line to start the shiur there.** You don't need to scrub through the audio.
7. **Turn on Links in the text** to tap sages, measures and terms right in the Gemara and on the printed page.
8. **Section pills move everything at once:** the text, the outline and the audio.
9. **Fold the whole outline** to see the daf's argument as headings only, then open just the step you need.
10. **Put the daf at the center** (Settings → Layout → Daf) and open the outline, the visuals and the glossary as windows around it.
11. **Two panes:** the daf page beside the Gemara, kept on the same line.
12. **Margin sources open in place.** Read Rambam or the parallel sugya without leaving the daf, and jump to that daf with one click.
13. **The relationship map re-centers** on whichever sage you click, so you can walk from teacher to student across generations.
14. **Chart icons have a key** under each chart. Shared outcomes (e.g. ½, ½) show each party's portion.
15. **Daf links are shareable**, including the outline version (`/M`, `/H`) and language (`?lang=he`).
16. **The audio keeps going** when you browse another daf, and offers to bring you back.
17. **Keyboard ← →** steps through the dafim.
