import pytest
import json
import logging
from copy import deepcopy
from unittest.mock import AsyncMock, MagicMock
from backend.services.ai.quiz_service import QuizService
from backend.services.ai.orchestrator import AIOrchestrator
from backend.services.ai.provider_base import LLMResult


def quiz_events(caplog):
    prefix = "quiz_observability "
    return [json.loads(record.getMessage()[len(prefix):]) for record in caplog.records
            if record.getMessage().startswith(prefix)]

@pytest.fixture
def mock_orchestrator():
    orch = MagicMock(spec=AIOrchestrator)
    valid_quiz_json = json.dumps({
        "questions": [
            {
                "question": "Trong Python, từ khóa nào dùng để rời một hàm?",
                "type": "mcq",
                "options": [
                    {"id": "A", "text": "return"},
                    {"id": "B", "text": "break"},
                    {"id": "C", "text": "continue"},
                    {"id": "D", "text": "pass"},
                ],
                "correct_option_id": "A",
                "explanation": "The answer is copied from the verified excerpt.",
                "grounding_evidence": "Python uses return to leave a function.",
                "evidence_id": "e1",
                "answer_span_id": "a1",
            }
        ]
    })
    orch.generate = AsyncMock(return_value=LLMResult(
        status="success",
        provider="mock",
        model="mock-model",
        content=valid_quiz_json,
        latency_ms=10.0
    ))
    return orch

@pytest.mark.asyncio
async def test_valid_internal_quiz(mock_orchestrator):
    service = QuizService(mock_orchestrator)
    result = await service.generate_quiz("Tạo quiz Python", client_facing=False)
    assert "questions" in result
    q = result["questions"][0]
    assert q["correct_option_id"] == "A"
    assert "explanation" in q
    assert q["explanation"] != ""

@pytest.mark.asyncio
async def test_valid_client_facing_quiz(mock_orchestrator):
    service = QuizService(mock_orchestrator)
    result = await service.generate_quiz("Tạo quiz Python", client_facing=True)
    assert "questions" in result
    q = result["questions"][0]
    assert "question" in q
    assert "options" in q
    # Kiểm tra tuyệt đối không chứa correct_answer, correct_option_id, explanation
    assert "correct_answer" not in q
    assert "correct_option_id" not in q
    assert "explanation" not in q

@pytest.mark.asyncio
async def test_malformed_json(mock_orchestrator):
    mock_orchestrator.generate = AsyncMock(return_value=LLMResult(
        status="success", provider="mock", model="mock", content="Not a json string", latency_ms=5.0
    ))
    service = QuizService(mock_orchestrator)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_quiz("Test malformed")

@pytest.mark.asyncio
async def test_missing_empty_questions(mock_orchestrator):
    mock_orchestrator.generate = AsyncMock(return_value=LLMResult(
        status="success", provider="mock", model="mock", content=json.dumps({"questions": []}), latency_ms=5.0
    ))
    service = QuizService(mock_orchestrator)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_quiz("Test empty questions")

@pytest.mark.asyncio
async def test_invalid_options_structure(mock_orchestrator):
    bad_data = {
        "questions": [
            {
                "question": "Hỏi?",
                "type": "mcq",
                "options": [{"id": "A"}], # thiếu text
                "correct_option_id": "A"
            }
        ]
    }
    mock_orchestrator.generate = AsyncMock(return_value=LLMResult(
        status="success", provider="mock", model="mock", content=json.dumps(bad_data), latency_ms=5.0
    ))
    service = QuizService(mock_orchestrator)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_quiz("Test bad option")

@pytest.mark.asyncio
async def test_duplicate_option_ids(mock_orchestrator):
    bad_data = {
        "questions": [
            {
                "question": "Hỏi?",
                "type": "mcq",
                "options": [
                    {"id": "A", "text": "Opt 1"},
                    {"id": "A", "text": "Opt 2"}
                ],
                "correct_option_id": "A"
            }
        ]
    }
    mock_orchestrator.generate = AsyncMock(return_value=LLMResult(
        status="success", provider="mock", model="mock", content=json.dumps(bad_data), latency_ms=5.0
    ))
    service = QuizService(mock_orchestrator)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_quiz("Test duplicate IDs")

@pytest.mark.asyncio
async def test_correct_answer_nonexistent_option(mock_orchestrator):
    bad_data = {
        "questions": [
            {
                "question": "Hỏi?",
                "type": "mcq",
                "options": [
                    {"id": "A", "text": "Opt 1"}
                ],
                "correct_option_id": "B" # Không tồn tại
            }
        ]
    }
    mock_orchestrator.generate = AsyncMock(return_value=LLMResult(
        status="success", provider="mock", model="mock", content=json.dumps(bad_data), latency_ms=5.0
    ))
    service = QuizService(mock_orchestrator)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_quiz("Test nonexistent option")

@pytest.mark.asyncio
async def test_empty_question_text(mock_orchestrator):
    bad_data = {
        "questions": [
            {
                "question": "   ",
                "type": "mcq",
                "options": [{"id": "A", "text": "Opt"}],
                "correct_option_id": "A"
            }
        ]
    }
    mock_orchestrator.generate = AsyncMock(return_value=LLMResult(
        status="success", provider="mock", model="mock", content=json.dumps(bad_data), latency_ms=5.0
    ))
    service = QuizService(mock_orchestrator)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_quiz("Test empty question text")


def grounded_input(**overrides):
    request = dict(topic="Python", question_count=1, difficulty="medium",
                   question_types=["mcq"],
                   retrieved_context="[trusted]\nPython uses return to leave a function.",
                   source_metadata=[{"source_id": "trusted"}])
    request.update(overrides)
    return request


@pytest.mark.asyncio
async def test_grounded_internal_and_public_defaults(mock_orchestrator):
    service = QuizService(mock_orchestrator)
    internal = await service.generate_grounded_quiz(**grounded_input(), client_facing=False)
    assert internal["questions"][0]["correct_option_id"] == "A"
    assert internal["questions"][0]["explanation"]
    public = await service.generate_grounded_quiz(**grounded_input())
    assert set(public["questions"][0]) == {"question", "type", "options"}
    assert all(set(option) == {"id", "text"} for option in public["questions"][0]["options"])


@pytest.mark.asyncio
async def test_legacy_prompt_is_non_grounded_and_public_safe(mock_orchestrator):
    service = QuizService(mock_orchestrator)
    service.generate_grounded_quiz = AsyncMock(side_effect=AssertionError("must not delegate"))
    result = await service.generate_quiz("Tạo quiz Python")
    service.generate_grounded_quiz.assert_not_called()
    call = mock_orchestrator.generate.call_args.kwargs
    payload = json.loads(call["prompt"])
    assert payload["legacy_prompt"] == "Tạo quiz Python"
    assert "retrieved_context" not in payload
    assert "non-grounded" in call["system_prompt"]
    assert set(result["questions"][0]) == {"question", "type", "options"}


@pytest.mark.asyncio
async def test_legacy_count_and_caller_sources(mock_orchestrator):
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["questions"][0]["source_metadata"] = {"source_id": "invented"}
    mock_orchestrator.generate.return_value.content = json.dumps(data)
    service = QuizService(mock_orchestrator)
    result = await service.generate_quiz("Tạo quiz Python", client_facing=False)
    assert "source_metadata" not in result["questions"][0]
    sources = [{"source_id": "caller"}]
    result = await service.generate_quiz(
        "Tạo quiz Python", client_facing=False, source_metadata=sources)
    assert result["questions"][0]["source_metadata"] == sources
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_quiz("Tạo quiz Python", question_count=2)


@pytest.mark.asyncio
@pytest.mark.parametrize("raises", [False, True])
async def test_legacy_provider_failure_is_safe(mock_orchestrator, raises):
    if raises:
        mock_orchestrator.generate.side_effect = RuntimeError("secret provider details")
    else:
        mock_orchestrator.generate.return_value = LLMResult(
            status="error", provider="private", model="private", latency_ms=0,
            content="secret provider details", error_code="private error")
    with pytest.raises(ValueError, match="^QUIZ_GENERATION_FAILED$"):
        await QuizService(mock_orchestrator).generate_quiz("Tạo quiz Python")


@pytest.mark.asyncio
@pytest.mark.parametrize("context", ["", "   \n\t", None, []])
async def test_empty_context_rejected_before_llm(mock_orchestrator, context):
    with pytest.raises(ValueError, match="^INSUFFICIENT_GROUNDED_CONTEXT$"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(
            **grounded_input(retrieved_context=context))
    mock_orchestrator.generate.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("count", [0, -1, 21, True, 1.5, "1", None])
async def test_invalid_count_rejected_before_llm(mock_orchestrator, count):
    with pytest.raises(ValueError, match="INVALID_QUIZ_REQUEST"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(
            **grounded_input(question_count=count))
    mock_orchestrator.generate.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("types", [[], ["tf"], ["mcq", "tf"], "mcq", None])
async def test_unsupported_question_types(mock_orchestrator, types):
    with pytest.raises(ValueError, match="INVALID_QUIZ_REQUEST"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(
            **grounded_input(question_types=types))
    mock_orchestrator.generate.assert_not_called()


@pytest.mark.asyncio
async def test_exact_count_and_prompt_contract(mock_orchestrator):
    service = QuizService(mock_orchestrator)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await service.generate_grounded_quiz(**grounded_input(question_count=2))
    call = mock_orchestrator.generate.call_args.kwargs
    assert call["response_format"] == {"type":"json_object"}
    assert json.loads(call["prompt"])["retrieved_context"] == grounded_input()["retrieved_context"]
    for instruction in ("exactly 2", "outside knowledge", "valid JSON only", "MCQ only",
                        "correct_option_id", "grounding_evidence", "evidence_id",
                        "four distinct options", "Do not invent citations", "LOCKED LITERAL",
                        "put the locked literal in option A",
                        "do not generate, infer, summarize, or improve it"):
        assert instruction in call["system_prompt"]
    evidence = (
        "ALPHA BRAVO CHARLIE DELTA ECHO FOXTROT GOLF HOTEL INDIA JULIET "
        "KILO LIMA MIKE NOVEMBER OSCAR PAPA QUEBEC ROMEO SIERRA TANGO."
    )
    async def generate_from_candidates(**kwargs):
        candidates = json.loads(kwargs["prompt"])["quiz_candidates"]
        questions = [{
            "question": f"Nội dung nào được nêu trong tài liệu ở ý {index}?",
            "type": "mcq", "evidence_id": candidate["evidence_id"],
            "answer_span_id": candidate["answer_span_id"],
            "options": [{"id": "A", "text": candidate["text"]},
                        {"id": "B", "text": f"distractor {index}b"},
                        {"id": "C", "text": f"distractor {index}c"},
                        {"id": "D", "text": f"distractor {index}d"}],
            "correct_option_id": "A",
            "explanation": "Copied from the verified excerpt.",
        } for index, candidate in enumerate(candidates, 1)]
        return LLMResult("success", "mock", "mock-model", json.dumps({"questions": questions}), 10.0)
    mock_orchestrator.generate = AsyncMock(side_effect=generate_from_candidates)
    result = await service.generate_grounded_quiz(**grounded_input(
        question_count=20, retrieved_context="[trusted]\n" + evidence))
    assert len(result["questions"]) == 20


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", [
    {"options": [{"id": "A", "text": "Only option"}]},
    {"options": [{"id": "A", "text": "First"}, {"id": " A ", "text": "Second"}]},
    {"options": [{"id": "A", "text": "   "}, {"id": "B", "text": "Second"}]},
    {"correct_option_id": "C"}, {"correct_option_id": []},
    {"question": "   "}, {"type": "tf"}, {"explanation": ""},
])
async def test_grounded_business_validation(mock_orchestrator, mutation):
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["questions"][0].update(mutation)
    mock_orchestrator.generate.return_value.content = json.dumps(data)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(**grounded_input())


@pytest.mark.asyncio
async def test_model_sources_removed_caller_sources_preserved(mock_orchestrator):
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["source_metadata"] = {"url": "invented"}
    data["questions"][0]["source_metadata"] = {"url": "invented"}
    data["questions"][0]["options"][0]["is_correct"] = True
    mock_orchestrator.generate.return_value.content = json.dumps(data)
    service = QuizService(mock_orchestrator)
    without_sources = QuizService.validate_and_parse_quiz(data, question_count=1)
    assert "source_metadata" not in without_sources["questions"][0]
    sources = [{"source_id": "trusted", "title": "Lecture", "metadata": {"page": 2}}]
    expected = deepcopy(sources)
    internal = await service.generate_grounded_quiz(
        **grounded_input(source_metadata=sources), client_facing=False)
    assert internal["questions"][0]["source_metadata"] == expected
    sources[0]["metadata"]["page"] = 99
    assert internal["questions"][0]["source_metadata"] == expected
    public = service.to_public_result(internal)
    assert set(public["questions"][0]) == {"question", "type", "options"}
    assert "is_correct" not in public["questions"][0]["options"][0]


@pytest.mark.asyncio
@pytest.mark.parametrize("raw", ["secret raw model text", "{\"secret\":", "[]", '{"questions": []}'])
async def test_invalid_output_errors_do_not_expose_raw(mock_orchestrator, raw):
    mock_orchestrator.generate.return_value.content = raw
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA") as raised:
        await QuizService(mock_orchestrator).generate_grounded_quiz(**grounded_input())
    assert raw not in str(raised.value)
    assert raised.value.__suppress_context__ or raised.value.__context__ is None


@pytest.mark.asyncio
async def test_invalid_json_logs_safe_category_without_raw(mock_orchestrator,caplog):
    caplog.set_level(logging.INFO,logger="uvicorn.error")
    mock_orchestrator.generate.return_value.content="SECRET_NOT_JSON"
    with pytest.raises(ValueError,match="^INVALID_QUIZ_SCHEMA"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(
            **grounded_input(),correlation_id="safe-quiz")
    rejected=next(event for event in quiz_events(caplog)
                  if event["stage"]=="structural_validation" and event["result"]=="rejected")
    assert rejected["validation_error_category"]=="json_parse"
    assert rejected["validation_field"]=="root"
    assert "SECRET_NOT_JSON" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("raises", [False, True])
async def test_provider_failure_is_safe(mock_orchestrator, raises, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    if raises:
        mock_orchestrator.generate.side_effect = RuntimeError("secret provider details")
    else:
        mock_orchestrator.generate.return_value = LLMResult(
            status="error", provider="private", model="private", latency_ms=0,
            content="secret provider details", error_code="private error")
    with pytest.raises(ValueError, match="^QUIZ_GENERATION_FAILED$"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(**grounded_input())
    assert "secret provider details" not in caplog.text


@pytest.mark.asyncio
async def test_provider_failure_observability_is_correlated_and_sanitized(
    mock_orchestrator, caplog,
):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    mock_orchestrator.generate.return_value = LLMResult(
        status="error", provider="ollama", model="qwen2.5:3b", latency_ms=120000,
        content="SECRET_PROVIDER_BODY", error_code="TIMEOUT_OR_NETWORK_ERROR",
        fallback_used=False)
    with pytest.raises(ValueError, match="^LEARNING_GENERATION_TIMEOUT$"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(
            **grounded_input(retrieved_context="SECRET_CONTEXT", topic="SECRET_TOPIC"),
            correlation_id="deadbeef")

    events = quiz_events(caplog)
    failure = next(event for event in events
                   if event["stage"] == "provider" and event["result"] == "failed")
    assert failure == {
        "correlation_id": "deadbeef", "elapsed_ms": failure["elapsed_ms"],
        "fallback_used": False, "model": "qwen2.5:3b", "provider": "ollama",
        "provider_error_category": "timeout_or_network",
        "provider_error_code": "TIMEOUT_OR_NETWORK_ERROR",
        "result": "failed", "stage": "provider",
    }
    assert {(event["stage"], event["result"]) for event in events} >= {
        ("provider", "started"),
        ("structural_validation", "not_reached"),
        ("semantic_validation", "not_reached"),
    }
    assert {event["correlation_id"] for event in events} == {"deadbeef"}
    assert all(event["elapsed_ms"] >= 0 for event in events)
    assert not any(secret in caplog.text for secret in (
        "SECRET_PROVIDER_BODY", "SECRET_CONTEXT", "SECRET_TOPIC",
        "correct_option_id", "grounding_evidence", "explanation"))
    mock_orchestrator.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_semantic_rejection_is_distinct_from_provider_failure(
    mock_orchestrator, caplog,
):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["questions"][0]["evidence_id"] = "unsupported-evidence"
    mock_orchestrator.generate.return_value.content = json.dumps(data)

    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA: unsupported grounding$"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(
            **grounded_input(), correlation_id="feedface")

    events = quiz_events(caplog)
    assert ("provider", "passed") in {
        (event["stage"], event["result"]) for event in events}
    assert ("structural_validation", "partial") in {
        (event["stage"], event["result"]) for event in events}
    assert ("semantic_validation", "rejected") in {
        (event["stage"], event["result"]) for event in events}
    semantic = next(event for event in events
                    if event["stage"] == "semantic_validation" and event["result"] == "rejected")
    assert semantic["grounding_failure_reason"] == "evidence_id_not_in_snapshot"
    assert semantic["source_id_valid"] is False
    assert semantic["requested_count"] == 1 and semantic["validated_count"] == 0
    assert "unsupported-evidence" not in caplog.text
    mock_orchestrator.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_success_observability_records_safe_stages(mock_orchestrator, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    await QuizService(mock_orchestrator).generate_grounded_quiz(
        **grounded_input(), correlation_id="cafebabe")
    events = quiz_events(caplog)
    assert {(event["stage"], event["result"]) for event in events} >= {
        ("provider", "started"), ("provider", "passed"),
        ("structural_validation", "started"),
        ("structural_validation", "passed"),
        ("semantic_validation", "passed"),
    }
    assert {event["correlation_id"] for event in events} == {"cafebabe"}
    assert not any(private in caplog.text for private in (
        grounded_input()["retrieved_context"], "correct_option_id",
        "grounding_evidence", "programming language"))
    mock_orchestrator.generate.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", ["What is Python?", "  what   IS\npython? "])
async def test_duplicate_questions_rejected(mock_orchestrator, variant):
    question = json.loads(mock_orchestrator.generate.return_value.content)["questions"][0]
    question["question"] = "What is Python?"
    mock_orchestrator.generate.return_value.content = json.dumps({"questions": [question, {**question, "question": variant}]})
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA") as error:
        await QuizService(mock_orchestrator).generate_grounded_quiz(**grounded_input(question_count=2))
    assert variant not in str(error.value)
    mock_orchestrator.generate.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", ["First option", "  FIRST\t option "])
async def test_duplicate_option_text_rejected(mock_orchestrator, variant):
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["questions"][0]["options"] = [{"id": "A", "text": "First option"}, {"id": "B", "text": variant}]
    mock_orchestrator.generate.return_value.content = json.dumps(data)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(**grounded_input())


@pytest.mark.asyncio
@pytest.mark.parametrize("legacy", [False, True])
@pytest.mark.parametrize("bad", [None, {"content": "SECRET"}, object()])
async def test_malformed_result_is_generation_failure(mock_orchestrator, legacy, bad):
    mock_orchestrator.generate.return_value = bad
    with pytest.raises(ValueError) as error:
        if legacy:
            await QuizService(mock_orchestrator).generate_quiz("Quiz")
        else:
            await QuizService(mock_orchestrator).generate_grounded_quiz(**grounded_input())
    assert str(error.value) == "QUIZ_GENERATION_FAILED"


@pytest.mark.asyncio
@pytest.mark.parametrize("legacy", [False, True])
@pytest.mark.parametrize("metadata", ["SECRET", 1, [None], ["SECRET"]])
async def test_invalid_sources_rejected_before_provider(mock_orchestrator, legacy, metadata):
    with pytest.raises(ValueError, match="^INVALID_QUIZ_REQUEST") as error:
        if legacy:
            await QuizService(mock_orchestrator).generate_quiz("Quiz", source_metadata=metadata)
        else:
            await QuizService(mock_orchestrator).generate_grounded_quiz(
                **grounded_input(source_metadata=metadata))
    assert "SECRET" not in str(error.value)
    mock_orchestrator.generate.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("metadata", [{"source_id": "trusted", "nested": {"page": 1}},
                                      [{"source_id": "trusted", "nested": {"page": 1}}]])
async def test_sources_snapshot_before_provider_and_public_safe(mock_orchestrator, metadata):
    original = deepcopy(metadata)
    content = mock_orchestrator.generate.return_value
    async def generate(**kwargs):
        source = metadata if isinstance(metadata, dict) else metadata[0]
        source["nested"]["page"] = 99
        return content
    mock_orchestrator.generate.side_effect = generate
    service = QuizService(mock_orchestrator)
    result = await service.generate_grounded_quiz(
        **grounded_input(source_metadata=metadata), client_facing=False)
    expected = [original] if isinstance(metadata, dict) else original
    assert result["questions"][0]["source_metadata"] == expected
    assert "source_metadata" not in service.to_public_result(result)["questions"][0]


@pytest.mark.parametrize("sources", [{"source_id": "lecture", "metadata": {"page": 2}},
                                    [{"source_id": "lecture", "metadata": {"page": 2}}]])
def test_validator_without_orchestrator_preserves_source_snapshot(mock_orchestrator, sources):
    raw = json.loads(mock_orchestrator.generate.return_value.content)
    expected = deepcopy(sources)
    internal = QuizService.validate_and_parse_quiz(raw, question_count=1, source_metadata=sources)
    source = sources if isinstance(sources, dict) else sources[0]
    source["metadata"]["page"] = 99
    assert internal["questions"][0]["source_metadata"] == expected
    assert set(QuizService.to_public_result(internal)["questions"][0]) == {"question", "type", "options"}
    mock_orchestrator.generate.assert_not_called()
