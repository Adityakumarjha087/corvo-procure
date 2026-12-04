"""Item matcher tests on a small synthetic item master, so they run without the task kit."""
import pytest

from app.engine.matcher import ItemMatcher, normalise
from app.engine.model import Item

ITEMS = {
    "I1": Item("I1", "Ball Bearing 6205", "NOS", "Bearings", "MRO", 120.0),
    "I2": Item("I2", "Ball Bearing 6305", "NOS", "Bearings", "MRO", 180.0),
    "I3": Item("I3", "Safety Gloves Leather", "PAIR", "PPE", "MRO", 90.0),
    "I4": Item("I4", "Hydraulic Cylinder 50mm", "NOS", "Hydraulics", "MRO", 5400.0),
}


@pytest.fixture
def matcher():
    return ItemMatcher(ITEMS)


def test_normalise_expands_short_forms_and_drops_noise():
    assert normalise("Hyd cyl 50mm - URGENT please") == "hydraulic cylinder 50mm"
    assert normalise("") == ""
    assert normalise(None) == ""


def test_normalise_turns_inch_marks_into_words():
    assert normalise('2" pipe') == "2 inch pipe"


def test_a_known_item_code_wins_without_scoring(matcher):
    result = matcher.match("i3", "something unrelated")
    assert result["item_code"] == "I3"
    assert result["method"] == "item_code"
    assert result["score"] == 1.0
    assert result["candidates"] == []


def test_an_unknown_code_falls_back_to_the_description_and_says_so(matcher):
    result = matcher.match("ZZ9", "Safety Gloves Leather")
    assert result["item_code"] == "I3"
    assert result["method"] == "description"
    assert "ZZ9" in result["note"]


def test_exact_description_scores_one(matcher):
    result = matcher.match(None, "Ball Bearing 6205")
    assert result["item_code"] == "I1"
    assert result["score"] == 1.0
    assert result["ambiguous"] is False


def test_short_form_description_still_matches(matcher):
    assert matcher.match(None, "hyd cyl 50mm")["item_code"] == "I4"


def test_spec_tokens_must_agree(matcher):
    ranked = matcher.score_all("Ball Bearing 6305")
    assert ranked[0].item_code == "I2"
    assert ranked[0].score > ranked[1].score


def test_unrelated_text_is_not_matched_to_any_item(matcher):
    result = matcher.match(None, "quantum flux capacitor")
    assert result["item_code"] is None
    assert result["method"] == "no_match"
    assert len(result["candidates"]) <= 3


def test_blank_description_has_no_candidates(matcher):
    assert matcher.score_all("   ") == []
    assert matcher.match(None, "")["item_code"] is None


def test_matching_unit_of_measure_ranks_above_a_mismatch():
    items = {
        "A": Item("A", "Cable Tie 200mm", "PACK", "Electrical", "MRO", 50.0),
        "B": Item("B", "Cable Tie 200mm", "NOS", "Electrical", "MRO", 5.0),
    }
    ranked = ItemMatcher(items).score_all("Cable Tie 200mm", uom="nos")
    assert [c.item_code for c in ranked] == ["B", "A"]
    assert ranked[0].score > ranked[1].score
