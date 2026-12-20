"""The verdict. Plain rules, no model.

One idea holds the file together: a dish is only cleared when we know its whole name and
nothing linked to it conflicts. Every other path ends in "ask" or "avoid".
"""

from __future__ import annotations

from .knowledge import Knowledge
from .models import Evidence, ItemResult, Match, MenuItem, Needs, Verdict


def check(item: MenuItem, needs: Needs, knowledge: Knowledge) -> ItemResult:
    match = knowledge.match(item.name)
    if item.other_reading:  # the readers disagree, so whatever either name implies counts
        match.evidence += knowledge.match(item.other_reading).evidence

    sure = [e for e in match.evidence if e.tag in needs.avoid and e.level == "contains"]
    unsure = [e for e in match.evidence if e.tag in needs.avoid and e.level == "may"]
    unsure += [e for e in match.evidence if e.tag in needs.ask]
    doubts = _doubts(item, match, knowledge)

    if sure:
        verdict = Verdict.AVOID
    elif unsure or doubts:
        verdict = Verdict.ASK
    else:
        verdict = Verdict.NO_KNOWN_CONFLICT

    reasons = list(dict.fromkeys(_explain(sure + unsure, knowledge) + doubts))
    return ItemResult(item=item, match=match, verdict=verdict, reasons=reasons)


def _doubts(item: MenuItem, match: Match, knowledge: Knowledge) -> list[str]:
    """Reasons not to clear a dish that have nothing to do with a listed ingredient."""
    doubts = []
    if not item.seen_by_both:
        doubts.append("Only one of our two readers saw this dish.")
    if item.other_reading:
        doubts.append(f"Our two readers disagree. It may say {item.other_reading}.")
    if match.method == "none":
        doubts.append("This dish is not in our list, so we do not know what is in it.")
    elif match.method == "similar":
        dish = knowledge.dishes[match.dishes[0]]
        doubts.append(f"The name is hard to read. It looks like {dish['ja'][0]}.")
    elif not match.complete:
        doubts.append("We know only part of this name.")
    return doubts


def _explain(evidence: list[Evidence], knowledge: Knowledge) -> list[str]:
    """One line per ingredient, strongest finding first."""
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for level in ("contains", "may"):
        for e in evidence:
            stronger = level == "may" and ("contains", e.ingredient) in {k[:2] for k in grouped}
            if e.level == level and not stronger:
                grouped.setdefault((level, e.ingredient, e.source), []).append(e.tag)

    lines = []
    for (level, ingredient, source), tags in grouped.items():
        ing = knowledge.ingredients[ingredient]
        what = " and ".join(dict.fromkeys(knowledge.tags[t]["en"] for t in tags))
        line = f"{what}, from {ing['en']} ({ing['ja']})"
        line = f"possibly {line}" if level == "may" else line
        line += " in the side dishes of the set" if source == "set meal" else ""
        lines.append(line[0].upper() + line[1:])
    return lines
