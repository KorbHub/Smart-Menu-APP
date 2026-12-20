"""The types that pass between the steps."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Verdict(StrEnum):
    """There is deliberately no "safe". The app cannot see the kitchen."""

    AVOID = "avoid"
    ASK = "ask"
    NO_KNOWN_CONFLICT = "no_known_conflict"


class MenuItem(BaseModel):
    name: str
    price_yen: int | None = None
    # False when a model returned a name that the second reader could not find on the page.
    grounded: bool = True


class Extraction(BaseModel):
    items: list[MenuItem] = Field(default_factory=list)
    # Printed lines that were not turned into dishes. Shown to the person, never dropped silently.
    unplaced_lines: list[str] = Field(default_factory=list)


class Evidence(BaseModel):
    """Why a tag is linked to a dish: tag <- ingredient <- where the ingredient came from."""

    tag: str
    level: Literal["contains", "may"]
    ingredient: str
    source: Literal["recipe", "printed name", "set meal", "similar name"]


class Match(BaseModel):
    """What the dish list knows about a printed name."""

    dishes: list[str] = Field(default_factory=list)
    method: Literal["exact", "partial", "similar", "none"] = "none"
    # True only when every part of the printed name is accounted for.
    complete: bool = False
    evidence: list[Evidence] = Field(default_factory=list)


class Needs(BaseModel):
    """What one person avoids. Never sent to a model and never written to the trace."""

    avoid: set[str] = Field(default_factory=set)
    ask: set[str] = Field(default_factory=set)
    labels_en: list[str] = Field(default_factory=list)
    labels_ja: list[str] = Field(default_factory=list)
    has_allergy: bool = False


class ItemResult(BaseModel):
    item: MenuItem
    match: Match
    verdict: Verdict
    reasons: list[str]


class Trace(BaseModel):
    """What happened on one run. Holds no photo, no menu text and no dietary needs."""

    reader: str = ""
    model: str | None = None
    fallback: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    ms: dict[str, float] = Field(default_factory=dict)
    items: int = 0
    ungrounded_items: int = 0
    added_back_items: int = 0


class Report(BaseModel):
    results: list[ItemResult]
    unplaced_lines: list[str]
    # Rows of the photo that have ink on them but could not be read.
    unread_rows: int = 0
    trace: Trace
