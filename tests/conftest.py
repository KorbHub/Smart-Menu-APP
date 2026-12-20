from pathlib import Path

import pytest
import yaml

from smartmenu.knowledge import default_knowledge

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def k():
    return default_knowledge()


@pytest.fixture(scope="session")
def menus():
    paths = sorted((ROOT / "evals" / "menus").glob("*.yaml"))
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in paths]


@pytest.fixture
def verdicts(k):
    """verdicts("枝豆 350円", diets=["vegan"]) -> {"枝豆": "no_known_conflict"}"""
    from smartmenu.pipeline import run

    def _run(text, **needs):
        report = run(k.needs(**needs), text=text)
        return {r.item.name: r.verdict.value for r in report.results}

    return _run
