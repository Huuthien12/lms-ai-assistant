import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "lms-dlu-demo"))

from agent_evidence_policy import assess_question
from curated_question_bank import load_curated_question_bank, select_curated_questions
from learning_generation import LearningGenerationService
from backend.services.ai.learning_context import LearningScope, LearningSource, VerifiedLearningContext
from learning_evidence import LearningEvidenceRepository


def _manifest():
    source_ids = ["ssv1:[\"kb\",\"version-1\",\"chunk-1\"]"]
    binding = {"document_id": "doc-1", "document_version_id": "version-1",
               "source_sha256": "hash-1", "publication_status": "ACTIVE",
               "indexed_source_ids": source_ids, "pdf_page": 3}
    questions = []
    for level in ("basic", "intermediate", "advanced"):
        for index in range(2):
            questions.append({"id": f"{level}-{index}", "course_code": "INT2001",
                "difficulty": level, "topic": "REST", "assessment_eligible": False,
                "review_status": "pending_instructor_review", "source_binding": binding})
    return {"questions": questions}


def _active():
    return [{"document_id": "doc-1", "document_version_id": "version-1",
             "source_sha256": "hash-1", "status": "ACTIVE"}]


def test_curated_selection_matches_scope_and_difficulty_without_repeats():
    bank = _manifest()
    selected = select_curated_questions(bank, "INT2001", _active(), "REST", "medium", 10)
    assert [item["id"] for item in selected] == ["intermediate-0", "intermediate-1"]
    assert len({item["id"] for item in selected}) == len(selected)
    assert select_curated_questions(bank, "INT1339", _active(), "REST", "medium", 5) == []
    assert select_curated_questions(bank, "INT2001", _active(), "Web API", "medium", 5) == []


def test_mixed_selection_is_balanced_and_stale_or_retired_sources_are_excluded():
    bank = _manifest()
    selected = select_curated_questions(bank, "INT2001", _active(), None, "mixed", 5)
    counts = {level: sum(item["difficulty"] == level for item in selected)
              for level in ("basic", "intermediate", "advanced")}
    assert counts == {"basic": 2, "intermediate": 2, "advanced": 1}
    stale = [{**_active()[0], "document_version_id": "stale"}]
    assert select_curated_questions(bank, "INT2001", stale, None, "mixed", 5) == []
    retired = [{**_active()[0], "status": "RETIRED"}]
    assert select_curated_questions(bank, "INT2001", retired, None, "mixed", 5) == []


def test_real_manifest_has_150_practice_items_and_no_instructor_approval():
    bank = load_curated_question_bank()
    assert len(bank["questions"]) == 150
    assert len(bank["excluded_questions"]) == 1
    assert len(bank["documents"]) == 6
    assert all(item["assessment_eligible"] is False
               and item["review_status"] == "pending_instructor_review"
               for item in bank["questions"])
    assert bank["instructor_approved"] is False


def test_curated_practice_does_not_count_as_assessed_mastery():
    item = {"question_id": "DT-INT1339-01-001", "question": "A?",
            "options": [{"id": "A", "text": "one"}, {"id": "B", "text": "two"}],
            "correct_option_id": "A", "assessment_use": "practice"}
    result, reason, _ = assess_question("INT1339", "Functions", item, [])
    assert (result, reason) == ("unverified", "generated_practice")


def test_curated_quiz_persists_without_llm_and_keeps_answer_private():
    class Store:
        request = None
        def save_quiz(self, request):
            self.request = request

    store = Store()
    source_id = 'ssv1:["kb","version-1","chunk-1"]'
    context = VerifiedLearningContext(
        scope=LearningScope(owner_id="student-a", course_id="INT2001"),
        kb_id="kb", retrieval_id="receipt-1", text="verified material",
        sources=(LearningSource(source_id=source_id, document_id="doc-1", version="version-1",
                                content_hash="chunk-hash", page=5, provenance_status="verified"),),
    )
    candidate = {"id": "DT-INT2001-01-001", "question": "What is the API?",
        "topic": "REST", "options": [{"id": "A", "text": "one"}, {"id": "B", "text": "two"}],
        "correct_option_id": "A", "explanation": "A grounded explanation.",
        "source_binding": {"document_id": "doc-1", "document_version_id": "version-1",
            "source_sha256": "pdf-hash", "pdf_page": 5, "indexed_source_ids": [source_id]}}
    service = LearningGenerationService(None, None, store, None, context_validator=lambda *_: True)
    import asyncio
    result = asyncio.run(service.generate_curated_quiz(
        context.scope, context, candidates=[candidate], topic="REST",
        question_count=5, difficulty="medium"))
    saved = store.request.questions[0]
    assert result["assessment_mode"] == "practice"
    assert result["source_mode"] == "curated_bank"
    assert result["generated_count"] == 1
    assert "correct_option_id" not in result["questions"][0]
    assert saved["assessment_use"] == "practice"
    assert saved["assessment_eligible"] is False
    assert saved["review_status"] == "pending_instructor_review"
    assert saved["curated_source_binding"]["page"] == 5


def test_practice_answers_are_saved_without_creating_assessed_learning_events():
    class Cursor:
        statements = []
        def execute(self, statement, *args):
            self.statements.append(statement)
    cursor = Cursor()
    repository = LearningEvidenceRepository(lambda: None)
    repository.record_quiz(cursor, attempt_id="attempt", student_id="student-a",
        course_id="INT1339", topic="Functions",
        results=[{"question_id": "draft-1", "correct": True}],
        practice_question_ids={"draft-1"})
    assert cursor.statements == []
