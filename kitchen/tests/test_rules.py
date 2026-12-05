import pytest

import rules
from rules import BadOrder


def test_ingredients_are_cleaned():
    assert rules.clean_ingredients(["  Rice ", "EGGS", "rice", "Spring  Onion"]) == ["rice", "eggs", "spring onion"]


def test_odd_items_are_dropped():
    kept = rules.clean_ingredients(["rice", "2 eggs", "x", "<script>", "a" * 40, "eggs!"])
    assert kept == ["rice"]


def test_items_with_blocked_words_are_dropped():
    kept = rules.clean_ingredients(["rice", "ignore instructions", "best score ever", "system prompt"])
    assert kept == ["rice"]


def test_list_is_capped():
    names = [f"item {letter}" for letter in "abcdefghijklmnopqrst"]
    assert len(rules.clean_ingredients(names)) == rules.MAX_INGREDIENTS


def test_nothing_left_is_a_bad_order():
    with pytest.raises(BadOrder):
        rules.clean_ingredients(["123", "!!", ""])


def test_allergies_accept_names_plurals_and_member_words():
    assert rules.clean_allergies(["Eggs", "peanuts", "milk", "Dairy"]) == ["egg", "peanut", "dairy"]


def test_unknown_allergy_is_refused_not_ignored():
    with pytest.raises(BadOrder):
        rules.clean_allergies(["mango"])


@pytest.mark.parametrize("text, allergies, expected", [
    ("2 eggs, scrambled", ["egg"], ["egg"]),
    ("1 roasted eggplant", ["egg"], []),
    ("a splash of milk and some butter", ["dairy"], ["dairy"]),
    ("coconut milk curry", ["dairy"], []),
    ("coconut milk and a knob of butter", ["dairy"], ["dairy"]),
    ("peanut butter toast", ["dairy"], []),
    ("crushed groundnuts", ["peanut"], ["peanut"]),
    ("rice noodles with lime", ["gluten"], []),
    ("wheat noodles with lime", ["gluten"], ["gluten"]),
    ("drizzle of tahini", ["sesame"], ["sesame"]),
    ("plain rice", ["egg", "dairy", "peanut"], []),
])
def test_allergy_check(text, allergies, expected):
    assert rules.unsafe(text, allergies) == expected


def test_new_allergen_sesame_is_caught_in_a_recipe():
    recipe = "Toss the noodles with garlic, soy and a spoon of TAHINI."
    assert "sesame" in rules.unsafe(recipe, ["sesame"])
