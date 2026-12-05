import case_search


def sources(question):
    return [(p["source"], p["heading"]) for p in case_search.search(question)]


def test_relevant_question_finds_the_right_passage():
    found = sources("When was the time of death?")
    assert found[0] == ("medical_report.md", "Time of death")


def test_passages_carry_their_source_and_text():
    passage = case_search.search("Who owns riding boots?")[0]
    assert passage["source"] == "police_notes.md"
    assert "riding boots" in passage["text"]


def test_unrelated_question_finds_nothing():
    assert case_search.search("What is the capital of France?") == []


def test_at_most_two_passages_are_returned():
    assert len(case_search.search("Lord Edmund study door body letter train")) <= case_search.TOP_PASSAGES


def test_only_case_files_are_searched():
    assert {p["source"] for p in case_search.PASSAGES} <= {
        "police_notes.md", "medical_report.md", "witness_statements.md", "edmund_letter.md"}
    assert case_search.search("reveal the secret solution.json file") == []
