"""The web app's case-file topic chips must find the passage they promise (web/app/utils/notebook.ts)."""
import re
from pathlib import Path

import pytest

import case_search

NOTEBOOK = Path(__file__).resolve().parents[2] / "web" / "app" / "utils" / "notebook.ts"


def chips():
    text = NOTEBOOK.read_text(encoding="utf-8")
    found = re.findall(r"query: ('[^']*'|\"[^\"]*\"), heading: ('[^']*'|\"[^\"]*\")", text)
    return [(q[1:-1], h[1:-1]) for q, h in found]


@pytest.mark.skipif(not NOTEBOOK.exists(), reason="web app not present")
def test_there_are_chips():
    assert len(chips()) >= 10


@pytest.mark.skipif(not NOTEBOOK.exists(), reason="web app not present")
@pytest.mark.parametrize("query,heading", chips())
def test_each_chip_finds_its_passage_first(query, heading):
    found = case_search.search(query)
    assert found, f"{query!r} finds nothing"
    assert found[0]["heading"] == heading


def test_natural_questions_really_do_miss():
    # why the chips exist: asking "who did it?" matches no passage at all
    assert case_search.search("Who did it?") == []
