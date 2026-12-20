"""What the 2023 app would have told the two people we interviewed.

The response is the one saved in legacy/2023/try_nutrition_api.ipynb. The filter is the loop from
legacy/2023/app.py. Nothing is called over the network.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
SAVED = json.loads((ROOT / "tests/fixtures/edamam_beef_curry_2023.json").read_text())
APP = (ROOT / "legacy/2023/app.py").read_text(encoding="utf-8")
CHOICES = eval(re.search(r"^health_labels = (\[.*\])$", APP, re.M).group(1))  # our own old file


def recommended_in_2023(chosen: list[str]) -> bool:
    return all(label in SAVED["healthLabels"] for label in chosen)


def test_the_api_had_not_understood_the_dish():
    parsed = SAVED["ingredients"][0]["parsed"]
    assert {p["status"] for p in parsed} == {"MISSING_QUANTITY"}
    assert SAVED["totalWeight"] == 0.0


def test_yet_it_returned_labels_that_beef_curry_cannot_have():
    assert {"WHEAT_FREE", "DAIRY_FREE", "KOSHER"} <= set(SAVED["healthLabels"])
    assert recommended_in_2023(["KOSHER"])


def test_allergy_filters_could_never_match():
    """The menu said WHEAT-FREE, the API said WHEAT_FREE. This hid the bug above."""
    free_from = [c for c in CHOICES if c.endswith("-FREE")]
    assert len(free_from) > 15
    assert not any(recommended_in_2023([c]) for c in free_from)


def test_neither_interviewee_was_served():
    assert "HALAL" not in CHOICES  # the second person needed halal
    assert not recommended_in_2023(["FISH-FREE"])  # the first could not eat fish


def test_the_new_version_on_the_same_dish(verdicts):
    assert verdicts("ビーフカレー 900円", allergens=["wheat"]) == {"ビーフカレー": "avoid"}
    assert verdicts("ビーフカレー 900円", allergens=["milk"]) == {"ビーフカレー": "ask"}
