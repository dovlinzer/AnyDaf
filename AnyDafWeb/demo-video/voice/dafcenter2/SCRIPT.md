# Narration: The Classic Daf, Fully Linked, second version (dafcenter2): two new lines (2026-12-04)

Everything else keeps your recorded lines. The links part now runs: word, term, second term, sage, coin.

- **words** (a word right-clicked on the daf, then a word of the verse it quotes, about 14 s):
  Right-click any word for its meaning and its dictionary entry: Jastrow for the Gemara, and BDB for a verse it quotes.
- **s17** (Diagram 1, replaces the old s17):
  And sugya diagrams, which map every sugya. Some are simple: two positions, each challenged and defended. Click a box, and its line lights up on the daf.

Save as `words.m4a` and `s17.m4a`; then `python3 voice/import.py <folder> --edit dafcenter2` and `node tools/render.mjs --only 16x9 dafcenter2`.

## The two halves (2026-12-04)

**First half, "The Classic Daf, Fully Linked"** (2:11): the same as the full video through the coin, then the end card. It needs only **words** from above.

**Second half, "The Study Tools, Around the Daf"** (1:22): a quick recap of the linked daf, then the study tools and diagrams (s13 to s19, with the new s17). Three new lines:

- **topic_tools** (topic card): The study tools, around the daf.
- **recap** (the linked page): The classic daf, fully linked: every source, word, term and sage, a tap away.
- **recap2** (a word looked up): Tap anything on the page, and it opens in place.

## The flip card (2026-12-04), version 2 and the first half

Right after "Well, now it is." (s3), a line of the daf is double-clicked and turns over:

- **flip** (about 13 s): Double-click any line, and it turns over: the Hebrew, with its translation. Or the English alone.

Ein Mishpat (s4) now opens only the Rambam window, with its book in transliteration (*To'en ve'Nit'an*); your s4 line still fits.

## Color the sugya (2026-12-07), version 2 and the second half

After the second diagram (s19), two new scenes on the daf at the center:

- **color1** (a box clicked, then its answer, about 9 s): Click a box, and just its words light up on the daf: the challenge, then the answer that meets it.
- **color2** (Color the sugya, about 10 s): Color the sugya marks every step at once, each in its box's color: the whole argument, mapped on the daf.

Save as `color1.m4a` and `color2.m4a`. They run silent until recorded.
