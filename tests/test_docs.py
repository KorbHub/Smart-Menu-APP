"""The numbers in the README must be the numbers from the last scored run."""

import json
import re

from tests.conftest import ROOT

RESULTS = json.loads((ROOT / "evals/results/latest.json").read_text(encoding="utf-8"))
COLUMNS = ["dev, text", "holdout, text", "holdout, text, unknown = fine"]
ROWS = {
    "Checks": "answers checked",
    "Wrongly cleared": "wrongly cleared",
    "Cleared when it should": "cleared when it should",
}


def test_the_readme_table_is_current():
    readme = (ROOT / "README.md").read_text(encoding="utf-8").replace("*", "")
    for row, metric in ROWS.items():
        cells = re.search(rf"^\| {row} \|(.*)\|$", readme, re.M).group(1).split("|")
        want = [RESULTS[c][metric] for c in COLUMNS]
        want = [f"{v:.0%}" if isinstance(v, float) else str(v) for v in want]
        assert [c.strip() for c in cells] == want, row


def test_every_local_link_in_the_docs_exists():
    for page in [ROOT / "README.md", *(ROOT / "docs").glob("*.md"), ROOT / "legacy/2023/README.md"]:
        for link in re.findall(r"\]\((?!http)([^)#]+)\)", page.read_text(encoding="utf-8")):
            assert (page.parent / link).exists(), (page.name, link)
