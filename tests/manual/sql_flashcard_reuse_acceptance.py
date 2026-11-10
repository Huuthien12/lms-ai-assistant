"""Opt-in real SQL acceptance for Flashcard reuse; touches one named disposable database."""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pyodbc
import pytest
from dotenv import dotenv_values

pyodbc.pooling = False
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "lms-dlu-demo")]

from backend.services.ai.learning_context import LearningScope, LearningSource, VerifiedLearningContext
from learning_evidence import FlashcardRegistration, FlashcardReviewRequest, LearningEvidenceRepository
from quiz_lifecycle import QuizRepository
from verified_learning_repository import VerifiedLearningRepository


def _card(identifier, front, back, *, version="v1", content_hash="hash-a"):
    context = VerifiedLearningContext(
        scope=LearningScope(owner_id="student-a", course_id="course-a"), kb_id="kb-a",
        retrieval_id="synthetic-receipt-" + identifier, text="Synthetic verified source.",
        sources=(LearningSource(source_id="source-a", document_id="chapter-a", version=version,
                                content_hash=content_hash, provenance_status="verified"),))
    return FlashcardRegistration(flashcard_id=identifier, course_id="course-a", topic="chapter-a",
                                 front_text=front, back_text=back, owner_id="student-a",
                                 learning_context=context)


@pytest.fixture(scope="module")
def sql_store():
    config = {**dotenv_values(ROOT / ".env"), **os.environ}
    name = os.environ["SQL_ACCEPTANCE_DB_NAME"]
    assert re.fullmatch(r"codex_acceptance_[a-z0-9_]+", name) and name != "LMS_DeepTutor"
    driver = config.get("LMS_DB_DRIVER") or "ODBC Driver 17 for SQL Server"
    server = config.get("LMS_DB_SERVER") or "localhost"
    template = f"DRIVER={{{driver}}};SERVER={server};DATABASE={{database}};Trusted_Connection=yes;TrustServerCertificate=yes;Connection Timeout=5;"
    master = pyodbc.connect(template.replace("{database}", "master"), autocommit=True)
    connections = []
    created = False

    def connect():
        connection = pyodbc.connect(template.replace("{database}", name))
        connections.append(connection)
        return connection

    def scalar(sql, *args):
        with connect() as connection:
            return connection.cursor().execute(sql, *args).fetchone()[0]

    try:
        assert master.cursor().execute("SELECT DB_ID(?)", name).fetchone()[0] is None
        master.execute(f"CREATE DATABASE [{name}]")
        created = True
        assert scalar("SELECT DB_NAME()") == name
        evidence = LearningEvidenceRepository(connect)
        quizzes = QuizRepository(connect, evidence)
        store = VerifiedLearningRepository(connect, quizzes, evidence)
        evidence.ensure_schema(); quizzes.ensure_schema(); store.ensure_schema()
        yield store, evidence, scalar, name
    finally:
        for connection in connections:
            connection.close()
        if created:
            assert re.fullmatch(r"codex_acceptance_[a-z0-9_]+", name) and name != "LMS_DeepTutor"
            master.execute(f"DROP DATABASE [{name}]")
            assert master.cursor().execute("SELECT DB_ID(?)", name).fetchone()[0] is None
            print("OWNED_SQL_TEST_DATABASE_REMOVED; PRODUCTION_DATABASE_MODIFIED=False")
        master.close()


def _attempt(store, attempt_id):
    with store.connect() as connection:
        cursor = connection.cursor()
        cursor.execute("INSERT INTO dbo.QuizDefinitions (quiz_id,course_id,topic,difficulty,questions_json,created_at) VALUES (?,?,?,?,?,SYSUTCDATETIME())",
                       "quiz-" + attempt_id, "course-a", "chapter-a", "easy", "[]")
        cursor.execute("INSERT INTO dbo.QuizAttempts (attempt_id,quiz_id,student_id,course_id,status,started_at) VALUES (?,?,?,'course-a','SUBMITTED',SYSUTCDATETIME())",
                       attempt_id, "quiz-" + attempt_id, "student-a")
        connection.commit()


def _publish(store, scope, attempt_id, cards, reused=(), questions=None):
    reservation = store.reserve_review_batch(attempt_id, scope, {"chapters": ["chapter-a"]})
    assert reservation["status"] == "PENDING"
    identifiers = [card.flashcard_id for card in [*cards, *reused]]
    result = store.publish_review_batch(
        reservation["batch_id"], reservation["lease_id"], scope, cards,
        {identifier: "chapter-a" for identifier in identifiers},
        {card.flashcard_id: {"context": {"synthetic": True}} for card in cards},
        reused_cards=reused,
        batch_provenance={"wrong_question_ids_by_card": questions or {}, "contexts_by_card": {identifier: {"synthetic": True} for identifier in identifiers}})
    assert result["status"] == "READY"
    return reservation, result


def test_real_sql_flashcard_reuse_reactivation_atomicity_and_concurrency(sql_store):
    store, evidence, scalar, name = sql_store
    scope = SimpleNamespace(owner_ref="student-a", course_key="course-a")
    learning_scope = LearningScope(owner_id="student-a", course_id="course-a")
    original = _card("card-original", "What is RPC?", "A remote procedure call style API.")
    _attempt(store, "attempt-one")
    first, _ = _publish(store, scope, "attempt-one", [original], questions={original.flashcard_id: ["wrong-one"]})
    assert scalar("SELECT COUNT(*) FROM dbo.Flashcards WHERE flashcard_id=?", original.flashcard_id) == 1
    assert scalar("SELECT COUNT(*) FROM dbo.ReviewBatchCards WHERE batch_id=?", first["batch_id"]) == 1
    assert json.loads(scalar("SELECT provenance_json FROM dbo.ReviewBatches WHERE batch_id=?", first["batch_id"]))["wrong_question_ids_by_card"][original.flashcard_id] == ["wrong-one"]

    evidence.review(original.flashcard_id, FlashcardReviewRequest(student_id="student-a", rating="GOOD", review_id="good-before-reuse"), scope=learning_scope)
    assert store.flashcard_review_state(original.flashcard_id, learning_scope)["needs_review"] is False
    _attempt(store, "attempt-two")
    new_card = _card("card-new", "What is REST?", "An architectural style for resources.")
    second, _ = _publish(store, scope, "attempt-two", [new_card], [original], {original.flashcard_id: ["wrong-two"], new_card.flashcard_id: ["wrong-three"]})
    assert scalar("SELECT COUNT(*) FROM dbo.Flashcards") == 2
    assert scalar("SELECT COUNT(*) FROM dbo.ReviewBatchCards WHERE batch_id=?", second["batch_id"]) == 2
    assert store.flashcard_review_state(original.flashcard_id, learning_scope)["needs_review"] is True
    assert scalar("SELECT COUNT(*) FROM dbo.FlashcardReviews WHERE flashcard_id=?", original.flashcard_id) == 1
    assert store.reserve_review_batch("attempt-two", scope, {}) == {"batch_id": second["batch_id"], "status": "READY"}

    evidence.review(original.flashcard_id, FlashcardReviewRequest(student_id="student-a", rating="AGAIN", review_id="again"), scope=learning_scope)
    assert store.flashcard_review_state(original.flashcard_id, learning_scope)["needs_review"] is True
    for rating in ("HARD", "GOOD", "EASY"):
        attempt = "attempt-" + rating.lower(); _attempt(store, attempt)
        _publish(store, scope, attempt, [], [original], {original.flashcard_id: ["wrong-" + rating.lower()]})
        evidence.review(original.flashcard_id, FlashcardReviewRequest(student_id="student-a", rating=rating, review_id="review-" + rating.lower()), scope=learning_scope)
        assert store.flashcard_review_state(original.flashcard_id, learning_scope)["needs_review"] is False
    assert scalar("SELECT COUNT(*) FROM dbo.Flashcards WHERE flashcard_id=?", original.flashcard_id) == 1
    assert scalar("SELECT COUNT(*) FROM dbo.FlashcardReviews WHERE flashcard_id=?", original.flashcard_id) == 5
    assert scalar("SELECT COUNT(*) FROM dbo.LearningEvents WHERE event_type='FLASHCARD_REVIEW' AND student_id='student-a'") == 5
    assert store.progress_counts(scope)["reviewed_flashcards"] == 5
    assert evidence.mastery_for("student-a", "course-a", "chapter-a")[0]["evidence_count"] == 5
    reloaded = VerifiedLearningRepository(store.connect, store.quizzes, LearningEvidenceRepository(store.connect))
    assert reloaded.flashcard_review_state(original.flashcard_id, learning_scope)["needs_review"] is False
    with pytest.raises(ValueError, match="learning_scope_forbidden"):
        store.reserve_review_batch("attempt-one", SimpleNamespace(owner_ref="student-b", course_key="course-a"), {})
    with pytest.raises(ValueError, match="learning_scope_forbidden"):
        store.reserve_review_batch("attempt-one", SimpleNamespace(owner_ref="student-a", course_key="course-b"), {})
    _attempt(store, "attempt-provenance")
    provenance = store.reserve_review_batch("attempt-provenance", scope, {"chapters": ["chapter-a"]})
    tampered = original.model_copy(update={"learning_context": original.learning_context.model_copy(update={"sources": (
        LearningSource(source_id="source-a", document_id="chapter-a", version="retired-v2", content_hash="hash-a", provenance_status="verified"),)})})
    with pytest.raises(ValueError, match="flashcard_context_unavailable"):
        store.publish_review_batch(provenance["batch_id"], provenance["lease_id"], scope, [],
            {tampered.flashcard_id: "chapter-a"}, {}, reused_cards=[tampered])
    assert scalar("SELECT COUNT(*) FROM dbo.ReviewBatchCards WHERE batch_id=?", provenance["batch_id"]) == 0

    _attempt(store, "attempt-race")
    reservation = store.reserve_review_batch("attempt-race", scope, {"chapters": ["chapter-a"]})
    race_card = _card("card-race", "When use RPC?", "For action-oriented operations.")
    def publish_race():
        return store.publish_review_batch(reservation["batch_id"], reservation["lease_id"], scope, [race_card],
            {race_card.flashcard_id: "chapter-a", original.flashcard_id: "chapter-a"},
            {race_card.flashcard_id: {"context": {"synthetic": True}}}, reused_cards=[original],
            batch_provenance={"wrong_question_ids_by_card": {race_card.flashcard_id: ["wrong-race"], original.flashcard_id: ["wrong-reuse"]}})
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: publish_race(), range(2)))
    assert all(outcome["status"] == "READY" for outcome in outcomes)
    assert scalar("SELECT COUNT(*) FROM dbo.Flashcards WHERE flashcard_id=?", race_card.flashcard_id) == 1
    assert scalar("SELECT COUNT(*) FROM dbo.ReviewBatchCards WHERE batch_id=?", reservation["batch_id"]) == 2

    _attempt(store, "attempt-rollback")
    rollback = store.reserve_review_batch("attempt-rollback", scope, {"chapters": ["chapter-a"]})
    rollback_card = _card("card-rollback", "What is HTTP?", "A web transfer protocol.")
    with store.connect() as connection:
        connection.cursor().execute("CREATE TRIGGER dbo.fail_reuse_mapping ON dbo.ReviewBatchCards AFTER INSERT AS BEGIN THROW 51000, 'injected', 1; END")
        connection.commit()
    try:
        with pytest.raises(ValueError, match="persistence_failure"):
            store.publish_review_batch(rollback["batch_id"], rollback["lease_id"], scope, [rollback_card],
                {rollback_card.flashcard_id: "chapter-a", original.flashcard_id: "chapter-a"},
                {rollback_card.flashcard_id: {"context": {"synthetic": True}}}, reused_cards=[original])
    finally:
        with store.connect() as connection:
            connection.cursor().execute("DROP TRIGGER dbo.fail_reuse_mapping")
            connection.commit()
    assert scalar("SELECT COUNT(*) FROM dbo.Flashcards WHERE flashcard_id=?", rollback_card.flashcard_id) == 0
    assert scalar("SELECT COUNT(*) FROM dbo.ReviewBatchCards WHERE batch_id=?", rollback["batch_id"]) == 0
    assert scalar("SELECT status FROM dbo.ReviewBatches WHERE batch_id=?", rollback["batch_id"]) == "PENDING"
    assert name.startswith("codex_acceptance_") and name != "LMS_DeepTutor"
