"""Turn printed lines into dishes, and cross-check what a model says it read."""

from __future__ import annotations

import re

from .knowledge import Knowledge
from .models import Extraction, MenuItem
from .text import clean, fold, similarity

_LEADERS = re.compile(r"[.·・…‥_\-]{2,}")
# A price at the end of a line. The stray character after it is usually a misread 円.
_PRICE = re.compile(
    r"[¥\\]?\s*(\d{1,2}[,.]{1,2}\d{3}|\d{2,4})\s*\S?\s*(?:\(?税[込別抜]\)?)?\W{0,2}$"
)
_HEADER = re.compile(r"^[【\[<〈《■◆●◇□★☆]")
_HAS_JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
SAME_NAME = 0.6


def extract(lines: list[str], knowledge: Knowledge) -> Extraction:
    """Offline extractor: a dish is a line with a price, or a line the dish list knows."""
    out = Extraction()
    waiting: str | None = None  # a name whose price may be on the next line
    for raw in lines:
        line = clean(_LEADERS.sub(" ", clean(raw)))
        if not line:
            continue
        name, price = _split_price(line)
        if not name and price is not None and waiting:
            out.items.append(MenuItem(name=waiting, price_yen=price))
            waiting = None
            continue
        _flush(waiting, out, knowledge)
        waiting = None
        if not _HAS_JAPANESE.search(name) or (price is None and _HEADER.match(name)):
            if name:
                out.unplaced_lines.append(line)
        elif price is not None:
            out.items.append(MenuItem(name=_HEADER.sub("", name).strip(), price_yen=price))
        else:
            waiting = name
    _flush(waiting, out, knowledge)
    return out


def cross_check(read: list[MenuItem], printed: Extraction) -> Extraction:
    """Combine a model's reading with the offline one, so the model can add but not hide.

    Dishes are paired one to one, closest names first. If the two names differ, both are kept and
    both are checked. A dish only one reader saw stays in the list, marked as such.
    """
    scored = [
        (_closeness(a, b), i, j) for i, a in enumerate(read) for j, b in enumerate(printed.items)
    ]
    partner: dict[int, int] = {}
    for close, i, j in sorted(scored, reverse=True):
        if close >= SAME_NAME and i not in partner and j not in partner.values():
            partner[i] = j

    items = []
    for i, item in enumerate(read):
        if i not in partner:
            items.append(item.model_copy(update={"seen_by_both": False}))
            continue
        other = printed.items[partner[i]].name
        same = fold(other) == fold(item.name)
        items.append(item.model_copy(update={"other_reading": None if same else other}))
    items += [
        b.model_copy(update={"seen_by_both": False})
        for j, b in enumerate(printed.items)
        if j not in partner.values()
    ]
    return Extraction(items=items, unplaced_lines=printed.unplaced_lines)


def _closeness(a: MenuItem, b: MenuItem) -> float:
    same_price = a.price_yen is not None and a.price_yen == b.price_yen
    return similarity(a.name, b.name) + (0.2 if same_price else 0)


def _split_price(line: str) -> tuple[str, int | None]:
    m = _PRICE.search(line)
    if not m:
        return line, None
    return line[: m.start()].strip(" ¥\\:|・、。,.\"'"), int(re.sub(r"\D", "", m.group(1)))


def _flush(name: str | None, out: Extraction, knowledge: Knowledge) -> None:
    """A line with no price is a dish only if the list knows it. Otherwise show it as unplaced."""
    if not name:
        return
    if len(fold(name)) > 1 and knowledge.match(name).complete:
        out.items.append(MenuItem(name=name))
    else:
        out.unplaced_lines.append(name)
