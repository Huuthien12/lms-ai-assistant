from pathlib import Path
import json
import math
import random

import pytest

from curated_flashcard_bank import (
    eligible_curated_flashcards,
    load_curated_flashcard_bank,
    scoped_flashcard_id,
    select_curated_flashcards,
)


@pytest.fixture(scope="module")
def bank():
    return load_curated_flashcard_bank()


@pytest.fixture(scope="module")
def active(bank):
    return [{
        "course_id": item["course_code"],
        "document_id": item["document_id"],
        "document_version_id": item["document_version_id"],
        "source_sha256": item["sha256"],
        "artifact_sha256": item["publication_artifact_sha256"],
        "status": "ACTIVE",
    } for item in bank["documents"]]


def test_manifest_is_bound_to_single_authoring_source_and_practice_policy(bank):
    authored = json.loads((Path(__file__).parents[1] / "DeepTutor_Flashcard_Bank_v1" / "flashcard_bank.json").read_text(encoding="utf-8"))
    assert len(bank["flashcards"]) == len(authored["flashcards"]) == 180
    assert len(bank["documents"]) == 6
    assert bank["excluded_flashcards"] == []
    assert all(card["assessment_eligible"] is False
               and card["review_status"] == "pending_instructor_review"
               and card["selection_status"] == "practice_pending_instructor_review"
               for card in bank["flashcards"])


@pytest.mark.parametrize("document", [
    "5.pdf", "Chuong 2.pdf", "Chuong 3.pdf", "S02_Web_Application_Architectures.pdf",
    "S03_Restful_API_and_API_Design.pdf", "S04_ASPNET10_Minimal_WebAPI.pdf",
])
@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard", "mixed"])
def test_each_active_pdf_supports_each_difficulty_and_unique_five_and_ten_card_decks(bank, active, document, difficulty):
    binding = next(item for item in bank["documents"] if item["filename"] == document)
    for count in (5, 10):
        selected, available = select_curated_flashcards(
            bank, binding["course_code"], active, None, difficulty, count, binding["document_id"])
        assert len(selected) == min(count, available)
        assert available == {"easy": 11, "medium": 11, "hard": 8, "mixed": 30}[difficulty]
        assert len({card["id"] for card in selected}) == len(selected)
        assert {card["source_binding"]["document_id"] for card in selected} == {binding["document_id"]}
        if difficulty != "mixed":
            authored = {"easy": "basic", "medium": "intermediate", "hard": "advanced"}[difficulty]
            assert all(card["difficulty"] == authored for card in selected)


@pytest.mark.parametrize("course,expected", [("INT1339", 90), ("INT2001", 90)])
def test_course_and_mixed_level_selection(bank, active, course, expected):
    selected, available = select_curated_flashcards(bank, course, active, None, "mixed", 20)
    assert available == expected
    assert len(selected) == 20
    assert len({card["id"] for card in selected}) == 20
    assert {card["course_code"] for card in selected} == {course}
    counts = {level: sum(card["difficulty"] == level for card in selected)
              for level in ("basic", "intermediate", "advanced")}
    assert max(counts.values()) - min(counts.values()) <= 1


def test_topic_exactness_zero_count_and_unavailable_publication(bank, active):
    card = bank["flashcards"][0]
    selected, available = select_curated_flashcards(
        bank, card["course_code"], active, card["topic"], "mixed", 20)
    assert selected and available == len(selected)
    assert all(item["topic"] == card["topic"] for item in selected)
    assert select_curated_flashcards(bank, card["course_code"], active, "No eligible topic", "mixed", 5) == ([], 0)
    retired = [{**item, "status": "RETIRED"} for item in active]
    assert select_curated_flashcards(bank, card["course_code"], retired, None, "mixed", 5) == ([], 0)


def test_stale_version_or_hash_and_cross_course_bindings_are_excluded(bank, active):
    first = active[0]
    stale = [{**item, "document_version_id": "stale"} if item["document_id"] == first["document_id"] else item for item in active]
    assert not eligible_curated_flashcards(bank, first["course_id"], stale, document_id=first["document_id"])
    stale_hash = [{**item, "artifact_sha256": "stale"} if item["document_id"] == first["document_id"] else item for item in active]
    assert not eligible_curated_flashcards(bank, first["course_id"], stale_hash, document_id=first["document_id"])
    other_course = "INT2001" if first["course_id"] == "INT1339" else "INT1339"
    assert all(item["course_code"] == other_course
               for item in eligible_curated_flashcards(bank, other_course, active))


def test_difficult_review_is_prioritized_without_repeating_one_topic(bank, active):
    candidates = eligible_curated_flashcards(bank, "INT1339", active)
    difficult = next(item for item in candidates if item["difficulty"] == "basic")
    states = {difficult["id"]: {"rating": "AGAIN", "reviewed_at": "2026-12-14T10:00:00+00:00"}}
    selected, _ = select_curated_flashcards(bank, "INT1339", active, None, "easy", 8, review_states=states)
    assert selected[0]["id"] == difficult["id"]
    assert len({item["topic"] for item in selected}) > 1


def test_flashcard_identity_is_stable_but_isolated_by_owner_and_course():
    original = scoped_flashcard_id("student-a", "INT1339", "DT-FC-INT1339-01-001")
    assert original == scoped_flashcard_id("student-a", "INT1339", "DT-FC-INT1339-01-001")
    assert original != scoped_flashcard_id("student-b", "INT1339", "DT-FC-INT1339-01-001")
    assert original != scoped_flashcard_id("student-a", "INT2001", "DT-FC-INT1339-01-001")
    assert len(original) <= 64


def test_authored_python_examples_have_the_expected_behavior():
    def max2num(a, b=100): return max(a, b)
    assert max2num(10) == 100 and max2num(10, 20) == 20
    assert (lambda x, y: x*y)(3, 2) == 6
    assert round(11/3, 2) == 3.67
    assert 10 <= random.randrange(10, 20) < 20
    assert math.sqrt(81) == 9.0
    assert "  Python  ".strip().lower() == "python"
    values=[3,1,2]; values.sort(reverse=True); assert values == [3,2,1]
    assert type((10,20,30,40)[1:3]) is tuple
    data={"k1":100}; assert "k1" in data; del data["k1"]; assert data == {}
    assert set([1,2,3,1]) == {1,2,3}
    assert {1,20,15}.difference({20,8,10}) == {1,15}
    assert {1,15}.issubset({1,20,15}) is True
    matrix=[[0]*3]*2; matrix[0][0]=1; assert matrix == [[1,0,0],[1,0,0]]
    assert list(range(10,0,-2)) == [10,8,6,4,2]
    assert list(range(2,11,2)) == [2,4,6,8,10]
    def while_else(value):
        while value > 0: value -= 1
        else: return "normal"
    def for_else(values):
        for value in values:
            if value < 0: break
        else: return "normal"
        return "broken"
    assert while_else(1) == "normal"
    assert for_else([1,2]) == "normal" and for_else([1,-1,2]) == "broken"
