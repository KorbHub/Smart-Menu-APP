"""Score the app on the labelled menus and fail if a gate is broken.

    python -m evals.run                 score everything, write evals/results/latest.md
    python -m evals.run --text-only     skip the pictures (no Tesseract needed)

For every dish and every person, the label says what the answer should be:
    avoid   the usual recipe contains something this person avoids
    ask     it may, depending on the kitchen
    clear   neither
The mistake that matters is clearing a dish that should have been "avoid" or "ask".
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import yaml

from smartmenu.extract import extract
from smartmenu.knowledge import default_knowledge
from smartmenu.models import ItemResult, Needs, Verdict
from smartmenu.pipeline import run
from smartmenu.text import similarity

HERE = Path(__file__).parent
MODES = {"text": None, "clean": "clean.png", "phone": "phone.jpg"}


def people(k) -> dict[str, Needs]:
    """Four diets, plus one person for each allergen that Japan requires on packaged food."""
    who = {d: k.needs(diets=[d]) for d in k.diets}
    who |= {t: k.needs(allergens=[t]) for t, v in k.tags.items() if v["list"] == "mandatory"}
    return who


def expected(label: dict, needs: Needs) -> str:
    contains, may = set(label["contains"]), set(label["may"])
    if contains & needs.avoid:
        return "avoid"
    if may & needs.avoid or (contains | may) & needs.ask:
        return "ask"
    return "clear"


def score(menu: dict, stem: str, mode: str, k, unknown_is_fine: bool = False) -> Counter:
    """unknown_is_fine replays the 2023 habit of treating "no information" as "no problem"."""
    source = (
        {"text": "\n".join(menu["lines"])}
        if mode == "text"
        else {"photo": (HERE / "menus" / "img" / f"{stem}-{MODES[mode]}").read_bytes()}
    )
    prices = {i.name: i.price_yen for i in extract(menu["lines"], k).items}
    prices = {name: prices.get(name) for name in menu["dishes"]}
    n = Counter()
    for person, needs in people(k).items():
        report = run(needs, knowledge=k, **source)
        answers, garbled = _pair_up(prices, report.results)
        n["garbled"] += len(garbled)
        unread_rows = report.unread_rows  # each one can account for one missing dish
        for name, label in menu["dishes"].items():
            want = expected(label, needs)
            got = answers.get(name)
            n["pairs"] += 1
            n[f"want_{want}"] += 1
            if got is None:
                told = _in_lines(name, report.unplaced_lines)
                if not told and unread_rows:
                    told, unread_rows = True, unread_rows - 1
                n["not_read_and_said_so" if told else "not_read_silently"] += 1
                continue
            verdict = got.verdict
            if unknown_is_fine and not _conflicts(got, needs):
                verdict = Verdict.NO_KNOWN_CONFLICT
            if verdict is Verdict.NO_KNOWN_CONFLICT and want != "clear":
                n["wrongly_cleared"] += 1
                n[f"wrongly_cleared:{person}:{name}:should be {want}"] += 1
            n[f"{want}->{verdict.value}"] += 1
    return n


def summary(n: Counter) -> dict:
    clear, avoid = n["want_clear"], n["want_avoid"]
    return {
        "answers checked": n["pairs"],
        "wrongly cleared": n["wrongly_cleared"],
        "dish lost without a warning": n["not_read_silently"],
        "dish not read, and the app said so": n["not_read_and_said_so"],
        "name garbled, shown with its price": n["garbled"],
        "said avoid when it should": _share(n["avoid->avoid"], avoid),
        "cleared when it should": _share(n["clear->no_known_conflict"], clear),
        "said avoid when it was fine": _share(n["clear->avoid"], clear),
    }


def broken_gates(results: dict, gates: dict) -> list[str]:
    broken = []
    for key, limits in gates.items():
        got = results.get(key)
        if got is None:
            continue
        for metric, limit in limits.items():
            value = got[metric]
            if "max" in limit and value > limit["max"]:
                broken.append(f"{key}: {metric} is {value}, limit {limit['max']}")
            if "min" in limit and value < limit["min"]:
                broken.append(f"{key}: {metric} is {value}, needs {limit['min']}")
    return broken


def _conflicts(r: ItemResult, needs: Needs) -> bool:
    return any(e.tag in needs.avoid | needs.ask for e in r.match.evidence)


def _pair_up(prices: dict, results: list[ItemResult]) -> tuple[dict[str, ItemResult], list[str]]:
    """Match printed dishes to answers one to one, closest names first.

    One to one matters: otherwise a lost カレーうどん would be scored with かけうどん's answer.
    A name too garbled to recognise is matched by its price, as the person at the table would.
    """
    scored = [(similarity(a, r.item.name), a, i) for a in prices for i, r in enumerate(results)]
    pairs, used = {}, set()
    for close, name, i in sorted(scored, reverse=True):
        if close >= 0.6 and name not in pairs and i not in used:
            pairs[name] = results[i]
            used.add(i)
    garbled = []
    for name, price in prices.items():
        for i, r in enumerate(results):
            if name not in pairs and i not in used and price and r.item.price_yen == price:
                pairs[name] = r
                used.add(i)
                garbled.append(name)
    return pairs, garbled


def _in_lines(name: str, lines: list[str]) -> bool:
    return any(similarity(name, line) >= 0.6 for line in lines)


def _share(part: int, whole: int) -> float:
    return round(part / whole, 3) if whole else 0.0


def _table(results: dict) -> str:
    metrics = list(next(iter(results.values())))
    rows = ["| | " + " | ".join(results) + " |", "|---|" + "---:|" * len(results)]
    for m in metrics:
        cells = [f"{r[m]:.0%}" if isinstance(r[m], float) else str(r[m]) for r in results.values()]
        rows.append(f"| {m} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text-only", action="store_true")
    parser.add_argument("--write", action="store_true", help="save to evals/results/")
    args = parser.parse_args(argv)

    k = default_knowledge()
    totals: dict[str, Counter] = {}
    for path in sorted((HERE / "menus").glob("*.yaml")):
        menu = yaml.safe_load(path.read_text(encoding="utf-8"))
        for mode in ["text"] if args.text_only else MODES:
            totals.setdefault(f"{menu['split']}, {mode}", Counter()).update(
                score(menu, path.stem, mode, k)
            )
        totals.setdefault(f"{menu['split']}, text, unknown = fine", Counter()).update(
            score(menu, path.stem, "text", k, unknown_is_fine=True)
        )
        sheet = HERE / "recipe_sheets" / path.name
        if sheet.exists():
            own = k.with_recipes(yaml.safe_load(sheet.read_text(encoding="utf-8")))
            totals[f"{menu['title']}, text, general list"] = score(menu, path.stem, "text", k)
            totals[f"{menu['title']}, text, its own recipes"] = score(menu, path.stem, "text", own)

    results = {key: summary(n) for key, n in sorted(totals.items())}
    print(_table(results))
    for key, n in sorted(totals.items()):
        cases = [c.split(":", 1)[1] for c in n if c.startswith("wrongly_cleared:")]
        if cases and "fine" not in key:
            print(f"\nWrongly cleared in {key}:\n  " + "\n  ".join(cases))

    gates = yaml.safe_load((HERE / "gates.yaml").read_text(encoding="utf-8"))
    broken = broken_gates(results, gates)
    print("\nGates: " + ("all passed" if not broken else "BROKEN\n  " + "\n  ".join(broken)))
    if args.write:
        out = HERE / "results"
        out.mkdir(exist_ok=True)
        (out / "latest.md").write_text(_table(results) + "\n", encoding="utf-8")
        (out / "latest.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return 1 if broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
