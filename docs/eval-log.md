# Eval log

Run it yourself: `python -m evals.run`. The current table is in [`evals/results/latest.md`](../evals/results/latest.md).

## What is measured

Seven invented menus with 79 dishes. Each dish has a label, drafted with Claude and not yet checked by anyone: what the usual recipe contains, and what it may contain depending on the kitchen. Thirteen people check every dish: no fish, halal, vegetarian, vegan, and one for each of the nine mandatory allergens.

The label gives the right answer for each pair. **Wrongly cleared** is the mistake that matters: the app raised no concern, and the label says avoid or ask.

Each menu is scored three ways: as typed text, as a clean picture, and as a picture treated to look like a hurried phone photo, with shadow, tilt, blur and noise.

## Current numbers

| | Dev, text | Dev, clean picture | Dev, phone picture | Held back, text | Held back, clean picture | Held back, phone picture |
|---|---:|---:|---:|---:|---:|---:|
| Checks | 533 | 533 | 533 | 494 | 494 | 494 |
| Wrongly cleared | 0 | 0 | 0 | 0 | 0 | 0 |
| Dish lost without a warning | 0 | 0 | 0 | 0 | 0 | 0 |
| Dish not read, and the app said so | 0 | 13 | 13 | 0 | 0 | 0 |
| Said avoid when it should | 97% | 91% | 82% | 55% | 55% | 48% |
| Cleared when it should | 91% | 89% | 75% | 8% | 8% | 8% |

One dish is 13 checks, one for each person. When the app does not say "avoid" where it should, it says "ask".

## Log

**First run on the held-back menus.** The rules and the dish list were committed first, then the menus and labels, then the run. Nothing was wrongly cleared. The app cleared 8% of what it could have. Only 4 of the 38 dishes were in the list, against 39 of 41 in the dev menus. One dish in one phone picture was counted as lost: エビピラフ was read as 玉ラフ.

**Changes after that run.** They came from looking at the held-back pictures, so the picture scores are no longer a clean test. The text scores did not move.
- Tilted photos are straightened and the table around the paper is ignored. On one picture, the dark edge of the table had merged 15 rows into 9, which would have hidden skipped dishes. The row count now matches the printed rows on all 14 pictures.
- The scorer pairs a garbled name with its dish by price, as a person at the table would.

**Planted faults.** Removing "fish" from dashi breaks the gate, so the scorer can fail. I also broke the code in five places to see if the tests noticed. Two got through: the rule for dishes not in the list, which a second rule covered, and the one that keeps "avoid" when two readers disagree. Both have tests now.

**One restaurant's own recipes.** With a 13-dish recipe sheet, the coffee shop menu goes from 0% to 99% cleared and from 71% to 100% on avoid, with nothing wrongly cleared. The sheet and the labels come from the same source, so this shows what the mechanism can do, not what a real kitchen would get.

**Speed.** Reading and checking one phone picture takes about 1.4 seconds (median of 14 runs, slowest 1.6) on two CPU cores, offline. Nearly all of it is OCR.

## What these numbers do not show

- The labels and the dish list come from the same source. A wrong idea about a recipe would be in both, and the score would not see it. A dietitian or a chef writing the labels is the first thing to fix.
- No real menus, no handwriting, no vertical text, no columns.
- No live model. The first thing to measure is whether it finds dishes Tesseract misses, and what that costs for each menu.
