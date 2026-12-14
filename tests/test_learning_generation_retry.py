from pathlib import Path
import sys
import pytest

from backend.services.ai.quiz_service import OutputSchemaError


sys.path.insert(0, str(Path(__file__).parents[1] / "lms-dlu-demo"))
from learning_generation import LearningGenerationService


def test_semantic_grounding_failure_never_triggers_schema_retry():
    error=OutputSchemaError("INVALID_QUIZ_SCHEMA: grounding", category="grounding", field="evidence",
                            diagnostics={"grounding_failure_reason":"empty_cloze"})
    assert not LearningGenerationService._may_schema_retry("quiz", error, 10)


def test_non_grounding_schema_failure_has_one_bounded_retry():
    error=OutputSchemaError("INVALID_QUIZ_SCHEMA: json", category="json_parse", field="root")
    assert LearningGenerationService._may_schema_retry("quiz", error, 10)
    assert not LearningGenerationService._may_schema_retry("quiz", error, 0)


def test_verified_quiz_schema_failure_cannot_restart_completed_generation_loop():
    error=OutputSchemaError("INVALID_QUIZ_SCHEMA: json",category="json_parse",field="root",
                            diagnostics={"generation_attempts_exhausted":True})
    assert not LearningGenerationService._may_schema_retry("quiz",error,10)


@pytest.mark.asyncio
async def test_flashcard_retry_includes_only_validator_feedback():
    attempts=[]
    async def generate(**kwargs):
        attempts.append(kwargs)
        if len(attempts)==1:
            raise OutputSchemaError("INVALID_FLASHCARD_SCHEMA: quality",
                category="quality",field="front_text",
                diagnostics={"quality_failure_reason":"flashcard_front_not_question"})
        return {"flashcards":[]}
    result=await LearningGenerationService(None,None,None,None)._generate_with_schema_retry(
        "flashcard",generate,"safe-correlation",10,{})
    assert result=={"flashcards":[]}
    assert "standalone Vietnamese learner question" in attempts[1]["regeneration_feedback"]
