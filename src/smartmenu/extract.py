"""Turn printed lines into dishes, and cross-check what a model says it read."""

from __future__ import annotations

import re

from .knowledge import Knowledge
from .models import Extraction, MenuItem
from .text import clean, fold, similarity

_LEADERS = re.compile(r"[.·・…‥_\-]{2,}")
# A price at the end of a line. The last part allows one stray character, because OCR often
# misreads 円.
_PRICE = re.compile(r"[¥\\]?\s*(\d{1,2}[,.]{1,2}\d{3}|\d{2,4})\s*\S?\s*(?:\(?税[込別抜]\)?)?\W{0,2}$")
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
        if not _HAS_JAPANESE.search(name) or _HEADER.match(name):
            if name:
                out.unplaced_lines.append(line)
        elif price is not None:
            out.items.append(MenuItem(name=name, price_yen=price))
        else:
            waiting = name
    _flush(waiting, out, knowledge)
    return out


def cross_check(read: list[MenuItem], printed: Extraction) -> tuple[Extraction, int]:
    """Combine a model's reading with the offline one, so the model can add but not hide.

    A name the offline reader cannot find is kept but marked ungrounded, which stops it being
    cleared. A dish the model left out is added back. Returns the result and how many were added.
    """
    lines = [i.name for i in printed.items] + printed.unplaced_lines
    items = [i.model_copy(update={"grounded": _is_printed(i.name, lines)}) for i in read]
    missing = [i for i in printed.items if not _is_printed(i.name, [r.name for r in read])]
    merged = Extraction(items=items + missing, unplaced_lines=printed.unplaced_lines)
    return merged, len(missing)


def _is_printed(name: str, lines: list[str]) -> bool:
    return any(similarity(name, line) >= SAME_NAME for line in lines)


def _split_price(line: str) -> tuple[str, int | None]:
    m = _PRICE.search(line)
    if not m:
        return line, None
    return line[: m.start()].strip(" ¥\\:|・\"'"), int(re.sub(r"\D", "", m.group(1)))


def _flush(name: str | None, out: Extraction, knowledge: Knowledge) -> None:
    """A line with no price is a dish only if the list knows it. Otherwise show it as unplaced."""
    if not name:
        return
    if len(fold(name)) > 1 and knowledge.match(name).complete:
        out.items.append(MenuItem(name=name))
    else:
        out.unplaced_lines.append(name)
