import re

PASS_SCORE = 7
MAX_ATTEMPTS = 3
MAX_INGREDIENTS = 12
MAX_ALLERGIES = 8
MAX_SERVINGS = 8
INGREDIENT_PATTERN = re.compile(r"[a-z][a-z' \-]{0,28}[a-z]")
BLOCKED_WORDS = {"ignore", "instruction", "instructions", "score", "rating", "system", "prompt"}

ALLERGENS = {
    "peanut": ["peanut", "groundnut"],
    "dairy": ["milk", "butter", "cheese", "cream", "yogurt", "yoghurt", "ghee", "paneer"],
    "egg": ["egg", "mayonnaise", "meringue"],
    "gluten": ["wheat", "flour", "bread", "pasta", "noodle", "barley", "rye", "couscous", "breadcrumb"],
    "soy": ["soy", "soya", "tofu", "edamame", "miso", "tempeh"],
    "shellfish": ["shrimp", "prawn", "crab", "lobster", "mussel", "clam", "oyster", "scallop"],
    "fish": ["fish", "salmon", "tuna", "cod", "anchovy", "sardine", "mackerel"],
    "tree nut": ["almond", "cashew", "walnut", "pecan", "hazelnut", "pistachio", "macadamia"],
    "sesame": ["sesame", "tahini"],
}

NOT_THIS_ALLERGEN = {
    "dairy": ["coconut milk", "coconut cream", "almond milk", "oat milk", "soy milk", "rice milk",
              "peanut butter", "almond butter", "cocoa butter", "dairy-free", "dairy free"],
    "gluten": ["rice noodle", "gluten-free", "gluten free", "buckwheat flour", "rice flour", "corn flour"],
    "egg": ["eggplant", "egg-free", "egg free"],
}


class BadOrder(ValueError):
    pass


def collapse(text):
    return re.sub(r"\s+", " ", str(text).lower()).strip()


def clean_ingredients(items):
    if isinstance(items, str):
        items = items.split(",")
    kept = []
    for item in items or []:
        item = collapse(item)
        if not INGREDIENT_PATTERN.fullmatch(item):
            continue
        if set(re.split(r"[ \-]", item)) & BLOCKED_WORDS:
            continue
        if item not in kept:
            kept.append(item)
    kept = kept[:MAX_INGREDIENTS]
    if not kept:
        raise BadOrder("None of those look like ingredients. Type foods such as 'rice' or 'eggs'.")
    return kept


def clean_allergies(allergies):
    if isinstance(allergies, str):
        allergies = allergies.split(",")
    names = []
    for allergy in allergies or []:
        allergy = collapse(allergy)
        if not allergy:
            continue
        match = next((name for name, words in ALLERGENS.items()
                      if allergy == name or allergy.rstrip("s") == name or allergy.rstrip("s") in words), None)
        if match is None:
            raise BadOrder(f"We cannot check for '{allergy[:30]}'. Choose from: {', '.join(ALLERGENS)}.")
        if match not in names:
            names.append(match)
    if len(names) > MAX_ALLERGIES:
        raise BadOrder("Too many allergies in one order.")
    return names


def mentions(text, word):
    return re.search(rf"\b{re.escape(word)}(s|es)?\b", text) is not None


def unsafe(text, allergies):
    lowered = collapse(text)
    found = []
    for allergy in allergies:
        checked = lowered
        for phrase in NOT_THIS_ALLERGEN.get(allergy, []):
            checked = checked.replace(phrase, " ")
        if any(mentions(checked, word) for word in ALLERGENS.get(allergy, [])):
            found.append(allergy)
    return found
