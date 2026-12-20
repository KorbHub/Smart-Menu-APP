"""Japanese text helpers shared by the extractor and the matcher."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

_CJK = r"[\u3040-\u30ff\u3400-\u9fff々〆ー]"
_SPACE_BETWEEN_CJK = re.compile(rf"(?<={_CJK})\s+(?={_CJK})")


def clean(text: str) -> str:
    """Full-width to half-width, and remove the spaces OCR puts between Japanese characters."""
    text = unicodedata.normalize("NFKC", text).strip()
    return re.sub(r"\s+", " ", _SPACE_BETWEEN_CJK.sub("", text))


def to_hiragana(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def fold(text: str) -> str:
    """A spelling key that survives common OCR slips.

    Katakana becomes hiragana and the voicing marks go, so a misread "天ぶらうとん"
    has the same key as "天ぷらうどん".
    """
    text = to_hiragana(clean(text)).replace(" ", "").lower()
    decomposed = unicodedata.normalize("NFD", text)
    return unicodedata.normalize(
        "NFC", "".join(c for c in decomposed if c not in "\u3099\u309a")
    )


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, fold(a), fold(b), autojunk=False).ratio()
