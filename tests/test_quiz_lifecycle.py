import copy
import sys
from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


sys.path.insert(0, str(Path(__file__).parents[1] / "lms-dlu-demo"))
from quiz_lifecycle import (  # noqa: E402
    QuizDefinitionRequest, QuizRepository, StartAttemptRequest, _trusted_questions,
    _validate_answers, _public_submission_result, _verified_chapter_topics, create_quiz_router,
)
from backend.services.ai.learning_context import LearningScope, LearningSource, VerifiedLearningContext
SCOPE = LearningScope(owner_id="student-1", course_id="course-1")

from backend.services.ai.grading_service import GradingService  # noqa: E402
from backend.services.ai.quiz_service import QuizService  # noqa: E402
from learning_evidence import FlashcardRegistration, FlashcardReviewRequest, LearningEvidenceRepository  # noqa: E402
from learning_workflow import LearningWorkflowRepository, create_workflow_router  # noqa: E402


QUESTIONS = [{
    "question_id": "q1", "question": "One?", "type": "mcq",
    "options": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}],
    "correct_option_id": "a", "explanation": "Because.",
}]


class Row(tuple):
    pass


class MemoryConnection:
    """Small transactional DB-API fake: contract tests only, not SQL Server proof."""
    def __init__(self, state):
        self.state, self.snapshot, self.rowcount = state, None, 0

    def __enter__(self): return self
    def __exit__(self, *_): return False
    def cursor(self): return MemoryCursor(self)
    def commit(self): self.snapshot = None
    def rollback(self):
        if self.snapshot is not None:
            self.state.clear(); self.state.update(self.snapshot); self.snapshot = None


class MemoryCursor:
    def __init__(self, conn): self.conn, self.result, self.rowcount = conn, None, 0
    def execute(self, sql, *params):
        values = params
        statement = " ".join(sql.split())
        state = self.conn.state
        if statement.startswith("SET XACT_ABORT"):
            self.conn.snapshot = copy.deepcopy(state)
        elif statement.startswith("INSERT INTO dbo.QuizDefinitions"):
            quiz_id, course_id, topic, difficulty, questions_json, created_at, context_json = values
            state["definitions"][quiz_id] = (course_id, topic, difficulty, questions_json, context_json, created_at)
        elif statement.startswith("SELECT course_id, topic, difficulty"):
            row = state["definitions"].get(values[0]); self.result = None if row is None else Row(row[:5])
        elif statement.startswith("SELECT attempt_id, started_at"):
            self.result = next((Row((a["id"], a["started_at"])) for a in state["attempts"].values()
                                if a["quiz_id"] == values[0] and a["student_id"] == values[1] and a["status"] == "IN_PROGRESS"), None)
        elif statement.startswith("INSERT INTO dbo.QuizAttempts"):
            attempt_id, quiz_id, student_id, course_id, started_at = values
            if any(a["quiz_id"] == quiz_id and a["student_id"] == student_id and a["status"] == "IN_PROGRESS" for a in state["attempts"].values()):
                raise RuntimeError("filtered unique index")
            state["attempts"][attempt_id] = {"id": attempt_id, "quiz_id": quiz_id, "student_id": student_id, "course_id": course_id, "status": "IN_PROGRESS", "started_at": started_at, "submitted_at": None}
        elif statement.startswith("SELECT quiz_id, status"):
            attempt = state["attempts"].get(values[0]); self.result = None if attempt is None else Row((attempt["quiz_id"], attempt["status"], attempt["student_id"], attempt["course_id"]))
        elif statement.startswith("INSERT INTO dbo.QuizAnswers"):
            if state.get("fail_answers"):
                raise RuntimeError("simulated write failure")
            attempt_id, question_id, selected, correct = values
            state["answers"][(attempt_id, question_id)] = (selected, correct)
        elif statement.startswith("UPDATE dbo.QuizAttempts"):
            attempt = state["attempts"].get(values[1])
            self.rowcount = int(attempt is not None and attempt["status"] == "IN_PROGRESS")
            if self.rowcount:
                attempt["status"], attempt["submitted_at"] = "SUBMITTED", values[0]
        return self
    def fetchone(self): return self.result


def state_repo():
    state = {"definitions": {}, "attempts": {}, "answers": {}}
    return state, QuizRepository(lambda: MemoryConnection(state))


def stored_quiz(repo):
    repo.save_quiz(QuizDefinitionRequest(quiz_id="quiz-1", course_id="course-1", topic="topic", difficulty="easy", questions=QUESTIONS))


def test_trusted_definition_and_recursive_public_contract():
    trusted = _trusted_questions(QUESTIONS)
    assert trusted[0]["correct_option_id"] == "a"
    public = QuizService.to_public_result({"questions": trusted})
    def walk(value):
        if isinstance(value, dict):
            assert not ({"correct_option_id", "correct_answer", "answer_key"} & value.keys())
            for item in value.values(): walk(item)
        elif isinstance(value, list):
            for item in value: walk(item)
    walk(public)


def test_trusted_definition_retains_only_question_source_ids_for_review_mapping():
    trusted = _trusted_questions([{**QUESTIONS[0], "source_metadata": [
        {"source_id": "verified-source", "document_id": "document-a", "title": "private.pdf"},
        {"source_id": 4},
    ]}])
    assert trusted[0]["source_metadata"] == [{"source_id": "verified-source"}]
    assert "source_metadata" not in QuizService.to_public_result({"questions": trusted})["questions"][0]


def test_trusted_definition_binds_question_to_verified_chapter_provenance():
    context=VerifiedLearningContext(scope=SCOPE,kb_id="kb",retrieval_id="receipt",text="verified",
        sources=(LearningSource(source_id="verified-source",document_id="chapter-a",version="v1",
                                content_hash="hash",provenance_status="verified"),))
    trusted=_trusted_questions([{**QUESTIONS[0],"source_metadata":[{"source_id":"verified-source"}]}],context)
    assert trusted[0]["trusted_provenance"] == {"version":1,"bindings":[
        {"source_id":"verified-source","chapter_id":"chapter-a","version":"v1","content_hash":"hash"}]}
    assert "trusted_provenance" not in QuizService.to_public_result({"questions":trusted})["questions"][0]


def test_only_unambiguous_trusted_provenance_becomes_a_chapter_topic():
    questions=[
        {"question_id":"good","trusted_provenance":{"version":1,"bindings":[{"chapter_id":"chapter-a"}]}},
        {"question_id":"legacy"},
        {"question_id":"ambiguous","trusted_provenance":{"version":1,"bindings":[{"chapter_id":"a"},{"chapter_id":"b"}]}},
    ]
    assert _verified_chapter_topics(questions)=={"good":"chapter-a"}


def test_trusted_definition_without_verified_binding_stays_p5_compatible_but_p6_ineligible():
    context=VerifiedLearningContext(scope=SCOPE,kb_id="kb",retrieval_id="receipt",text="verified",
        sources=(LearningSource(source_id="other",document_id="chapter-a",version="v1",
                                content_hash="hash",provenance_status="verified"),))
    trusted=_trusted_questions([{**QUESTIONS[0],"source_metadata":[{"source_id":"unmatched"}]}],context)
    assert "trusted_provenance" not in trusted[0]


def test_start_is_idempotent_and_enforces_course_and_quiz():
    _, repo = state_repo(); stored_quiz(repo)
    request = StartAttemptRequest(quiz_id="quiz-1", course_id="course-1", student_id="student-1")
    first, second = repo.start(request), repo.start(request)
    assert first["status"] == "IN_PROGRESS" and first["attempt_id"] == second["attempt_id"]
    with pytest.raises(ValueError, match="course_mismatch"):
        repo.start(StartAttemptRequest(quiz_id="quiz-1", course_id="other", student_id="student-1"))
    with pytest.raises(ValueError, match="quiz_not_found"):
        repo.start(StartAttemptRequest(quiz_id="missing", course_id="course-1", student_id="student-1"))


def test_submit_persists_deterministic_grading_and_rejects_second_submit():
    state, repo = state_repo(); stored_quiz(repo)
    attempt = repo.start(StartAttemptRequest(quiz_id="quiz-1", course_id="course-1", student_id="student-1"))
    result = repo.submit(attempt["attempt_id"], [{"question_id": "q1", "selected_option_id": "a"}], GradingService(), scope=SCOPE)
    assert result["score_percent"] == 100 and state["answers"][(attempt["attempt_id"], "q1")] == ("a", True)
    assert state["attempts"][attempt["attempt_id"]]["status"] == "SUBMITTED"
    assert isinstance(state["attempts"][attempt["attempt_id"]]["submitted_at"], datetime)
    with pytest.raises(ValueError, match="already_submitted"):
        repo.submit(attempt["attempt_id"], [], GradingService(), scope=SCOPE)


@pytest.mark.parametrize("answers, code", [
    ([{"question_id": "missing", "selected_option_id": "a"}], "invalid_question"),
    ([{"question_id": "q1", "selected_option_id": "missing"}], "invalid_option"),
    ([{"question_id": "q1", "selected_option_id": "a"}, {"question_id": "q1", "selected_option_id": "b"}], "invalid_question"),
])
def test_submission_validation_rejects_untrusted_answers(answers, code):
    with pytest.raises(ValueError, match=code):
        _validate_answers(_trusted_questions(QUESTIONS), answers)


def test_submission_rollback_leaves_no_partial_answers_or_status_change():
    state, repo = state_repo(); stored_quiz(repo)
    attempt = repo.start(StartAttemptRequest(quiz_id="quiz-1", course_id="course-1", student_id="student-1"))
    state["fail_answers"] = True
    with pytest.raises(ValueError, match="persistence_failure"):
        repo.submit(attempt["attempt_id"], [{"question_id": "q1", "selected_option_id": "a"}], GradingService(), scope=SCOPE)
    assert state["answers"] == {}
    assert state["attempts"][attempt["attempt_id"]]["status"] == "IN_PROGRESS"


def test_definition_is_reloaded_by_a_fresh_repository_instance():
    state, repo = state_repo(); stored_quiz(repo)
    reconstructed = QuizRepository(lambda: MemoryConnection(state))
    assert reconstructed.quiz("quiz-1")["questions"][0]["correct_option_id"] == "a"


def test_http_contract_is_public_safe_and_sanitizes_errors():
    _, repo = state_repo()
    app = FastAPI(); app.include_router(create_quiz_router(repo, scope_dependency=lambda: SCOPE, writer_dependency=lambda: None))
    with TestClient(app) as client:
        created = client.post("/internal/quizzes", json={
            "quiz_id": "quiz-1", "course_id": "course-1", "topic": "topic",
            "difficulty": "easy", "questions": QUESTIONS,
        })
        assert created.status_code == 200
        assert "correct_option_id" not in created.text and "explanation" not in created.text
        missing = client.post("/quiz-attempts/missing/submit", json={"answers": []})
        assert missing.status_code == 404
    assert missing.json()["detail"] == {"code": "attempt_not_found", "message": "Quiz request could not be completed."}


def test_http_submit_response_projects_only_grading_facts():
    _, repo = state_repo()
    app = FastAPI(); app.include_router(create_quiz_router(repo, scope_dependency=lambda: SCOPE, writer_dependency=lambda: None))
    with TestClient(app) as client:
        client.post("/internal/quizzes", json={
            "quiz_id": "quiz-1", "course_id": "course-1", "topic": "topic",
            "difficulty": "easy", "questions": QUESTIONS,
        })
        attempt = client.post("/quizzes/quiz-1/attempts", json={
            "quiz_id": "quiz-1", "course_id": "course-1", "student_id": "student-1",
        }).json()
        response = client.post(f"/quiz-attempts/{attempt['attempt_id']}/submit", json={
            "answers": [{"question_id": "q1", "selected_option_id": "a"}],
        })
    assert response.status_code == 200
    assert response.json() == {
        "attempt_id": attempt["attempt_id"], "status": "SUBMITTED",
        "submitted_at": response.json()["submitted_at"], "score_percent": 100.0,
        "correct_count": 1, "total_questions": 1,
        "results": [{"question_id": "q1", "correct": True, "selected_option_id": "a"}],
    }


def test_submit_projection_drops_untrusted_grader_fields_recursively():
    public = _public_submission_result("attempt", datetime.now(), {
        "score_percent": 100, "correct_count": 1, "total_questions": 1,
        "results": [{"question_id": "q1", "correct": True, "selected_option_id": "a",
                     "correct_option_id": "a", "source_metadata": {"answer_key": "a"}}],
        "trusted_quiz_definition": {"correct_answer": "a"},
    })
    def walk(value):
        if isinstance(value, dict):
            assert not ({"correct_option_id", "correct_answer", "answer_key", "trusted_quiz_definition", "source_metadata", "explanation"} & value.keys())
            for nested in value.values(): walk(nested)
        elif isinstance(value, list):
            for nested in value: walk(nested)
    walk(public)


class EvidenceConnection:
    def __init__(self, state): self.state, self.snapshot = state, None
    def __enter__(self): return self
    def __exit__(self, *_): return False
    def cursor(self): return EvidenceCursor(self)
    def commit(self): self.snapshot = None
    def rollback(self):
        if self.snapshot is not None: self.state.clear(); self.state.update(self.snapshot); self.snapshot = None


class EvidenceCursor:
    def __init__(self, conn): self.conn, self.result, self.rowcount = conn, None, 0
    def execute(self, sql, *values):
        sql, s = " ".join(sql.split()), self.conn.state
        if sql.startswith("SET XACT_ABORT"): self.conn.snapshot = copy.deepcopy(s)
        elif sql.startswith("SELECT r.flashcard_id, f.topic, f.artifact_json FROM dbo.FlashcardReviews"):
            self.result=[Row((review[1],s["cards"][review[1]][1],s["cards"][review[1]][2]))
                         for review in s["reviews"].values()
                         if review[0]==values[0] and s["cards"].get(review[1],(None,))[0]==values[1]]
        elif sql.startswith("SELECT course_id, topic, artifact_json FROM dbo.Flashcards"):
            row = s["cards"].get(values[0]); self.result = Row(row) if row else None
        elif sql.startswith("INSERT INTO dbo.Flashcards"):
            s["cards"][values[0]] = (values[1], values[2], values[4])
        elif sql.startswith("SELECT student_id, flashcard_id, rating FROM dbo.FlashcardReviews"):
            review = s["reviews"].get(values[0]); self.result = Row((review[0], review[1], review[2])) if review else None
        elif sql.startswith("SELECT TOP 1 rating, reviewed_at FROM dbo.FlashcardReviews"):
            reviews=[review for review in s["reviews"].values()
                     if review[1]==values[0] and review[0]==values[1]]
            self.result=Row((reviews[-1][2],reviews[-1][3])) if reviews else None
        elif sql.startswith("INSERT INTO dbo.FlashcardReviews"):
            if s.get("fail_review"): raise RuntimeError("review failure")
            s["reviews"][values[0]] = values[1:]
        elif sql.startswith("INSERT INTO dbo.LearningEvents"):
            if s.get("fail_event"): raise RuntimeError("event failure")
            kind = "quiz" if "QUIZ_ANSWER" in sql else "flashcard"
            s["events"].append({"student_id": values[1], "course_id": values[2], "topic": values[3], "type": kind, "correct": values[5] if kind == "quiz" else None, "rating": values[5] if kind == "flashcard" else None})
        elif sql.startswith("SELECT event_type, correct, rating FROM dbo.LearningEvents"):
            events = [e for e in s["events"] if (e["student_id"], e["course_id"], e["topic"]) == values]
            self.result = [Row(("QUIZ_ANSWER" if e["type"] == "quiz" else "FLASHCARD_REVIEW", e["correct"], e["rating"])) for e in events]
        elif sql.startswith("UPDATE dbo.TopicMastery"):
            key = (values[5], values[6], values[7]); self.rowcount = int(key in s["mastery"])
            if self.rowcount: s["mastery"][key] = values[:5]
        elif sql.startswith("INSERT INTO dbo.TopicMastery"):
            s["mastery"][(values[1], values[2], values[3])] = values[4:9]
        elif sql.startswith("SELECT topic, mastery_score"):
            rows = [(topic, *value) for (student, course, topic), value in s["mastery"].items() if student == values[0] and course == values[1] and (len(values) == 2 or topic == values[2])]
            self.result = [Row(row) for row in rows]
        return self
    def fetchone(self): return self.result
    def fetchall(self): return self.result or []


def evidence_repo():
    state = {"cards": {}, "reviews": {}, "events": [], "mastery": {}}
    return state, LearningEvidenceRepository(lambda: EvidenceConnection(state))


def test_flashcard_registry_review_idempotency_and_server_scope():
    state, repo = evidence_repo()
    repo.register_flashcard(FlashcardRegistration(flashcard_id="card-1", course_id="course-1", topic="topic-1", front_text="Front", back_text="Back", owner_id="student-1"))
    repo.register_flashcard(FlashcardRegistration(flashcard_id="card-1", course_id="course-1", topic="topic-1", front_text="Front", back_text="Back", owner_id="student-1"))
    result = repo.review("card-1", FlashcardReviewRequest(student_id="student-1", rating="GOOD", review_id="review-1"), scope=SCOPE)
    assert result["mastery"]["mastery_score"] == 75
    assert state["events"] == [{"student_id": "student-1", "course_id": "course-1", "topic": "topic-1", "type": "flashcard", "correct": None, "rating": "GOOD"}]
    assert repo.review("card-1", FlashcardReviewRequest(student_id="student-1", rating="GOOD", review_id="review-1"), scope=SCOPE)["status"] == "RECORDED"
    assert len(state["reviews"]) == len(state["events"]) == 1
    status=repo.latest_review("card-1",SCOPE)
    assert status["reviewed"] is True and status["needs_review"] is False
    assert status["latest_rating"]=="GOOD" and status["review_schedule_supported"] is False
    with pytest.raises(ValueError, match="learning_scope_forbidden"):
        repo.review("card-1", FlashcardReviewRequest(student_id="student-2", rating="GOOD", review_id="review-1"), scope=SCOPE)
    with pytest.raises(ValueError, match="idempotency_conflict"):
        repo.review("card-1", FlashcardReviewRequest(student_id="student-1", rating="EASY", review_id="review-1"), scope=SCOPE)


def test_document_review_counts_require_current_single_document_provenance():
    state, repo = evidence_repo()
    def register_and_review(card_id, topic, sources):
        context=VerifiedLearningContext(scope=SCOPE,kb_id="kb",retrieval_id="receipt-"+card_id,
            text="Verified learning context.",sources=tuple(sources))
        repo.register_flashcard(FlashcardRegistration(flashcard_id=card_id,course_id=SCOPE.course_id,
            topic=topic,front_text="Front",back_text="Back",owner_id=SCOPE.owner_id,learning_context=context))
        repo.review(card_id,FlashcardReviewRequest(student_id=SCOPE.owner_id,rating="GOOD",
            review_id="review-"+card_id),scope=SCOPE)
    register_and_review("current", "loop", [LearningSource(source_id="source-17/chunk-a",document_id="17",
        version="v1",content_hash="hash-a",provenance_status="verified")])
    register_and_review("stale", "loop", [LearningSource(source_id="source-17/chunk-old",document_id="17",
        version="v0",content_hash="hash-old",provenance_status="verified")])
    register_and_review("ambiguous", "loop", [
        LearningSource(source_id="source-17/chunk-b",document_id="17",version="v1",
            content_hash="hash-b",provenance_status="verified"),
        LearningSource(source_id="source-18/chunk-a",document_id="18",version="v1",
            content_hash="hash-c",provenance_status="verified"),
    ])
    counts, topic_counts=repo.document_review_counts(SCOPE,{
        "17":{("source-17/chunk-a","v1","hash-a"),("source-17/chunk-b","v1","hash-b")},
        "18":{("source-18/chunk-a","v1","hash-c")},
    })
    assert counts=={"17":1,"18":0}
    assert topic_counts=={"17":0,"18":0}
    assert len(state["reviews"])==len(state["events"])==3


def test_unknown_card_and_event_failure_roll_back_review_path():
    state, repo = evidence_repo()
    with pytest.raises(ValueError, match="flashcard_not_found"):
        repo.review("forged", FlashcardReviewRequest(student_id="student-1", rating="GOOD", review_id="review-1"), scope=SCOPE)
    assert not state["reviews"] and not state["events"] and not state["mastery"]
    repo.register_flashcard(FlashcardRegistration(flashcard_id="card-1", course_id="course-1", topic="topic-1", front_text="Front", back_text="Back", owner_id="student-1")); state["fail_event"] = True
    with pytest.raises(ValueError, match="persistence_failure"):
        repo.review("card-1", FlashcardReviewRequest(student_id="student-1", rating="GOOD", review_id="review-1"), scope=SCOPE)
    assert not state["reviews"] and not state["events"] and not state["mastery"]


def test_review_request_forbids_client_mastery_and_scope_fields():
    with pytest.raises(Exception):
        FlashcardReviewRequest(student_id="student", rating="GOOD", review_id="review", course_id="forged")


class WorkflowConnection:
    def __init__(self, state): self.state = state
    def __enter__(self): return self
    def __exit__(self, *_): return False
    def cursor(self): return WorkflowCursor(self.state)


class WorkflowCursor:
    def __init__(self, state): self.state, self.result = state, None
    def execute(self, sql, *values):
        if sql.startswith("SELECT quiz_id, student_id, status, course_id FROM dbo.QuizAttempts"):
            row = self.state.get("attempt") if values[0] == "attempt-1" else None
            self.result = Row(row) if row else None
        elif sql.startswith("SELECT questions_json"):
            self.result = Row(("[]", None, "course-1"))
        elif sql.startswith("SELECT question_id, selected_option_id, correct"):
            self.result = [Row(row) for row in self.state["answers"]]
        return self
    def fetchone(self): return self.result
    def fetchall(self): return self.result or []


def test_review_uses_submitted_owner_state_and_is_safely_degraded():
    state = {"attempt": ("quiz-1", "student-1", "SUBMITTED", "course-1"), "answers": [("q1", "b", False), ("q2", "a", True)]}
    repo = LearningWorkflowRepository(lambda: WorkflowConnection(state), object())
    review = repo.review("attempt-1", "student-1", scope=SCOPE)
    assert review == {"attempt_id": "attempt-1", "results": [{"question_id": "q1", "correct": False, "explanation_status": "unavailable"}]}
    with pytest.raises(ValueError, match="attempt_not_owned"):
        repo.review("attempt-1", "student-2", scope=SCOPE)
    with pytest.raises(ValueError, match="attempt_not_found"):
        repo.review("missing", "student-1", scope=SCOPE)
    state["attempt"] = ("quiz-1", "student-1", "IN_PROGRESS", "course-1")
    with pytest.raises(ValueError, match="attempt_not_submitted"):
        repo.review("attempt-1", "student-1", scope=SCOPE)


@pytest.mark.parametrize("invalid", ["duplicate_id", "duplicate_question", "duplicate_option", "invalid_key", "missing_field"])
def test_lifecycle_validator_rejects_malformed_internal_definitions(invalid):
    questions = copy.deepcopy(QUESTIONS)
    if invalid in {"duplicate_id", "duplicate_question"}:
        second = copy.deepcopy(questions[0])
        second.update(question_id="q1" if invalid == "duplicate_id" else "q2",
                      question="Two?" if invalid == "duplicate_id" else "  ONE? ")
        questions.append(second)
    elif invalid == "duplicate_option":
        questions[0]["options"][1]["text"] = " a "
    elif invalid == "invalid_key":
        questions[0]["correct_option_id"] = "forged"
    else:
        questions[0].pop("explanation")
    with pytest.raises(ValueError, match="^invalid_quiz_definition$"):
        _trusted_questions(questions)
