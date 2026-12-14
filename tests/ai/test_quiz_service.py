import pytest
import json
import logging
from copy import deepcopy
from unittest.mock import AsyncMock, MagicMock
from backend.services.ai.quiz_service import OutputSchemaError, QuizService, schema_log_fields
from backend.services.ai.orchestrator import AIOrchestrator
from backend.services.ai.provider_base import LLMResult


def quiz_events(caplog):
    prefix = "quiz_observability "
    return [json.loads(record.getMessage()[len(prefix):]) for record in caplog.records
            if record.getMessage().startswith(prefix)]


def test_question_quality_diagnostic_logs_only_safe_reason_code():
    fields = schema_log_fields(OutputSchemaError(
        "invalid", category="question_quality", field="question",
        diagnostics={"quality_failure_reason": "meta_question", "raw_question": "private text"},
    ))
    assert fields["quality_failure_reason"] == "meta_question"
    assert "raw_question" not in fields

@pytest.fixture
def mock_orchestrator():
    orch = MagicMock(spec=AIOrchestrator)
    valid_quiz_json = json.dumps({
        "questions": [
            {
                "question": "Phát biểu nào mô tả cách Python trả quyền điều khiển từ một hàm?",
                "type": "mcq",
                "correct_answer": "Python uses return to leave a function",
                "distractors": [
                    "Python uses break to leave a function.",
                    "Python uses continue to leave a function.",
                    "Python uses pass to leave a function.",
                ],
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
    initial_content=valid_quiz_json
    result=LLMResult(
        status="success",
        provider="mock",
        model="mock-model",
        content=valid_quiz_json,
        latency_ms=10.0
    )
    async def respond(**kwargs):
        current=orch.generate.return_value
        if "Independently review each proposed quiz item" in kwargs.get("system_prompt",""):
            payload=json.loads(kwargs["prompt"]); items=payload.get("items",[])
            return LLMResult("success","mock","mock",json.dumps({"reviews":[{
                "topic_relevant":True,"correct_answer_supported":True,
                "exactly_one_correct":True,"explanation_supported":True,
                "distractors":[{"incorrect":True,"unambiguous":True,
                    "not_equivalent_to_answer":True,"same_type":True} for _ in item.get("distractors",[])]
            } for item in items]}),10)
        try: payload=json.loads(kwargs.get("prompt",""))
        except (TypeError,ValueError): payload={}
        if "question_candidates" in payload and current.content==initial_content:
            generated_questions=[]
            for index,candidate in enumerate(payload["question_candidates"],1):
                answer=candidate["locked_answer_phrase"]; kind=candidate.get("answer_type")
                if kind=="statement":
                    distractors=["Python uses break to leave a function.",
                        "Python uses continue to leave a function.",
                        "Python uses pass to leave a function."]
                elif kind=="api_method":
                    receiver=answer.partition(".")[0]
                    distractors=[f"{receiver}.append()",f"{receiver}.remove()",f"{receiver}.clear()"]
                    distractors=[item for item in distractors if item.casefold()!=answer.casefold()][:3]
                    while len(distractors)<3: distractors.append(f"{receiver}.reverse()")
                elif kind=="literal":
                    distractors=["17","19","23"]
                    distractors=[item for item in distractors if item!=answer][:3]
                    while len(distractors)<3: distractors.append(str(int(answer)+len(distractors)+1))
                elif kind=="term":
                    distractors=[item for item in ("continue","break","pass","return")
                                 if item.casefold()!=answer.casefold()][:3]
                elif kind=="definition_value":
                    distractors=["stores ordered values","stores unique items","maps keys to values"]
                else:
                    distractors=["an unrelated programming concept","a database table","a network protocol"]
                generated_questions.append({"question":f"Phát biểu nào mô tả chính xác một khái niệm về Python ({index})?",
                    "correct_answer":answer,"distractors":distractors,
                    "explanation":candidate["verified_evidence"]})
            generated={"questions":generated_questions}
            return LLMResult("success","mock","mock",json.dumps(generated),10)
        return current
    orch.generate = AsyncMock(side_effect=respond)
    orch.generate.return_value=result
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
                   retrieved_context=("[trusted]\nPython uses return to leave a function. "
                                      "Python uses break to exit a loop. "
                                      "Python uses continue to advance to the next iteration. "
                                      "Python uses pass for an empty statement."),
                   source_metadata=[{"source_id": "trusted"}])
    request.update(overrides)
    return request


@pytest.mark.asyncio
async def test_grounded_internal_and_public_defaults(mock_orchestrator):
    service = QuizService(mock_orchestrator)
    internal = await service.generate_grounded_quiz(**grounded_input(), client_facing=False)
    question=internal["questions"][0]
    generated=question["options"][ord(question["correct_option_id"])-65]["text"]
    prompt=json.loads(mock_orchestrator.generate.call_args_list[0].kwargs["prompt"])
    assert generated==prompt["question_candidates"][0]["locked_answer_phrase"]
    assert question["correct_option_id"] in {"A","B","C","D"}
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
    call = mock_orchestrator.generate.call_args_list[0].kwargs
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
async def test_exact_count_and_structured_item_contract(mock_orchestrator):
    service = QuizService(mock_orchestrator)
    result=await service.generate_grounded_quiz(**grounded_input(question_count=2),client_facing=False)
    call = mock_orchestrator.generate.call_args_list[0].kwargs
    schema=call["response_format"]["schema"]
    assert call["response_format"]["type"] == "json_schema"
    assert schema["properties"]["questions"]["minItems"] == 2
    assert schema["properties"]["questions"]["maxItems"] == 2
    assert schema["properties"]["questions"]["items"]["properties"]["correct_answer"]["enum"] == [
        candidate["locked_answer_phrase"] for candidate in json.loads(call["prompt"])["question_candidates"]]
    assert schema["properties"]["questions"]["items"]["required"] == [
        "question","correct_answer","distractors","explanation"]
    payload=json.loads(call["prompt"])
    assert len(payload["question_candidates"])==2
    assert payload["question_candidates"][0]["verified_evidence"] in grounded_input()["retrieved_context"]
    assert len(payload["verified_topic_units"])>=2
    for instruction in ("exactly 2", "locked answer", "exactly three", "same semantic type",
                        "exactly one correct", "Vietnamese", "outside facts"):
        assert instruction in call["system_prompt"]
    assert len(result["questions"])==2
    assert mock_orchestrator.generate.await_count==2


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", [
    {"question": "   "}, {"question": None}, {"question": []},
])
async def test_grounded_business_validation(mock_orchestrator, mutation):
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["questions"][0].update(mutation)
    mock_orchestrator.generate.return_value.content = json.dumps(data)
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(**grounded_input())


@pytest.mark.asyncio
async def test_grounded_generation_rejects_prompt_placeholder_as_a_question(mock_orchestrator):
    mock_orchestrator.generate.return_value.content=json.dumps({
        "questions":[{"question":"Câu hỏi tiếng Việt? Từ khóa nào dùng để rời hàm?"}]
    })
    with pytest.raises(ValueError,match="INVALID_QUIZ_SCHEMA"):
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
async def test_provider_correct_answer_must_match_server_locked_evidence(
    mock_orchestrator, caplog,
):
    caplog.set_level(logging.INFO, logger="uvicorn.error")
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["questions"][0]["correct_answer"] = "invented answer"
    mock_orchestrator.generate.return_value.content = json.dumps(data)

    with pytest.raises(ValueError,match="answer is not the locked evidence span"):
        await QuizService(mock_orchestrator).generate_grounded_quiz(
            **grounded_input(), correlation_id="feedface",client_facing=False)
    assert "invented answer" not in caplog.text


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
    assert mock_orchestrator.generate.await_count==2


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", ["What is Python?", "  what   IS\npython? "])
async def test_duplicate_questions_rejected(mock_orchestrator, variant):
    request=grounded_input(question_count=2)
    evidence=QuizService._evidence_snapshot(request["retrieved_context"],request["source_metadata"])
    spans=QuizService._answer_span_snapshot(evidence,include_phrases=False)
    candidates=QuizService._select_question_candidates(
        [span for span in spans if span["span_kind"]=="statement"],2,
        topic=request["topic"],evidence_snapshot=evidence)
    items=[{"question":"What is Python?","correct_answer":candidate["text"],
        "distractors":["Python uses break to leave a function.",
            "Python uses continue to leave a function.","Python uses pass to leave a function."],
        "explanation":next(item["evidence"] for item in evidence
                           if item["evidence_id"]==candidate["evidence_id"])}
        for candidate in candidates]
    mock_orchestrator.generate.return_value.content=json.dumps({"questions":items})
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA") as error:
        await QuizService(mock_orchestrator).generate_grounded_quiz(**request)
    assert variant not in str(error.value)
    assert mock_orchestrator.generate.await_count==2


@pytest.mark.asyncio
@pytest.mark.parametrize("variant", ["First option", "  FIRST\t option "])
async def test_duplicate_option_text_rejected(mock_orchestrator, variant):
    data = json.loads(mock_orchestrator.generate.return_value.content)
    data["questions"][0]["options"] = [{"id": "A", "text": "First option"}, {"id": "B", "text": variant}]
    mock_orchestrator.generate.return_value.content = json.dumps(data)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        QuizService.validate_and_parse_quiz(data,question_count=1,
            source_metadata=grounded_input()["source_metadata"])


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
        if "Independently review each proposed quiz item" in kwargs.get("system_prompt",""):
            payload=json.loads(kwargs["prompt"])
            return LLMResult("success","mock","mock",json.dumps({"reviews":[{
                "topic_relevant":True,"correct_answer_supported":True,
                "exactly_one_correct":True,"explanation_supported":True,
                "distractors":[{"incorrect":True,"unambiguous":True,
                    "not_equivalent_to_answer":True,"same_type":True} for _ in item["distractors"]]
            } for item in payload["items"]]}),10)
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
