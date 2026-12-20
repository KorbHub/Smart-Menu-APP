from collections import Counter

from smartmenu.text import fold


def test_the_allergen_list_matches_the_2026_revision(k):
    count = Counter(t["list"] for t in k.tags.values())
    assert (count["mandatory"], count["recommended"]) == (9, 20)


def test_every_reference_exists(k):
    for name, ing in k.ingredients.items():
        assert set(ing.get("contains", []) + ing.get("may", [])) <= k.tags.keys(), name
    for name, dish in k.dishes.items():
        assert set(dish["always"] + dish.get("often", [])) <= k.ingredients.keys(), name
    for name, diet in k.diets.items():
        assert set(diet["avoid"] + diet.get("ask", [])) <= k.tags.keys(), name
    assert set(k.modifiers["set_meal"]["adds"]) <= k.ingredients.keys()


def test_no_spelling_points_to_two_dishes(k):
    spellings = Counter(fold(ja) for d in k.dishes.values() for ja in set(map(fold, d["ja"])))
    assert [s for s, n in spellings.items() if n > 1] == []


def test_every_listed_allergen_can_be_found_by_some_ingredient(k):
    covered = {t for i in k.ingredients.values() for t in i.get("contains", [])}
    assert k.tags.keys() <= covered
