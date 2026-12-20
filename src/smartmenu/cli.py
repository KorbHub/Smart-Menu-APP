"""smartmenu check --text menu.txt --diet halal"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from .knowledge import default_knowledge
from .llm import model_from_env
from .models import Verdict
from .pipeline import run
from .reader import ReaderUnavailable
from .staff_card import staff_card

LABEL = {
    Verdict.AVOID: "AVOID",
    Verdict.ASK: "ASK",
    Verdict.NO_KNOWN_CONFLICT: "NO KNOWN CONFLICT",
}


def main(argv: list[str] | None = None) -> int:
    k = default_knowledge()
    parser = argparse.ArgumentParser(prog="smartmenu", description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--photo", type=Path)
    source.add_argument("--text", type=Path, help="a text file with one menu line per line")
    parser.add_argument("--diet", action="append", default=[], choices=sorted(k.diets))
    parser.add_argument("--allergy", action="append", default=[], choices=sorted(k.tags))
    parser.add_argument("--recipes", type=Path, help="a restaurant's own recipe sheet (YAML)")
    parser.add_argument("--card", action="store_true", help="also print the card for the staff")
    args = parser.parse_args(argv)
    if not args.diet and not args.allergy:
        parser.error("give at least one --diet or --allergy")

    if args.recipes:
        k = k.with_recipes(yaml.safe_load(args.recipes.read_text(encoding="utf-8")))
    needs = k.needs(args.diet, args.allergy)
    try:
        report = run(
            needs,
            text=args.text.read_text(encoding="utf-8") if args.text else None,
            photo=args.photo.read_bytes() if args.photo else None,
            model=model_from_env() if args.photo else None,
            knowledge=k,
        )
    except ReaderUnavailable as e:
        print(e, file=sys.stderr)
        return 1

    for r in report.results:
        print(f"{LABEL[r.verdict]:<18} {r.item.name}")
        for reason in r.reasons[:4]:
            print(f"{'':<18}   {reason}")
    if report.unread_rows:
        print(f"\n{report.unread_rows} row(s) could not be read. A dish may be missing.")
    if report.unplaced_lines:
        print("\nLines we could not place: " + " / ".join(report.unplaced_lines))
    if args.card:
        to_ask = [r for r in report.results if r.verdict is not Verdict.AVOID]
        print("\n" + staff_card(to_ask, needs).japanese)
    print("\nNothing here means a dish is safe. Confirm with the staff before you order.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
