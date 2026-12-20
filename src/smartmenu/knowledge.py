"""The dish list, and looking a printed name up in it.

This is the retrieval step. It fails in three ways, and each has its own answer:
  the dish is not in the list        -> method "none", the person is told to ask
  only part of the name is known     -> method "partial", nothing can be cleared
  the name is close but not the same -> method "similar", findings are weakened to "may"
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import cached_property, lru_cache
from pathlib import Path

import yaml

from .models import Evidence, Match, Needs
from .text import clean, fold, similarity, to_hiragana

DATA = Path(__file__).parent / "data"
SIMILAR_ENOUGH = 0.75


def _load(name: str) -> dict:
    return yaml.safe_load((DATA / f"{name}.yaml").read_text(encoding="utf-8"))


@dataclass
class Knowledge:
    tags: dict = field(default_factory=lambda: _load("tags"))
    diets: dict = field(default_factory=lambda: _load("diets"))
    ingredients: dict = field(default_factory=lambda: _load("ingredients"))
    dishes: dict = field(default_factory=lambda: _load("dishes"))
    modifiers: dict = field(default_factory=lambda: _load("modifiers"))

    def with_recipes(self, sheet: dict) -> Knowledge:
        """Add one restaurant's own recipes. They win over the general list.

        Same format as dishes.yaml. An ingredient we have no tags for is an error, because
        ignoring it would hide whatever it contains.
        """
        for dish, d in sheet.items():
            unknown = {*d["always"], *d.get("often", [])} - self.ingredients.keys()
            if unknown:
                raise ValueError(f"{dish}: unknown ingredients {sorted(unknown)}")
        printed = {fold(ja) for d in sheet.values() for ja in d["ja"]}
        general = {
            dish: d | {"ja": kept}
            for dish, d in self.dishes.items()
            if (kept := [ja for ja in d["ja"] if fold(ja) not in printed])
        }
        return replace(self, dishes=general | sheet)

    # ---- what a person avoids

    def needs(self, diets: list[str] = (), allergens: list[str] = ()) -> Needs:
        needs = Needs(has_allergy=bool(allergens))
        for key in diets:
            diet = self.diets[key]
            needs.avoid |= set(diet["avoid"])
            needs.ask |= set(diet.get("ask", []))
            needs.labels_en.append(diet["en"])
            needs.labels_ja.append(diet["ja"])
        for key in allergens:
            needs.avoid.add(key)
            needs.labels_en.append(f"Allergy: {self.tags[key]['en']}")
            needs.labels_ja.append(self.tags[key]["ja"])
        needs.ask -= needs.avoid
        return needs

    # ---- what a printed name tells us

    def match(self, printed: str) -> Match:
        name = clean(printed)
        rest, set_meal = self._strip_set_words(fold(name))
        found, rest, whole = self._find_dishes(rest)

        evidence: list[Evidence] = []
        for dish in found:
            evidence += self._recipe(dish, "recipe")
        evidence += self._printed_ingredients(name)
        if set_meal:
            for key in self.modifiers["set_meal"]["adds"]:
                evidence += self._tags_of(key, "set meal", weaken=True)

        if found:
            complete = not self._strip_neutral(rest)
            method = "exact" if whole or complete else "partial"
            return Match(dishes=found, method=method, complete=complete, evidence=evidence)

        close = self._closest(name)
        if close:
            evidence += self._recipe(close, "similar name", weaken=True)
            return Match(dishes=[close], method="similar", evidence=evidence)
        return Match(evidence=evidence)

    # ---- internals

    @cached_property
    def _aliases(self) -> list[tuple[str, str]]:
        """(spelling key, dish id), longest first so 焼きそば wins over そば."""
        pairs = [(fold(ja), dish) for dish, d in self.dishes.items() for ja in d["ja"]]
        return sorted(pairs, key=lambda p: -len(p[0]))

    @cached_property
    def _words(self) -> list[tuple[str, str]]:
        """(printed word, ingredient id), longest first so 牛乳 wins over 牛."""
        pairs = [
            (to_hiragana(clean(w)), key)
            for key, ing in self.ingredients.items()
            for w in ing.get("words", [])
        ]
        return sorted(pairs, key=lambda p: -len(p[0]))

    def _find_dishes(self, rest: str) -> tuple[list[str], str, bool]:
        for alias, dish in self._aliases:
            if alias == rest:
                return [dish], "", True
        found = []
        for alias, dish in self._aliases:
            if len(alias) > 1 and alias in rest:
                found.append(dish)
                rest = rest.replace(alias, "|", 1)
        return found, rest, False

    def _strip_set_words(self, key: str) -> tuple[str, bool]:
        hit = False
        for word in self.modifiers["set_meal"]["words"]:
            if fold(word) in key:
                key, hit = key.replace(fold(word), ""), True
        return key, hit

    def _strip_neutral(self, rest: str) -> str:
        for word in sorted(self.modifiers["neutral"], key=len, reverse=True):
            rest = rest.replace(fold(word), "")
        return rest.strip("|()[]「」、, ")

    def _closest(self, name: str) -> str | None:
        names = [(ja, dish) for dish, d in self.dishes.items() for ja in d["ja"]]
        score, dish = max((similarity(name, ja), dish) for ja, dish in names)
        return dish if score >= SIMILAR_ENOUGH else None

    def _printed_ingredients(self, name: str) -> list[Evidence]:
        text, evidence = to_hiragana(name), []
        for word, key in self._words:
            if word in text:
                text = text.replace(word, "|")
                evidence += self._tags_of(key, "printed name")
        return evidence

    def _recipe(self, dish: str, source: str, weaken: bool = False) -> list[Evidence]:
        d = self.dishes[dish]
        evidence = [e for k in d["always"] for e in self._tags_of(k, source, weaken)]
        evidence += [e for k in d.get("often", []) for e in self._tags_of(k, source, True)]
        return evidence

    def _tags_of(self, key: str, source: str, weaken: bool = False) -> list[Evidence]:
        ing = self.ingredients[key]
        sure = "may" if weaken else "contains"
        return [
            Evidence(tag=t, level=level, ingredient=key, source=source)
            for level, tags in ((sure, ing.get("contains", [])), ("may", ing.get("may", [])))
            for t in tags
        ]


@lru_cache(maxsize=1)
def default_knowledge() -> Knowledge:
    return Knowledge()
