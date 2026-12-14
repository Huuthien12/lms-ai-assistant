"""Synthetic reviewed fixture, with no production policy or database writes."""
import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "lms-dlu-demo"))
import agent_evidence_policy as policy
from backend.services.ai.learning_context import LearningScope, LearningSource, VerifiedLearningContext
from learning_generation import LearningGenerationService, flashcard_matches_target, named_method
from quiz_lifecycle import _trusted_questions
from reviewed_assessment import select_reviewed_questions
from verified_learning_router import GenerationInput, learning_retrieval_query, quiz_retrieval_query


TOPIC = "Giai thừa đệ quy"
SOURCE_HASH = "a4f5c7a8ae16ec9902284920bff60246a36043a191e035cbb4c58ddfa7444489"


def context(owner, *, course="INT1339", version="original", content_hash=SOURCE_HASH):
    scope = LearningScope(owner_id=owner, course_id=course)
    source = LearningSource(source_id=f"source-{owner}", document_id="doc-1", version=version,
                            content_hash=content_hash, provenance_status="verified")
    return VerifiedLearningContext(scope=scope, kb_id="test", retrieval_id=owner,
                                   text="factorial(0) returns 1.", sources=(source,))


@pytest.fixture
def definition(monkeypatch):
    old = context("old-owner")
    question = {"question_id": "original-item", "type": "mcq", "question": "What does factorial(0) return?",
                "options": [{"id": str(i), "text": str(i)} for i in range(4)], "correct_option_id": "1",
                "explanation": "The base case returns 1.",
                "source_metadata": [{"source_id": old.sources[0].source_id}]}
    _, _, digest = policy.assess_question("INT1339", TOPIC, question, old.source_metadata())
    monkeypatch.setattr(policy, "FACTORIAL_ITEM", digest)
    return {"course_id": "INT1339", "topic": TOPIC, "difficulty": "easy",
            "learning_context": old, "questions": [question]}


def test_selection_binds_to_current_scope_and_deduplicates(definition):
    ctx = context("new-owner")
    result = select_reviewed_questions([definition, definition], ctx, TOPIC, 1, "easy")
    assert result[0]["source_metadata"] == [{"source_id": "source-new-owner"}]
    # Duplicate stored definitions must not inflate the number of independent items.
    assert len(select_reviewed_questions([definition, definition], ctx, TOPIC, 2, "easy")) == 1
    assert not select_reviewed_questions([definition], ctx, "Đệ quy", 1, "easy")
    assert not select_reviewed_questions([definition], context("new-owner", course="OTHER"), TOPIC, 1, "easy")
    assert not select_reviewed_questions([definition], context("new-owner", version="replaced"), TOPIC, 1, "easy")
    # A different chunk from the same document version is not the approved
    # evidence fingerprint and must not be treated as assessed evidence.
    assert not select_reviewed_questions(
        [definition], context("new-owner", version="original", content_hash="different-chunk"),
        TOPIC, 1, "easy")
    assert not select_reviewed_questions([definition], ctx, TOPIC, 1, "medium")


def test_generation_rebinds_reviewed_definition_and_preserves_public_key_privacy(definition):
    saved = []
    ctx = context("new-owner")
    model = AsyncMock(side_effect=AssertionError("reviewed selection must not invoke the model"))
    service = LearningGenerationService(SimpleNamespace(generate_grounded_quiz=model), None,
        SimpleNamespace(assessment_candidates=lambda *args: [definition], save_quiz=saved.append),
        None, context_validator=lambda scope, issued: issued is ctx)
    public = asyncio.run(service.generate_quiz(ctx.scope, ctx, topic=TOPIC, question_count=1, difficulty="easy"))
    assert public["assessment_mode"] == "reviewed"
    assert "correct_option_id" not in public["questions"][0]
    assert "explanation" not in public["questions"][0]
    assert saved[0].learning_context.scope == ctx.scope
    question = saved[0].questions[0]
    assert question["question_id"] == definition["questions"][0]["question_id"]
    assert policy.assess_question("INT1339", TOPIC, question, ctx.source_metadata())[0] == "reliable"


def test_generated_copy_of_reviewed_question_stays_practice(definition):
    ctx = context("new-owner")
    question = {**definition["questions"][0], "source_metadata": [{"source_id": "source-new-owner"}]}
    model = AsyncMock(return_value={"questions": [question]})
    saved = []
    service = LearningGenerationService(SimpleNamespace(generate_grounded_quiz=model), None,
        SimpleNamespace(assessment_candidates=lambda *args: [], save_quiz=saved.append),
        None, context_validator=lambda scope, issued: issued is ctx)
    public = asyncio.run(service.generate_quiz(ctx.scope, ctx, topic=TOPIC, question_count=1, difficulty="easy"))
    assert public["assessment_mode"] == "practice"
    stored = _trusted_questions(saved[0].questions, ctx)[0]
    assert policy.assess_question("INT1339", TOPIC, stored, ctx.source_metadata())[:2] == (
        "unverified", "generated_practice")


def test_requested_python_call_name_is_recognized():
    assert named_method("Cách dùng append() với list") == "append"


def test_reviewed_quiz_retrieval_uses_canonical_vietnamese_topic_aliases():
    query = learning_retrieval_query("INT1339", "functions", "functions")
    assert "Hàm trong Python" in query
    assert "functions" in query
    assert learning_retrieval_query("INT1339", None, "generic prompt") == "generic prompt"


def test_reviewed_quiz_route_uses_authorized_scope_course_key():
    # AuthorizedCourseScope has `course_key`, not `course_id`; the old route
    # accessed the missing attribute and returned a generic 503 pre-retrieval.
    scope = SimpleNamespace(course_key="INT1339")
    request = GenerationInput(question="functions", topic="functions", count=1,
                              difficulty="easy", scope_mode="chapter",
                              chapter_id="active-chapter")
    query = quiz_retrieval_query(scope, request)
    assert "Hàm trong Python" in query
    assert "functions" in query


def test_flashcard_requires_known_topic_alias_in_card_content():
    card = {"front_text": "Lệnh continue làm gì?", "back_text": "Chuyển sang lượt lặp tiếp theo."}
    assert flashcard_matches_target(card, "INT1339", "continue")
    assert not flashcard_matches_target(card, "INT1339", "break")


def test_operator_approved_bank_fingerprints_and_case_sensitive_upper_choices():
    assert len(policy.REVIEWED_ITEMS) == 17
    for question_id, item in policy.REVIEWED_ITEMS.items():
        ctx = VerifiedLearningContext(
            scope=LearningScope(owner_id="approved-student", course_id="INT1339"),
            kb_id="test", retrieval_id=question_id,
            text="approved evidence", sources=(LearningSource(
                source_id=item["active_source_id"], document_id=item["active_document_id"],
                version=item["active_source_version"], content_hash=item["active_source_content_hash"],
                page=item["page"],
                provenance_status="verified"),))
        question = {**item["question"],
                    "source_metadata": [{"source_id": ctx.sources[0].source_id}]}
        stored = _trusted_questions([question], ctx)[0]
        assert stored["question_id"] == question_id
        assert policy.assess_question(
            "INT1339", policy.PYTHON_TOPICS[item["topic_id"]][0],
            stored, ctx.source_metadata())[0] == "reliable"

    item = policy.REVIEWED_ITEMS["INT1339-A01-r2"]
    stale = context("approved-student", version=item["active_source_version"], content_hash="different-chunk")
    assert policy.assess_question("INT1339", "functions", item["question"], stale.source_metadata())[:2] == (
        "unverified", "reviewed_item_source_not_current")

    changed = dict(policy.REVIEWED_ITEMS["INT1339-A01-r2"]["question"])
    changed["options"] = list(changed["options"])
    changed["options"][0] = {**changed["options"][0], "text": "tampered"}
    assert policy.assess_question("INT1339", "functions", changed, ctx.source_metadata())[:2] == (
        "invalid", "reviewed_question_binding_mismatch")


def test_approved_function_items_are_page_bound_and_unseen_item_is_preferred():
    items = [policy.REVIEWED_ITEMS[key] for key in ("INT1339-A01-r2", "INT1339-A02-r1")]
    sources = tuple(LearningSource(source_id=item["active_source_id"],
        document_id=item["active_document_id"], version=item["active_source_version"],
        content_hash=item["active_source_content_hash"], page=item["page"],
        provenance_status="verified") for item in items)
    ctx = VerifiedLearningContext(scope=LearningScope(owner_id="approved-student", course_id="INT1339"),
        kb_id="test", retrieval_id="approved-pages", text="approved page evidence", sources=sources)
    definition = {"course_id":"INT1339", "topic":"Hàm trong Python", "difficulty":"easy",
        "questions":[{**item["question"], "source_metadata":[{"source_id":item["active_source_id"]}]}
                     for item in items]}
    first = select_reviewed_questions([definition], ctx, "functions", 1, "easy")
    assert len(first) == 1 and first[0]["question_id"] in {item["question_id"] for item in items}
    next_item = select_reviewed_questions([definition], ctx, "functions", 1, "easy",
                                          {first[0]["question_id"]})
    assert len(next_item) == 1 and next_item[0]["question_id"] != first[0]["question_id"]


def test_unscoped_reviewed_selection_spans_all_active_documents_and_keeps_topic_binding():
    bank=[item for item in policy.REVIEWED_ITEMS.values() if item["difficulty"]=="medium"]
    active_documents={item["active_document_id"] for item in bank}
    assert len(policy.approved_items_for_scope("INT1339","medium",active_documents))==6
    sources=tuple(LearningSource(source_id=item["active_source_id"],document_id=item["active_document_id"],
        version=item["active_source_version"],content_hash=item["active_source_content_hash"],page=item["page"],
        provenance_status="verified") for item in bank)
    ctx=VerifiedLearningContext(scope=LearningScope(owner_id="all-docs-student",course_id="INT1339"),
        kb_id="test",retrieval_id="all-documents",text="Current active source pages.",sources=sources)
    definitions=[]
    for item in bank:
        title=policy.PYTHON_TOPICS[item["topic_id"]][0]
        definitions.append({"course_id":"INT1339","topic":title,"difficulty":"medium",
            "questions":[{**item["question"],"source_metadata":[{"source_id":item["active_source_id"]}]}]})
    selected=select_reviewed_questions(definitions,ctx,None,5,"medium")
    assert len(selected)==5
    assert len({item["question_id"] for item in selected})==5
    assert len({policy.REVIEWED_ITEMS[item["question_id"]]["active_document_id"] for item in selected})>1

    saved=[]
    model=AsyncMock(side_effect=AssertionError("approved questions should avoid model generation"))
    quiz_repository=SimpleNamespace(assessment_candidates=lambda *args:definitions,
        attempted_question_ids=lambda *args:set(),save_quiz=saved.append)
    service=LearningGenerationService(quiz_repository,None,quiz_repository,None,
        context_validator=lambda scope,issued:issued is ctx)
    public=asyncio.run(service.generate_quiz(ctx.scope,ctx,topic="Kiến thức tổng hợp",
        question_count=5,difficulty="medium",require_topic_match=False))
    assert public["assessment_mode"]=="reviewed"
    assert public["requested_count"]==public["generated_count"]==5
    assert public["questions"]
    stored=_trusted_questions(saved[0].questions,ctx)
    assert len(stored)==5
    assert all(item.get("assessment_topic_id") in policy.course_catalog("INT1339") for item in stored)
    model.assert_not_awaited()


def test_reviewed_request_refuses_model_fallback_when_page_binding_is_missing():
    ctx = context("new-owner")
    model = AsyncMock(side_effect=AssertionError("reviewed request must fail closed"))
    service = LearningGenerationService(SimpleNamespace(generate_grounded_quiz=model), None,
        SimpleNamespace(assessment_candidates=lambda *args: [], save_quiz=AsyncMock()), None,
        context_validator=lambda scope, issued: issued is ctx)
    with pytest.raises(ValueError, match="reviewed_question_unavailable"):
        asyncio.run(service.generate_quiz(ctx.scope, ctx, topic="functions", question_count=1,
                                          difficulty="easy", require_reviewed=True))
    model.assert_not_awaited()
