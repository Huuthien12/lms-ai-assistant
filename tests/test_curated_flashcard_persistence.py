import json

import pytest

from backend.services.ai.learning_context import LearningScope, VerifiedLearningContext
from deeptutor_integration.contracts import AuthorizedCourseScope
from learning_evidence import FlashcardRegistration
from verified_learning_repository import VerifiedLearningRepository


class MemorySql:
    def __init__(self):
        self.flashcards = {}
        self.artifacts = {}
        self.commits = 0
        self.rollbacks = 0
        self.snapshot = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self):
        return self

    def execute(self, query, *params):
        sql = " ".join(query.split())
        if sql.startswith("SET XACT_ABORT"):
            self.snapshot = (self.flashcards.copy(), self.artifacts.copy())
        elif sql.startswith("SELECT course_id,topic,artifact_json FROM dbo.Flashcards"):
            row = self.flashcards.get(params[0])
            self.result = (row["course_id"], row["topic"], row["artifact_json"]) if row else None
        elif sql.startswith("INSERT INTO dbo.Flashcards"):
            identifier, course, topic, _created_at, artifact = params
            self.flashcards[identifier] = {"course_id": course, "topic": topic, "artifact_json": artifact}
        elif sql.startswith("SELECT owner_ref,course_id,payload_json FROM dbo.VerifiedLearningArtifacts"):
            self.result = self.artifacts.get(params[0])
        elif sql.startswith("INSERT INTO dbo.VerifiedLearningArtifacts"):
            identifier, owner, course, payload = params
            self.artifacts[identifier] = (owner, course, payload)
        else:
            raise ValueError(f"Unexpected SQL in curated persistence test: {sql}")
        return self

    def fetchone(self):
        return self.result

    def commit(self):
        self.commits += 1
        self.snapshot = None

    def rollback(self):
        self.rollbacks += 1
        if self.snapshot is not None:
            self.flashcards, self.artifacts = self.snapshot
            self.snapshot = None


def _card(owner="student-a", course="INT1339", identifier="FCV1-card"):
    scope = LearningScope(owner_id=owner, course_id=course)
    context = VerifiedLearningContext(scope=scope, kb_id="kb", retrieval_id="curated:test", text="Practice card")
    return FlashcardRegistration(
        flashcard_id=identifier, course_id=course, topic="Functions", front_text="What is a function?",
        back_text="A reusable block of code.", owner_id=owner, learning_context=context,
    )


def _authorized_scope(owner="student-a", course="INT1339"):
    return AuthorizedCourseScope(2 if course == "INT1339" else 3, course,
        "int1339-python" if course == "INT1339" else "int2001-aspnet", owner, "moodle-test")


def test_curated_materialization_is_idempotent_and_rejects_scope_or_payload_conflicts():
    db = MemorySql()
    repository = VerifiedLearningRepository(lambda: db, None, None)
    scope = _authorized_scope()
    card = _card()
    payload = {card.flashcard_id: {"curated_source": {"assessment_eligible": False}}}

    repository.persist_curated_flashcards([card], payload, scope)
    first_card = db.flashcards[card.flashcard_id]
    first_artifact = db.artifacts[card.flashcard_id]
    repository.persist_curated_flashcards([card], payload, scope)
    assert db.flashcards == {card.flashcard_id: first_card}
    assert db.artifacts == {card.flashcard_id: first_artifact}
    assert db.commits == 2

    changed_payload = {card.flashcard_id: {"curated_source": {"assessment_eligible": True}}}
    with pytest.raises(ValueError, match="flashcard_conflict"):
        repository.persist_curated_flashcards([card], changed_payload, scope)
    assert db.artifacts[card.flashcard_id] == first_artifact

    with pytest.raises(ValueError, match="learning_scope_forbidden"):
        repository.persist_curated_flashcards([_card(owner="student-b", identifier="FCV1-foreign")],
            {"FCV1-foreign": json.loads(json.dumps(payload[card.flashcard_id]))}, scope)
    assert "FCV1-foreign" not in db.flashcards
    assert db.rollbacks == 2
