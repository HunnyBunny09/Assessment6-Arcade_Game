from crewai.flow.flow import Flow, listen, or_, router, start
from pydantic import BaseModel, Field

import crew
import logs
import rules
from models import Recipe


class CookState(BaseModel):
    ingredients: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    servings: int = 2
    usable: list[str] = Field(default_factory=list)
    feedback: str = ""
    attempt: int = 0
    rounds: list[dict] = Field(default_factory=list)
    outcome: str = ""
    served: dict | None = None
    rejected: list[str] = Field(default_factory=list)
    set_aside: list[str] = Field(default_factory=list)
    reason: str = ""
    progress: list[str] = Field(default_factory=list)


def recipe_text(recipe):
    return " ".join([recipe.title, *recipe.ingredients, *recipe.steps])


class CookingFlow(Flow[CookState]):
    def note(self, line):
        self.state.progress.append(line)

    @start()
    def inspect_pantry(self):
        self.note("The pantry inspector is checking your ingredients.")
        report = crew.inspect_pantry(self.state.ingredients)
        listed = {rules.collapse(item) for item in self.state.ingredients}
        usable = []
        for item in report.usable:
            item = rules.collapse(item)
            if item in listed and item not in usable:
                usable.append(item)
        self.state.rejected = [item for item in self.state.ingredients if item not in usable]
        self.state.set_aside = [item for item in usable if rules.unsafe(item, self.state.allergies)]
        self.state.usable = [item for item in usable if item not in self.state.set_aside]
        if self.state.set_aside:
            self.note("Set aside because of your allergies: " + ", ".join(self.state.set_aside) + ".")
        if not self.state.usable:
            self.state.reason = "Nothing on that list is food the kitchen can cook with."

    @listen(or_(inspect_pantry, "redo"))
    def cook(self):
        if not self.state.usable:
            return None
        self.state.attempt += 1
        self.note(f"The chef is cooking (attempt {self.state.attempt} of {rules.MAX_ATTEMPTS}).")
        recipe, nutrition = crew.cook(self.state.usable, self.state.allergies, self.state.servings, self.state.feedback)
        self.note("The nutritionist has reviewed the recipe.")
        return {"recipe": recipe.model_dump(), "nutrition": nutrition.model_dump()}

    @router(cook)
    def check_and_judge(self, dish):
        if dish is None:
            return "refuse"
        recipe = Recipe.model_validate(dish["recipe"])
        clashes = rules.unsafe(recipe_text(recipe), self.state.allergies)
        if clashes:
            logs.log_event("warning", "allergy_check_failed", game="kitchen", attempt=self.state.attempt,
                           clashes=len(clashes))
            self.state.rounds.append({"attempt": self.state.attempt, "title": recipe.title,
                                      "score": None, "comment": "Refused by the allergy check.", "improvement": ""})
            self.state.reason = "The dish contained " + ", ".join(clashes) + ", which you said you are allergic to."
            return "refuse"
        self.note("The food critic is tasting the dish.")
        verdict = crew.judge(recipe)
        # the critic's improvement note is shown to the player too (it is the critic's output about the finished
        # recipe, never the player's text), so the player can see what the redo is asked to fix
        self.state.rounds.append({"attempt": self.state.attempt, "title": recipe.title,
                                  "score": verdict.score, "comment": verdict.comment,
                                  "improvement": verdict.improvement[:300]})
        logs.log_event("info", "critic_verdict", game="kitchen", attempt=self.state.attempt, score=verdict.score,
                       passed=verdict.score >= rules.PASS_SCORE)
        if verdict.score >= rules.PASS_SCORE:
            self.state.served = {**dish, "score": verdict.score, "comment": verdict.comment}
            return "serve"
        if self.state.attempt < rules.MAX_ATTEMPTS:
            self.state.feedback = verdict.improvement
            self.note(f"The critic gave {verdict.score}/10. Back to the kitchen.")
            return "redo"
        self.state.reason = f"The critic was still not satisfied after {rules.MAX_ATTEMPTS} attempts."
        return "refuse"

    @listen("serve")
    def serve_dish(self):
        self.state.outcome = "served"
        self.note("Dish served!")

    @listen("refuse")
    def refuse_dish(self):
        self.state.outcome = "refused"
        self.state.served = None
        self.note("No dish was served.")
