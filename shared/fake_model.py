FAKE_ANSWERS = {
    "mystery": "I have told the constable everything I know, Detective. It was a dreadful night, and the storm drowned out every sound in the house.",
    "kitchen": '{"usable": ["rice", "egg", "eggs", "spinach", "garlic", "onion", "carrot", "carrots", "chicken", "tomato", "tomatoes", "potato", "potatoes", "peas", "pepper", "mushroom", "mushrooms", "cheese", "milk", "bread", "noodles", "tofu", "broccoli", "ham", "corn"], "rejected": [], "title": "Golden Fridge Fried Rice", "ingredients": ["2 cups cooked rice", "2 eggs", "1 handful spinach", "1 clove garlic, chopped", "1 tablespoon soy sauce", "1 tablespoon oil"], "steps": ["Heat the oil in a wide pan and soften the garlic.", "Scramble the eggs in the pan, then push them to one side.", "Add the rice and stir-fry until hot.", "Stir in the spinach and soy sauce until the leaves wilt, then serve."], "calories_per_serving": 420, "tip": "Add a handful of frozen peas for extra fibre.", "score": 8, "comment": "Simple, warming and well balanced.", "improvement": "Add something crunchy on top for texture."}',
    "quiz": '{"question": "Which planet is known as the Red Planet?", "options": ["Venus", "Mars", "Jupiter", "Mercury"], "correct": 1, "choice": 1, "reason": "Its dusty surface is rich in iron oxide, which looks red.", "line": "Eyes on the board, contestants. Here comes the next one!"}',
}


def fake_reply(game):
    return FAKE_ANSWERS[game]
