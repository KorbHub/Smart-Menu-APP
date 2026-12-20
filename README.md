# Smart Menu

**Show it a Japanese menu. It tells you what to avoid, what to ask the staff, and never says "safe".**

This is a small, complete example of forward deployed work: two interviews, a first version that missed them, a rebuild with evals, and a plan for one restaurant.

Dashi is fish stock, and it is in dishes whose names say nothing about fish: rolled omelette, udon, miso soup. Mirin contains alcohol. Japan requires allergen labels on packaged food but [not on restaurant meals](https://www.hokeniryo.metro.tokyo.lg.jp/documents/d/hokeniryo/07_r8_insyokuten_foodallergy), so a visitor with an allergy or a halal diet often has no way to know.

![The demo: a menu photo on the left, dishes sorted into avoid, ask and no known conflict on the right](docs/img/demo.png)

## Try it

```bash
sudo apt install tesseract-ocr tesseract-ocr-jpn   # macOS: brew install tesseract tesseract-lang
pip install -e '.[app]'
streamlit run app.py
```

No API key is needed. The four sample menus are generated pictures, not real restaurants.

## Why I rebuilt it

The first version won the Best Data Application Award at the University of Tokyo and SoftBank data hackathon in 2023. I built it with Fu Nishimoto. For this version I went back to the old code and its saved outputs and asked one question: would it have helped the two people we interviewed?

It would not.

| What we shipped in 2023 | What it meant |
|---|---|
| The nutrition API could not work out "Beef Curry" and returned weight 0. It still sent back the labels `WHEAT_FREE`, `DAIRY_FREE` and `KOSHER`. | We read "no information" as "no problem". Japanese curry is normally thickened with wheat. |
| Our menu said `WHEAT-FREE` and the API said `WHEAT_FREE`. | No "-free" filter could ever match. This also hid the first fault. |
| One of our two interviewees needed halal. | Halal was not in the list of choices. |
| There was no test set. | Nothing in the repo could have caught any of this. |

[`tests/test_2023_replay.py`](tests/test_2023_replay.py) replays all of it from the saved files.

## Results

Each check is one dish for one person: four diets, plus one person for each of the nine allergens that Japan makes mandatory on labels. "Wrongly cleared" means the app raised no concern about a dish it should have flagged.

| | Menus used while building | Menus held back | Held back, treating unknown as fine |
|---|---:|---:|---:|
| Checks | 533 | 494 | 494 |
| **Wrongly cleared** | **0** | **0** | **105** |
| Cleared when it should | 91% | **8%** | 99% |

The rules were frozen in a commit before the held-back menus were written. The last column is the 2023 habit applied to the same menus.

**The 8% is the honest problem.** In a new restaurant the app is careful but not yet useful, because its list has 65 dishes and it answers "ask the staff" for the rest. A better model would not fix that. The restaurant's own recipes would: with a 13-line [recipe sheet](evals/recipe_sheets/holdout-02-coffee-shop.yaml), the coffee shop menu goes from 0% to 99% cleared, still with nothing wrongly cleared. The sheet and the labels come from the same source, so that shows the mechanism works, not how a real kitchen would do.

All numbers, including photos: [`docs/eval-log.md`](docs/eval-log.md).

## How it works

```mermaid
flowchart LR
    P[Photo] --> O[Offline reader<br>Tesseract + row count]
    P -.->|optional| M[Model<br>copies names only]
    O --> X{Do both<br>agree?}
    M -.-> X
    T[Typed text] --> L
    X --> L[Look up dish<br>then ingredients]
    L --> R[Rules decide<br>avoid / ask / no known conflict]
    N[Diet and allergies<br>stay here] --> R
    R --> C[Japanese card<br>for the staff]
```

- **Rules decide, the model only reads.** The model copies dish names off the photo. It never sees the person's diet and never sets a verdict.
- **The model can add a doubt but not remove one.** A dish is cleared only if both readers agree on its name. I tested this with a model that lies on purpose.
- **Skipped rows are counted.** Tesseract sometimes drops a whole line without saying so. The app counts rows of ink separately and reports any it could not read.
- **Every finding has a reason.** Dish, then ingredient, then allergen: "Fish, from dashi stock (だし)".

## Where to look, by skill

| Skill | What is here | File |
|---|---|---|
| Finding the real need | Two interviews, what they changed, what I cut, a pilot plan | [`docs/case-study.md`](docs/case-study.md) |
| LLM application | Structured output, retrieval with three named ways to fail, an MCP tool | [`llm.py`](src/smartmenu/llm.py), [`knowledge.py`](src/smartmenu/knowledge.py), [`mcp_server.py`](src/smartmenu/mcp_server.py) |
| System design | Timeout, retries, call budget, offline fallback, a trace for each run | [`llm.py`](src/smartmenu/llm.py), [`pipeline.py`](src/smartmenu/pipeline.py) |
| Evals | Held-back menus, release gates in CI, a test that the scorer can fail | [`evals/`](evals), [`test_evals.py`](tests/test_evals.py) |
| Safety | Text attacks printed on menus, a hostile model, data handling, the labelling rules | [`docs/safety.md`](docs/safety.md), [`test_red_team.py`](tests/test_red_team.py) |
| Trade-offs | Seven decisions and what each one costs | [`docs/decisions.md`](docs/decisions.md) |

## Limits

- **Not for real use yet.** The dish list and the test labels were drafted with Claude from general cooking knowledge. No dietitian or restaurant has checked them.
- **No live model has been scored.** The model path is written and tested against a stand-in. Every number here is from the offline reader.
- **No real photos.** The test pictures are generated, with one column of printed text. Handwriting, vertical text and several columns are untested.
- **It cannot see the kitchen.** Shared oil and tools are a question on the staff card, not something the app knows.

The rebuild was done with Claude as a coding assistant.

## Commands

```bash
pip install -e '.[app,model,mcp,dev]'
pytest                                   # about 80 tests
python -m evals.run                      # scores and gates
smartmenu --text menu.txt --diet halal --card
smartmenu --photo menu.jpg --allergy shrimp --recipes my-restaurant.yaml
ANTHROPIC_API_KEY=... streamlit run app.py   # adds the model as a second reader for uploads
```

The 2023 code and slides are in [`legacy/2023`](legacy/2023), with the API keys removed.

## 日本語

日本語のメニュー写真から、食べられない料理と店員さんに確認すべき料理を示すアプリです。「安全です」とは決して表示しません。2023年の東京大学・ソフトバンクのデータハッカソンで Best Data Application Award を受賞した作品を、当時のコードと出力を検証し直したうえで作り直しました。判定はルールで行い、AIモデルは料理名の読み取りだけを担当します。利用者の食事制限がモデルに送られることはありません。料理データは専門家の確認を受けていないため、実際のアレルギー対応には使用しないでください。
