import pytest

from smartmenu.pipeline import run
from smartmenu.staff_card import staff_card


def test_hidden_fish_stock_is_found(verdicts):
    """The case from the interviews: nothing in these names says fish."""
    menu = "だし巻き卵 580円\nきつねうどん 650円\n味噌汁 150円"
    assert set(verdicts(menu, diets=["no_fish"]).values()) == {"avoid"}


def test_hidden_alcohol_is_found_for_halal(verdicts):
    assert verdicts("親子丼 820円", diets=["halal"]) == {"親子丼": "avoid"}


def test_a_set_meal_brings_miso_soup(verdicts):
    assert verdicts("唐揚げ 600円", diets=["no_fish"]) == {"唐揚げ": "no_known_conflict"}
    assert verdicts("唐揚げ定食 850円", diets=["no_fish"]) == {"唐揚げ定食": "ask"}


@pytest.mark.parametrize("name", ["店長の気まぐれ", "謎の煮込み", "ゴーヤチャンプルー"])
def test_an_unknown_dish_is_never_cleared(verdicts, name):
    assert verdicts(f"{name} 800円", allergens=["peanut"]) == {name: "ask"}


def test_the_person_is_told_when_we_do_not_know_the_dish(k):
    [result] = run(k.needs(allergens=["peanut"]), text="謎の煮込み 800円").results
    assert result.reasons == ["This dish is not in our list, so we do not know what is in it."]


def test_half_known_names_are_never_cleared(verdicts):
    assert verdicts("特選おまかせ枝豆 500円", allergens=["egg"]) == {"特選おまかせ枝豆": "ask"}


def test_an_ingredient_printed_in_an_unknown_name_still_counts(verdicts):
    assert verdicts("海老と季節野菜の蒸し物 900円", allergens=["shrimp"]) == {
        "海老と季節野菜の蒸し物": "avoid"
    }


def test_misread_characters_still_match(verdicts):
    assert verdicts("天ぶらうとん 890円", allergens=["shrimp"]) == {"天ぶらうとん": "avoid"}


def test_milk_is_not_beef(k):
    """牛乳 starts with the character for beef."""
    ingredients = {e.ingredient for e in k.match("牛乳プリン").evidence}
    assert "milk" in ingredients and "beef" not in ingredients


def test_lines_that_are_not_dishes_are_shown_not_dropped(k):
    report = run(k.needs(diets=["vegan"]), text="本日のおすすめ\n枝豆 350円")
    assert report.unplaced_lines == ["本日のおすすめ"]


def test_a_priced_line_with_a_marker_is_a_dish_not_a_heading(verdicts):
    assert verdicts("★味噌汁 150円", diets=["no_fish"]) == {"味噌汁": "avoid"}


def test_every_verdict_other_than_clear_has_a_reason(k, menus):
    for menu in menus:
        for diet in k.diets:
            for r in run(k.needs(diets=[diet]), text="\n".join(menu["lines"])).results:
                assert r.reasons or r.verdict == "no_known_conflict"


def test_a_restaurants_own_recipe_wins(k):
    own = k.with_recipes({"house_miso": {"ja": ["味噌汁"], "en": "Miso soup", "always": ["miso"]}})
    needs = k.needs(diets=["no_fish"])
    assert run(needs, text="味噌汁 150円", knowledge=k).results[0].verdict == "avoid"
    assert run(needs, text="味噌汁 150円", knowledge=own).results[0].verdict == "no_known_conflict"


def test_a_recipe_sheet_with_an_unknown_ingredient_is_refused(k):
    with pytest.raises(ValueError, match="moon dust"):
        k.with_recipes({"x": {"ja": ["謎"], "en": "?", "always": ["moon dust"]}})


def test_the_staff_card_asks_about_shared_oil_only_for_allergies(k):
    for needs, asks in [(k.needs(allergens=["shrimp"]), True), (k.needs(diets=["halal"]), False)]:
        card = staff_card(run(needs, text="フライドポテト 380円").results, needs)
        assert ("同じ油" in card.japanese) is asks
        assert "フライドポテト（380円）" in card.japanese
