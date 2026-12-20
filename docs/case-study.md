# Case study: from a vague ask to a smaller, honest tool

## The ask

The 2023 hackathon came with SoftBank's OCR data: everyday scenes from 12 countries. We pointed it at foreign visitors to Japan who cannot read a menu. Our slide promised "personalized menus based on food preference".

## Who we talked to

Both interviews are on slide 4 of [the 2023 deck](../legacy/2023/slides.pdf).

| | What he told us | What that means for the product |
|---|---|---|
| A, a student from Thailand | He cannot eat fish. Ordering in the countryside is hard because so many dishes contain it. | The fish he needs to know about is mostly stock, which no menu prints. |
| B, a visitor from Indonesia | Halal restaurants are hard to find, so he usually cooks for himself. | Pork is the easy half. Mirin and cooking sake are the half he cannot see. |

Neither answer is about recommendations. Both come down to **what is in this dish, and whom to ask when nobody knows**.

## What we built instead

We built a recommender. It read the menu, translated it, searched for a picture, asked a nutrition API for labels, and listed every dish that matched the chosen labels.

Going back to the code and the saved notebook outputs:

1. **Missing information counted as good news.** For "Beef Curry" the API marked both ingredients `MISSING_QUANTITY` and the total weight 0. It still returned 23 labels, including `WHEAT_FREE`, `DAIRY_FREE` and `KOSHER`. We used them.
2. **A spelling difference hid it.** Our choices used a hyphen and the API used an underscore, so no "-free" choice could match. A person with an allergy got an empty list. Choices without a hyphen, such as vegan, did work, and vegan was the one in our demo.
3. **Neither interviewee was served.** Halal was not a choice. Fish-free was, and could never match.
4. **API keys were written in the source.** They now come from environment variables, and a test looks for keys in every tracked file.

None of these needed a better model. A handful of test cases would have shown the first three.

## What I changed

**The promise.** From "here is what you can eat" to "here is what to avoid and what to ask". The app never says a dish is safe, because it cannot see the kitchen.

**The output.** The most useful screen is the card in Japanese for the staff. It names the stock, the sauces and the marinades, and prints the price next to each dish so that the staff can find it even when the camera misread the name.

![The card for the staff, in Japanese, with the price beside each dish](img/staff-card.png)

**What I cut.** Ten output languages, dish photos from image search, and the OCR retraining. None of them helped with the question the two people had. See [decisions](decisions.md).

## Getting it to one restaurant

This is a plan. No restaurant has been approached.

The [evals](eval-log.md) point to the order of work. On unfamiliar menus nothing was wrongly cleared, but only 8% of the dishes that could have been cleared were. The missing piece is recipes, and the restaurant has them.

| Week | What happens | What I need to learn |
|---|---|---|
| 1 | Sit with one restaurant. Fill in its recipe sheet together, dish by dish. | How long it takes. Which answers are "it depends on who is cooking". |
| 2 | The staff check every verdict for their own menu. | Where our general list is wrong. |
| 3 and 4 | A QR code at the table for visitors. Staff answer questions from the card as usual. | Whether the card is read, and whether it saves the staff time. |

**Go on if** the staff find no wrongly cleared dish in week 2, the sheet takes under an hour, and they want to keep the card.

**Stop if** one dish is wrongly cleared after the staff have checked the sheet, or if recipes change so often that the sheet is wrong within a month.

**Questions for the owner before week 1:** who updates the sheet when a supplier changes, who answers if the sheet is wrong, and whether their insurer has a view.
