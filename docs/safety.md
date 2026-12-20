# Safety, data and rules

## What can go wrong

| Risk | What the app does | Tested in |
|---|---|---|
| A dish is cleared and should not be | Cleared only if the whole name is known and nothing conflicts | `test_check.py`, eval gate at zero |
| A dish is skipped and nobody notices | Rows of ink are counted without OCR. Unread rows are reported. | `test_reader.py` |
| Text on the menu gives orders to the model | The model can only return names and prices. The rules ignore printed claims such as "allergen free". | `test_red_team.py` |
| The model is wrong, or works against us | Both readers must agree before a dish is cleared. A dish the model leaves out is added back. | `test_red_team.py`, 25 random attacks for each of 13 people |
| The model is down, slow or over budget | Offline reader only, with the reason in the trace | `test_llm.py` |
| The staff misunderstand the question | Fixed Japanese text, the price beside each dish, three answers to point at | Not tested with real staff |
| Menu text runs as code in the page | All menu text is escaped | `test_app.py` |
| A key is committed again | A test looks for key patterns in tracked files | `test_repo.py` |

A hostile model can still do one thing: add dishes that are not on the menu. They are marked as seen by only one reader and are never cleared.

## What happens to the data

A diet can reveal a person's religion or health, so it is treated as sensitive.

- The diet and the allergies stay in the session. They are not in the request to the model and not in the trace. A test checks both.
- The photo is read in memory and not saved. Its metadata, such as location, is dropped before anything else happens.
- If a model is switched on, the uploaded photo goes to that provider. Whoever runs the app has to tell visitors so and check the provider's terms.

## The labelling rules in Japan

- The Consumer Affairs Agency lists [nine allergens that packaged food must show and twenty that it should](https://www.caa.go.jp/en/policy/food_labeling/assets/food_labeling_cms204_261124_09.pdf). Cashew nut became mandatory and pistachio joined the second list on 1 April 2026. `tags.yaml` follows that version, and a test checks the count.
- Restaurants [do not have to label allergens](https://www.hokeniryo.metro.tokyo.lg.jp/documents/d/hokeniryo/07_r8_insyokuten_foodallergy). They are encouraged to give the information. That is why the app ends in a question to the staff.

## Before anyone uses it for real

1. A dietitian or chef checks the dish list and writes new test labels.
2. A restaurant confirms its own recipes.
3. Someone who works in a restaurant reads the Japanese card.
4. A lawyer looks at liability, at privacy law for diet data, and at the EU AI Act if it is offered to people in the EU. I have not done any of this.
