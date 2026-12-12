import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.services.ai.grading_service import GradingService
from backend.services.ai.orchestrator import AIOrchestrator
from backend.services.ai.provider_base import LLMResult
from backend.services.ai.quiz_service import OutputSchemaError, QuizService, schema_log_fields


PREFIX = "Complete the missing text in this exact excerpt from the verified source: "
CONTEXT = ("Python is a programming language. Variables store values. "
           "Python uses return to leave a function. Python uses break to exit a loop. "
           "Python uses continue to advance to the next iteration. Python uses pass for an empty statement.")


def question(evidence="Python is a programming language.", answer="programming language",
             *, text=None, correct_id="supported",source_id=None):
    cloze = evidence.replace(answer, "____", 1)
    result={
        "question": text or PREFIX + cloze,
        "type": "mcq",
        "options": [
            {"id": correct_id, "text": answer},
            {"id": "distractor", "text": "database"},
        ],
        "correct_option_id": correct_id,
        "explanation": "The missing text is copied from the verified excerpt.",
        "grounding_evidence": evidence,
    }
    if source_id is not None: result["source_id"]=source_id
    return result


def service_with(*questions):
    orchestrator = MagicMock(spec=AIOrchestrator)
    generated=LLMResult("success", "test", "test", json.dumps({"questions": list(questions)}), 0)
    async def respond(**kwargs):
        if "Independently review each proposed quiz item" in kwargs.get("system_prompt",""):
            payload=json.loads(kwargs["prompt"]); items=payload.get("items",[])
            return LLMResult("success","test","test",json.dumps({"reviews":[{
                "topic_relevant":True,"correct_answer_supported":True,
                "exactly_one_correct":True,"explanation_supported":True,
                "distractors":[{"incorrect":True,"unambiguous":True,
                    "not_equivalent_to_answer":True,"same_type":True} for _ in range(3)]
            } for _ in items]}),0)
        return generated
    orchestrator.generate = AsyncMock(side_effect=respond)
    orchestrator.generate.return_value=generated
    return QuizService(orchestrator), orchestrator


def evidence_first_question(candidate, *, number=1):
    return {
        "question": f"Kiến thức lập trình nào được xác nhận trong tình huống {number}?",
        "type": "mcq",
        "evidence_id": candidate["evidence_id"],
        "answer_span_id": candidate["answer_span_id"],
        "options": [
            {"id": "A", "text": candidate["text"]},
            {"id": "B", "text": f"distractor-{number}-b"},
            {"id": "C", "text": f"distractor-{number}-c"},
            {"id": "D", "text": f"distractor-{number}-d"},
        ],
        "correct_option_id": "A",
        "explanation": "Đáp án được sao chép từ evidence đã xác minh.",
    }


async def generate(service, *, count=1, context=CONTEXT, source_metadata=None):
    return await service.generate_grounded_quiz(
        topic="Python", question_count=count, difficulty="easy",
        question_types=["mcq"], retrieved_context=context,
        source_metadata=source_metadata, client_facing=False,
    )


@pytest.mark.asyncio
async def test_exact_source_cloze_and_key_are_accepted_but_remain_private():
    context = ("[source-1]\nPython uses return to leave a function. "
               "Python uses break to exit a loop. Python uses continue to advance to the next iteration. "
               "Python uses pass for an empty statement.")
    sources = [{"source_id": "source-1"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    candidate = QuizService._select_question_candidates(
        QuizService._answer_span_snapshot(evidence), 1)[0]
    service, _ = service_with(evidence_first_question(candidate))
    internal = await generate(service, context=context, source_metadata=sources)
    assert internal["questions"][0]["grounding_evidence"] == evidence[0]["evidence"]
    public = service.to_public_result(internal)
    encoded = json.dumps(public)
    assert "correct_option_id" not in encoded
    assert "grounding_evidence" not in encoded
    assert "explanation" not in encoded


@pytest.mark.asyncio
async def test_structurally_valid_question_outside_verified_context_fails_closed():
    unsupported = question("The moon is made of cheese.", "cheese")
    service, _ = service_with(unsupported)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        await generate(service)


@pytest.mark.parametrize("text", [
    "Trong phần nào của chương 3, nội dung này được nêu?",
    "Chương 1 đề cập đến bài toán nào trong tài liệu?",
    "Which part of the supplied text contains this fact?",
    "Trong phần nào nội dung này出现？",
])
def test_meta_or_non_vietnamese_generated_question_is_rejected(text):
    assert QuizService._learner_question_issue(text) is not None


def test_vietnamese_question_with_latin_technical_term_is_allowed():
    assert QuizService._learner_question_issue("Vòng lặp while dùng để làm gì?") is None


@pytest.mark.parametrize("text", [
    "Trong cấu trúc for, bạn không sử dụng lệnh nào để kết thúc vòng lặp?",
    "Lệnh nào không làm chương trình dừng?",
    "Which option is not used here?",
])
def test_negative_or_exclusion_question_stems_are_rejected_as_ambiguous(text):
    assert QuizService._learner_question_issue(text) == "negative_or_exclusion_question"


def test_answer_revealing_model_stem_is_rejected_instead_of_rewritten_as_cloze():
    context = (
        "[source-1]\n"
        "break là từ khóa đặc biệt dùng để thoát khỏi vòng lặp chứa nó. "
        "while dùng để lặp khi điều kiện còn đúng. for lặp qua các phần tử. "
        "continue chuyển sang lượt kế tiếp."
    )
    sources = [{"source_id": "source-1"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)
    candidate = next(span for span in spans if span["text"].casefold() == "break")
    generated = {"questions": [{
        "question": "Lệnh break được dùng để thoát khỏi vòng lặp?",
        "correct_answer":"break","distractors":["while","for","continue"],
        "explanation":evidence[0]["evidence"],
    }]}
    with pytest.raises(OutputSchemaError) as error:
        QuizService._assemble_grounded_quiz(
            generated,[candidate],spans,evidence,topic="cấu trúc rẽ nhánh và vòng lặp")
    assert error.value.category=="question_quality"
    assert error.value.diagnostics["quality_failure_reason"]=="answer_revealed_in_question"


@pytest.mark.parametrize("text", [
    "mộtẩncódạng ax",
    "mộtẩncó dạngax2",
    "chươngtrìnhgiải phương",
    "phương trìnhbậc",
    "phươngtrìnhbậc nhất",
])
def test_pdf_joined_vietnamese_words_are_not_quiz_source_options(text):
    assert not QuizService._readable_source_phrase(text)


@pytest.mark.parametrize("text", [
    "while condition",
    "HypertextTransferProtocol",
    "input('Nhập số')",
])
def test_readable_vietnamese_phrases_keep_latin_code_terms(text):
    assert QuizService._readable_source_phrase(text)


def test_joined_vietnamese_word_and_latin_name_is_not_a_quiz_answer():
    assert not QuizService._readable_source_phrase("sốHarmonic")


def test_phrase_distractors_must_share_a_meaningful_source_term():
    publication = {
        "document_id": "doc-1",
        "document_version_id": "version-1",
        "source_sha256": "hash-1",
    }
    evidence = [{"evidence_id": "e1", "source_id": "s1", **publication}]
    candidate = {
        "answer_span_id": "answer",
        "evidence_id": "e1",
        "span_kind": "phrase",
        "text": "số Harmonic",
    }
    spans = [
        candidate,
        {"answer_span_id": "unrelated-1", "evidence_id": "e1",
         "span_kind": "phrase", "text": "Tính H"},
        {"answer_span_id": "unrelated-2", "evidence_id": "e1",
         "span_kind": "phrase", "text": "còn gọi"},
        {"answer_span_id": "unrelated-3", "evidence_id": "e1",
         "span_kind": "phrase", "text": "gọi làcác"},
        {"answer_span_id": "related-1", "evidence_id": "e1",
         "span_kind": "phrase", "text": "chuỗi Harmonic"},
        {"answer_span_id": "related-2", "evidence_id": "e1",
         "span_kind": "phrase", "text": "dãy Harmonic"},
        {"answer_span_id": "related-3", "evidence_id": "e1",
         "span_kind": "phrase", "text": "tổng Harmonic"},
    ]

    distractors = QuizService._grounded_distractors(candidate, spans, evidence)

    assert {item["text"] for item in distractors} == {
        "chuỗi Harmonic", "dãy Harmonic", "tổng Harmonic",
    }


@pytest.mark.asyncio
async def test_mixed_quiz_with_one_unsupported_question_is_rejected_as_a_unit():
    unsupported = question("The moon is made of cheese.", "cheese")
    service, _ = service_with(question(), unsupported)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        await generate(service, count=2)


@pytest.mark.asyncio
async def test_freeform_question_cannot_borrow_an_unrelated_valid_quote():
    candidate = question(text="Which database is implemented by Python?")
    service, _ = service_with(candidate)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        await generate(service)


@pytest.mark.asyncio
async def test_correct_option_must_be_the_unique_missing_source_span():
    candidate = question(answer="high-level programming language")
    service, _ = service_with(candidate)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        await generate(service)


@pytest.mark.asyncio
async def test_overlapping_answer_occurrences_are_ambiguous_and_rejected():
    candidate = question("aaa fact", "aa")
    service, _ = service_with(candidate)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        await generate(service, context="aaa fact")


@pytest.mark.asyncio
async def test_untrusted_cross_course_metadata_cannot_expand_grounding_context():
    unsupported = question("Databases use structured query language.", "structured query language")
    service, _ = service_with(unsupported)
    with pytest.raises(ValueError, match="^INVALID_QUIZ_SCHEMA"):
        await generate(service, source_metadata=[{
            "course_id": "OTHER", "untrusted_excerpt": unsupported["grounding_evidence"],
        }])


@pytest.mark.asyncio
async def test_provider_source_ids_cannot_override_server_selected_verified_block():
    context=("[source-1]\nPython is a versatile programming language. "
             "Python supports several language paradigms. "
             "Versatile developers write readable Python code. "
             "Python offers readable syntax for programs. "
             "Functions package reusable instructions into named blocks. "
                 "Classes group related data with behavior. "
                 "Python uses return to leave a function. Python uses break to exit a loop. "
                 "Python uses continue to advance to the next iteration. Python uses pass for an empty statement.\n\n"
             "[source-2]\nVariables store values during execution. "
             "Modules organize reusable program components. "
             "Loops repeat instructions while conditions remain true.")
    sources=[{"source_id":"source-1"},{"source_id":"source-2"}]
    evidence=QuizService._evidence_snapshot(context,sources)
    candidate=QuizService._select_question_candidates(QuizService._answer_span_snapshot(evidence),1)[0]
    service,_=service_with(evidence_first_question(candidate))
    internal=await generate(service,context=context,source_metadata=sources)
    assert internal["questions"][0]["grounding_source_id"]=="source-1"
    assert internal["questions"][0]["source_metadata"]==[{"source_id":"source-1"}]
    forged=evidence_first_question(candidate)
    forged["evidence_id"]="e2"
    forged["answer_span_id"]="forged-span"
    service,_=service_with(forged)
    internal=await generate(service,context=context,source_metadata=sources)
    assert internal["questions"][0]["grounding_source_id"]=="source-1"
    assert internal["questions"][0]["grounding_evidence"] in {
        item["evidence"] for item in evidence if item["source_id"]=="source-1"}


@pytest.mark.parametrize(("candidate", "reason"), [
    (question(), "missing_source_id"),
    (question(source_id="missing"), "source_id_not_in_snapshot"),
    (question(source_id="source-1", evidence="Variables store values.", answer="store values"), "evidence_not_exact"),
    (question(source_id="source-1", evidence="Python Python", answer="Python"), "evidence_not_exact"),
])
def test_grounding_failures_keep_only_safe_diagnostics(candidate, reason):
    context = "[source-1]\nPython is a programming language.\n\n[source-2]\nVariables store values."
    diagnostics = {}
    with pytest.raises(ValueError) as raised:
        QuizService.validate_and_parse_quiz(
            json.dumps({"questions": [candidate]}), question_count=1,
            source_metadata=[{"source_id": "source-1"}, {"source_id": "source-2"}],
            grounding_context=context, _diagnostics=diagnostics)
    assert raised.value.diagnostics["grounding_failure_reason"] == reason
    assert raised.value.diagnostics["requested_count"] == 1
    assert raised.value.diagnostics["validated_count"] == 0
    assert "Python is a programming language" not in str(raised.value.diagnostics)


def test_repeated_answer_is_classified_without_content():
    repeated = question("Python is Python.", "Python")
    diagnostics = {}
    with pytest.raises(ValueError) as raised:
        QuizService.validate_and_parse_quiz(json.dumps({"questions": [repeated]}), question_count=1,
                                             grounding_context="Python is Python.", _diagnostics=diagnostics)
    assert raised.value.diagnostics["grounding_failure_reason"] == "answer_not_unique"
    assert raised.value.diagnostics["answer_occurrence_count"] == 2


def test_backend_rebuilds_a_valid_cloze_instead_of_trusting_model_wording():
    wrong = question(text=PREFIX + "Python is a ____ language.")
    result = QuizService.validate_and_parse_quiz(json.dumps({"questions": [wrong]}), question_count=1,
                                                 grounding_context=CONTEXT)
    assert result["questions"][0]["question"] == PREFIX + "Python is a ____."


def test_evidence_first_accepts_natural_vietnamese_question_with_four_abcd_options():
    context = "[source-1]\nPhương thức startswith kiểm tra chuỗi có bắt đầu bằng tiền tố xác định."
    snapshot = QuizService._evidence_snapshot(context, [{"source_id": "source-1"}])
    raw = {"questions": [{
        "question": "Trong Python, phương thức nào kiểm tra chuỗi có bắt đầu bằng tiền tố xác định?",
        "type": "mcq", "evidence_id": "e1",
        "options": [{"id": "A", "text": "startswith"}, {"id": "B", "text": "endswith"},
                    {"id": "C", "text": "split"}, {"id": "D", "text": "replace"}],
        "correct_option_id": "A", "explanation": "startswith phù hợp với nội dung tài liệu.",
    }]}
    result = QuizService.validate_and_parse_quiz(json.dumps(raw), question_count=1,
        source_metadata=[{"source_id": "source-1"}], grounding_context=context,
        evidence_snapshot=snapshot)
    assert result["questions"][0]["question"] == raw["questions"][0]["question"]
    assert [option["id"] for option in result["questions"][0]["options"]] == ["A", "B", "C", "D"]


def test_evidence_first_rejects_non_abcd_or_two_options():
    context = "[source-1]\nPhương thức startswith kiểm tra chuỗi có bắt đầu bằng tiền tố xác định."
    snapshot = QuizService._evidence_snapshot(context, [{"source_id": "source-1"}])
    raw = question("Phương thức startswith kiểm tra chuỗi có bắt đầu bằng tiền tố xác định.", "startswith",
                   text="Phương thức nào kiểm tra tiền tố?", source_id="source-1")
    raw["evidence_id"] = "e1"
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA"):
        QuizService.validate_and_parse_quiz(json.dumps({"questions": [raw]}), question_count=1,
            source_metadata=[{"source_id": "source-1"}], grounding_context=context,
            evidence_snapshot=snapshot)


def test_answer_span_first_requires_the_verified_span_as_correct_option():
    context = "[source-1]\nThe client-server architecture separates client and server responsibilities."
    sources = [{"source_id": "source-1"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)
    span = next(item for item in spans if item["text"] == "client-server")
    raw = {"questions": [{
        "question": "Trong kiến trúc web, thành phần nào được nêu trong tài liệu?", "type": "mcq",
        "evidence_id": span["evidence_id"], "answer_span_id": span["answer_span_id"],
        "options": [{"id": "A", "text": "client-server"}, {"id": "B", "text": "database"},
                    {"id": "C", "text": "browser"}, {"id": "D", "text": "network"}],
        "correct_option_id": "A", "explanation": "client-server xuất hiện trong evidence.",
    }]}
    accepted = QuizService.validate_and_parse_quiz(json.dumps(raw), question_count=1,
        source_metadata=sources, grounding_context=context, evidence_snapshot=evidence, answer_spans=spans)
    assert accepted["questions"][0]["correct_option_id"] == "A"
    raw["questions"][0]["options"][0]["text"] = "architecture"
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA") as error:
        QuizService.validate_and_parse_quiz(json.dumps(raw), question_count=1,
            source_metadata=sources, grounding_context=context, evidence_snapshot=evidence, answer_spans=spans)
    assert error.value.diagnostics["grounding_failure_reason"] == "answer_span_mismatch"
    assert error.value.diagnostics["evidence_id"] == span["evidence_id"]
    assert error.value.diagnostics["answer_span_id"] == span["answer_span_id"]
    assert schema_log_fields(error.value)["evidence_id"] == span["evidence_id"]
    assert schema_log_fields(error.value)["answer_span_id"] == span["answer_span_id"]


def test_answer_span_first_restores_verified_spelling_for_presentation_only_difference():
    context = "[source-1]\nThe Client-Server architecture separates client and server responsibilities."
    sources = [{"source_id": "source-1"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)
    span = next(item for item in spans if item["text"] == "Client-Server")
    raw = {"questions": [{
        "question": "Thành phần nào được nêu trong tài liệu?", "type": "mcq",
        "evidence_id": span["evidence_id"], "answer_span_id": span["answer_span_id"],
        "options": [{"id": "A", "text": "client-server"}, {"id": "B", "text": "database"},
                    {"id": "C", "text": "browser"}, {"id": "D", "text": "network"}],
        "correct_option_id": "A", "explanation": "Đáp án xuất hiện trong evidence.",
    }]}
    accepted = QuizService.validate_and_parse_quiz(json.dumps(raw), question_count=1,
        source_metadata=sources, grounding_context=context, evidence_snapshot=evidence, answer_spans=spans)
    assert accepted["questions"][0]["options"][0]["text"] == "Client-Server"


def test_answer_span_first_recovers_only_an_unambiguous_bad_identifier():
    context = "[source-1]\nThe client-server architecture separates client and server responsibilities."
    sources = [{"source_id": "source-1"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)
    span = next(item for item in spans if item["text"] == "client-server")
    raw = {"questions": [{
        "question": "Kiến trúc nào được nêu trong tài liệu?", "type": "mcq",
        "evidence_id": span["evidence_id"], "answer_span_id": "mistyped-id",
        "options": [{"id": "A", "text": "client-server"}, {"id": "B", "text": "database"},
                    {"id": "C", "text": "browser"}, {"id": "D", "text": "network"}],
        "correct_option_id": "A", "explanation": "Đáp án có trong evidence.",
    }]}
    result = QuizService.validate_and_parse_quiz(json.dumps(raw), question_count=1,
        source_metadata=sources, grounding_context=context, evidence_snapshot=evidence, answer_spans=spans)
    assert result["questions"][0]["options"][0]["text"] == "client-server"


def test_answer_span_snapshot_keeps_vietnamese_phrases_not_word_fragments():
    snapshot = QuizService._evidence_snapshot("[source-1]\nHàm kiểm tra chuỗi bắt đầu bằng tiền tố.", [{"source_id": "source-1"}])
    spans = QuizService._answer_span_snapshot(snapshot)
    assert any("kiểm tra" in span["text"] for span in spans)
    assert not any(span["text"] == "kiểm" for span in spans)


@pytest.mark.parametrize("evidence, required, rejected", [
    ("Danh từ xác định tên của đối tượng.", "Danh từ", "Danh"),
    ("Phân trang chia kết quả thành nhiều trang.", "Phân trang", "Phân"),
    ("Lọc dữ liệu giới hạn các bản ghi hiển thị.", "Lọc dữ liệu", "Lọc"),
    ("Sắp xếp dữ liệu theo một tiêu chí.", "Sắp xếp", "Sắp"),
])
def test_answer_span_snapshot_rejects_truncated_vietnamese_concepts(evidence, required, rejected):
    snapshot = QuizService._evidence_snapshot("[source-1]\n" + evidence, [{"source_id": "source-1"}])
    texts = [span["text"] for span in QuizService._answer_span_snapshot(snapshot)]
    assert any(required in text for text in texts)
    assert rejected not in texts


def test_answer_span_snapshot_keeps_single_token_technical_identifiers():
    snapshot = QuizService._evidence_snapshot("[source-1]\nREST uses GET with ProblemDetails for API errors.", [{"source_id": "source-1"}])
    texts = [span["text"] for span in QuizService._answer_span_snapshot(snapshot)]
    assert {"REST", "GET", "ProblemDetails"} <= set(texts)


def test_answer_span_snapshot_keeps_python_keywords_builtins_and_expressions():
    snapshot = QuizService._evidence_snapshot(
        "[source-1]\ndef value(): return len(range(3))\ncontinue breaks no loop.", [{"source_id": "source-1"}])
    texts = {span["text"] for span in QuizService._answer_span_snapshot(snapshot)}
    assert {"def", "return", "continue", "len", "range"} <= texts


def test_answer_span_snapshot_does_not_select_a_phrase_duplicated_in_its_evidence():
    spans = QuizService._answer_span_snapshot([
        {"evidence_id": "e1", "source_id": "source-1", "evidence": "for and for"},
    ])
    assert not any(span["text"].casefold() == "for" for span in spans)


def test_same_answer_span_is_kept_for_each_evidence_and_clean_evidence_wins():
    evidence = [
        {"evidence_id": "e1", "source_id": "source-1",
         "evidence": "Câu | lệnh | break | | --- | ----- |"},
        {"evidence_id": "e2", "source_id": "source-1",
         "evidence": "break là từ khóa đặc biệt dùng để thoát khỏi vòng lặp chứa nó."},
    ]
    spans = QuizService._answer_span_snapshot(evidence)
    break_spans = [span for span in spans if span["text"].casefold() == "break"]
    assert {span["evidence_id"] for span in break_spans} == {"e1", "e2"}
    selected = QuizService._select_question_candidates(
        break_spans, 1, topic="Chuong 3", evidence_snapshot=evidence)
    assert selected[0]["evidence_id"] == "e2"


def test_pdf_wrapped_bullets_are_preserved_as_complete_verified_evidence_units():
    context = ("[source-1]\n"
               "\uf0a7Các lệnh đồng cấp phải thụt dòng\nnhư nhau, nếu không sẽ gây lỗi\n"
               "\uf0a7Khối lệnh bên trong if và lệnh lặp\nphải thụt dòng sâu hơn.")
    evidence = QuizService._evidence_snapshot(context, [{"source_id":"source-1"}])
    assert [item["evidence"] for item in evidence] == [
        "\uf0a7Các lệnh đồng cấp phải thụt dòng như nhau, nếu không sẽ gây lỗi",
        "\uf0a7Khối lệnh bên trong if và lệnh lặp phải thụt dòng sâu hơn.",
    ]
    assert all(item["evidence"] in QuizService._normalize_grounding_text(context) for item in evidence)


def test_pdf_section_number_is_not_misclassified_as_a_complete_answer_statement():
    evidence=[{"evidence_id":"e1","source_id":"source-1",
               "evidence":"3/2020 01 Một số quy tắc 02 Biểu thức logic 03 Cấu trúc rẽ nhánh 1."}]
    assert not any(span.get("span_kind")=="statement" for span in QuizService._answer_span_snapshot(evidence))


def test_complete_source_statements_are_preferred_and_keep_distractors_in_same_publication():
    metadata = {"document_id":"doc-1","document_version_id":"v1","source_sha256":"h1"}
    evidence = [
        {"evidence_id":"e1","source_id":"chunk-1","evidence":"Các lệnh đồng cấp phải thụt dòng như nhau.",**metadata},
        {"evidence_id":"e2","source_id":"chunk-2","evidence":"Python không dùng cặp ngoặc nhọn để bao khối lệnh.",**metadata},
        {"evidence_id":"e3","source_id":"chunk-3","evidence":"Lệnh bên trong hàm cần thụt sâu hơn khi chạy.",**metadata},
        {"evidence_id":"e4","source_id":"chunk-4","evidence":"Vòng lặp while kiểm tra điều kiện trước mỗi bước.",**metadata},
        {"evidence_id":"e5","source_id":"chunk-5","evidence":"Tài liệu khác chỉ áp dụng một quy tắc riêng.",
         "document_id":"doc-1","document_version_id":"v2","source_sha256":"h2"},
    ]
    spans=QuizService._answer_span_snapshot(evidence)
    candidates=[span for span in spans if span.get("span_kind")=="statement"]
    assert len(candidates)==5
    distractors=QuizService._grounded_distractors(candidates[0],spans,evidence)
    assert len(distractors)==3
    assert all(item.get("span_kind")=="statement" for item in distractors)
    assert all(item["evidence_id"]!="e5" for item in distractors)


def test_candidate_selection_prefers_source_statements_relevant_to_topic():
    spans=[
        {"answer_span_id":"a1","evidence_id":"e1","text":"Python does not wrap its command block with braces.","span_kind":"statement"},
        {"answer_span_id":"a2","evidence_id":"e2","text":"A loop repeats commands while its condition holds.","span_kind":"statement"},
    ]
    assert QuizService._select_question_candidates(spans,1,topic="loop condition")[0]["answer_span_id"]=="a2"


def test_candidate_selection_prefers_exact_topic_keyword_over_an_unrelated_statement():
    spans=[
        {"answer_span_id":"indentation","evidence_id":"e1","span_kind":"statement",
         "text":"Python requires indented commands inside a function body."},
        {"answer_span_id":"while","evidence_id":"e2","span_kind":"term","text":"while"},
        {"answer_span_id":"for","evidence_id":"e3","span_kind":"term","text":"for"},
        {"answer_span_id":"break","evidence_id":"e4","span_kind":"term","text":"break"},
    ]
    selected=QuizService._select_question_candidates(spans,1,topic="while loop")
    assert selected[0]["answer_span_id"]=="while"


def test_phrase_distractors_can_differ_in_surface_words_inside_the_same_evidence_unit():
    publication={"document_id":"doc-1","document_version_id":"v1","source_sha256":"h1"}
    evidence=[{"evidence_id":"e1","source_id":"chunk-1",
               "evidence":"continue bỏ qua lượt hiện tại, phần lệnh còn lại, bước kế tiếp và chuyển sang lượt mới.",
               **publication}]
    candidate={"answer_span_id":"a1","evidence_id":"e1","span_kind":"phrase","text":"lượt hiện tại"}
    spans=[candidate,
           {"answer_span_id":"a2","evidence_id":"e1","span_kind":"phrase","text":"phần lệnh còn lại"},
           {"answer_span_id":"a3","evidence_id":"e1","span_kind":"phrase","text":"bước kế tiếp"},
           {"answer_span_id":"a4","evidence_id":"e1","span_kind":"phrase","text":"chuyển sang"}]
    assert {item["text"] for item in QuizService._grounded_distractors(candidate,spans,evidence)}=={
        "phần lệnh còn lại","bước kế tiếp","chuyển sang",
    }


def test_unrelated_no_overlap_phrase_from_another_evidence_unit_is_not_a_distractor():
    publication={"document_id":"doc-1","document_version_id":"v1","source_sha256":"h1"}
    evidence=[{"evidence_id":"e1","source_id":"chunk-1","evidence":"lượt hiện tại",**publication},
              {"evidence_id":"e2","source_id":"chunk-2","evidence":"danh sách sinh viên",**publication}]
    candidate={"answer_span_id":"a1","evidence_id":"e1","span_kind":"phrase","text":"lượt hiện tại"}
    unrelated={"answer_span_id":"a2","evidence_id":"e2","span_kind":"phrase","text":"danh sách sinh viên"}
    assert QuizService._grounded_distractors(candidate,[candidate,unrelated],evidence)==[]


def test_chapter_three_control_flow_evidence_supports_one_and_three_distinct_grounded_candidates():
    metadata={"document_id":"moodle:course:2:resource:17","document_version_id":"v17",
              "source_sha256":"chapter-three-hash"}
    evidence=[
        {"evidence_id":"e1","source_id":"chunk-1",
         "evidence":"Trong vòng while, điều kiện đúng thì khối lệnh được thực hiện.",**metadata},
        {"evidence_id":"e2","source_id":"chunk-2",
         "evidence":"break là từ khóa đặc biệt dùng để thoát khỏi vòng lặp chứa nó.",**metadata},
        {"evidence_id":"e3","source_id":"chunk-3",
         "evidence":"continue là từ khóa dùng để nhảy tới lần lặp kế tiếp.",**metadata},
        {"evidence_id":"e4","source_id":"chunk-4",
         "evidence":"Cấu trúc for sử dụng range để tạo dãy giá trị cho vòng lặp.",**metadata},
    ]
    spans=QuizService._answer_span_snapshot(evidence)
    topic="vòng lặp while"
    qualified=[span for span in spans
               if QuizService._readable_source_phrase(span["text"])
               and len(QuizService._grounded_distractors(span,spans,evidence,topic=topic))==3]
    one=QuizService._select_question_candidates(qualified,1,topic=topic,evidence_snapshot=evidence)
    three=QuizService._select_question_candidates(qualified,3,topic=topic,evidence_snapshot=evidence)
    assert len(one)==1 and one[0]["text"]=="while"
    assert len(three)==3
    assert len({span["evidence_id"] for span in three})==3
    assert all(len(QuizService._grounded_distractors(span,spans,evidence,topic=topic))==3 for span in three)


def test_candidate_selection_spreads_across_active_documents_when_selecting_all():
    evidence=[
        {"evidence_id":"e1","source_id":"a1","document_id":"doc-a","version":"v1","source_sha256":"ha"},
        {"evidence_id":"e2","source_id":"a2","document_id":"doc-a","version":"v1","source_sha256":"ha"},
        {"evidence_id":"e3","source_id":"b1","document_id":"doc-b","version":"v3","source_sha256":"hb"},
    ]
    spans=[
        {"answer_span_id":"a1","evidence_id":"e1","text":"A useful first concept statement.","span_kind":"statement"},
        {"answer_span_id":"a2","evidence_id":"e2","text":"A useful second concept statement.","span_kind":"statement"},
        {"answer_span_id":"b1","evidence_id":"e3","text":"A useful third concept statement.","span_kind":"statement"},
    ]
    selected=QuizService._select_question_candidates(spans,2,evidence_snapshot=evidence)
    selected_docs={next(item["document_id"] for item in evidence if item["evidence_id"]==span["evidence_id"])
                   for span in selected}
    assert selected_docs=={"doc-a","doc-b"}


def test_topic_matching_python_control_keyword_uses_only_source_keyword_distractors():
    publication={"document_id":"doc-17","version":"v1"}
    evidence=[
        {"evidence_id":"e1","source_id":"chunk-1","evidence":"Cấu trúc lặp while","content_hash":"chunk-h1",**publication},
        {"evidence_id":"e2","source_id":"chunk-2","evidence":"lệnh break trong vòng lặp","content_hash":"chunk-h2",**publication},
        {"evidence_id":"e3","source_id":"chunk-3","evidence":"Cấu trúc for để lặp","content_hash":"chunk-h3",**publication},
        {"evidence_id":"e4","source_id":"chunk-4","evidence":"Câu lệnh if","content_hash":"chunk-h4",**publication},
    ]
    spans=QuizService._answer_span_snapshot(evidence)
    selected=QuizService._select_question_candidates(spans,1,topic="vòng lặp while")
    assert selected[0]["text"]=="while"
    assert selected[0]["span_kind"]=="term"
    distractors=QuizService._grounded_distractors(selected[0],spans,evidence)
    assert {item["text"] for item in distractors}=={"break","for","if"}
    assert all(item["span_kind"]=="term" for item in distractors)
    assert all(QuizService._publication_for_evidence(item["evidence_id"],evidence)==
               QuizService._publication_for_evidence(selected[0]["evidence_id"],evidence)
               for item in distractors)


def test_actual_learning_source_provenance_groups_chunk_hashes_by_exact_document_version():
    evidence=[
        {"evidence_id":"e1","source_id":"chunk-a","evidence":"Cấu trúc lặp while","document_id":"doc-17","version":"v1","content_hash":"chunk-a-hash"},
        {"evidence_id":"e2","source_id":"chunk-b","evidence":"lệnh break trong vòng lặp","document_id":"doc-17","version":"v1","content_hash":"chunk-b-hash"},
        {"evidence_id":"e3","source_id":"chunk-c","evidence":"Cấu trúc for để lặp","document_id":"doc-17","version":"v1","content_hash":"chunk-c-hash"},
        {"evidence_id":"e4","source_id":"chunk-d","evidence":"Câu lệnh if","document_id":"doc-17","version":"v1","content_hash":"chunk-d-hash"},
        {"evidence_id":"e5","source_id":"chunk-e","evidence":"Câu lệnh try","document_id":"doc-17","version":"v2","content_hash":"chunk-e-hash"},
    ]
    spans=QuizService._answer_span_snapshot(evidence)
    span=next(item for item in spans if item["text"]=="while")
    distractors=QuizService._grounded_distractors(span,spans,evidence)
    assert {item["text"] for item in distractors}=={"break","for","if"}
    assert all(item["evidence_id"]!="e5" for item in distractors)


def test_answer_span_candidates_do_not_cross_punctuation_or_consume_an_entire_evidence_unit():
    spans = QuizService._answer_span_snapshot([
        {"evidence_id": "e1", "source_id": "source-1", "evidence": "GET. POST handles requests."},
        {"evidence_id": "e2", "source_id": "source-1", "evidence": "Phân trang"},
    ])
    texts = {span["text"] for span in spans}
    assert "GET POST" not in texts
    assert "Phân trang" not in texts
    assert "GET" in texts and "POST" in texts


def test_verified_evidence_requires_evidence_id_instead_of_legacy_grounding_fallback():
    context = "[source-1]\nPython uses return to leave a function."
    sources = [{"source_id": "source-1"}]
    snapshot = QuizService._evidence_snapshot(context, sources)
    raw = {"questions": [{
        "question": "Từ khóa nào rời hàm?", "type": "mcq",
        "options": [{"id": "A", "text": "return"}, {"id": "B", "text": "break"},
                    {"id": "C", "text": "continue"}, {"id": "D", "text": "pass"}],
        "correct_option_id": "A", "explanation": "return có trong evidence.",
        "grounding_evidence": "Python uses return to leave a function.",
    }]}
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA") as error:
        QuizService.validate_and_parse_quiz(json.dumps(raw), question_count=1,
            source_metadata=sources, grounding_context=context, evidence_snapshot=snapshot,
            answer_spans=QuizService._answer_span_snapshot(snapshot))
    assert error.value.diagnostics["grounding_failure_reason"] == "evidence_id_not_in_snapshot"


def test_three_evidence_first_questions_are_accepted_only_with_matching_spans():
    context = "[chapter-s03]\nREST resources use HTTP methods and status codes for API interactions."
    sources = [{"source_id": "chapter-s03"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)[:3]
    assert len(spans) == 3
    questions=[]
    for number, span in enumerate(spans, 1):
        questions.append({
            "question": f"Thuật ngữ nào được nêu trong tài liệu REST ở ý {number}?", "type": "mcq",
            "evidence_id": span["evidence_id"], "answer_span_id": span["answer_span_id"],
            "options": [{"id": "A", "text": span["text"]}, {"id": "B", "text": f"wrong-{number}-b"},
                        {"id": "C", "text": f"wrong-{number}-c"}, {"id": "D", "text": f"wrong-{number}-d"}],
            "correct_option_id": "A", "explanation": "Đáp án được sao chép từ evidence.",
        })
    result = QuizService.validate_and_parse_quiz(json.dumps({"questions": questions}), question_count=3,
        source_metadata=sources, grounding_context=context, evidence_snapshot=evidence, answer_spans=QuizService._answer_span_snapshot(evidence))
    assert len(result["questions"]) == 3


def test_batch_semantic_validation_counts_valid_and_invalid_questions_without_persisting_them():
    context = "[chapter-s03]\nREST resources use HTTP methods and status codes for API interactions."
    sources = [{"source_id": "chapter-s03"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)[:2]
    questions=[]
    for number, span in enumerate(spans, 1):
        answer = span["text"] if number == 1 else "paraphrased-answer"
        questions.append({
            "question": f"Câu REST độc lập {number}?", "type": "mcq",
            "evidence_id": span["evidence_id"], "answer_span_id": span["answer_span_id"],
            "options": [{"id": "A", "text": answer}, {"id": "B", "text": f"wrong-{number}-b"},
                        {"id": "C", "text": f"wrong-{number}-c"}, {"id": "D", "text": f"wrong-{number}-d"}],
            "correct_option_id": "A", "explanation": "Evidence-first fixture.",
        })
    diagnostics={}
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA") as error:
        QuizService.validate_and_parse_quiz(json.dumps({"questions": questions}), question_count=2,
            source_metadata=sources, grounding_context=context, evidence_snapshot=evidence,
            answer_spans=QuizService._answer_span_snapshot(evidence), _diagnostics=diagnostics)
    assert error.value.diagnostics["grounding_failure_reason"] == "answer_span_mismatch"
    assert error.value.diagnostics["validated_count"] == 1
    assert error.value.diagnostics["requested_count"] == 2
    assert error.value.diagnostics["rejected_count"] == 1
    assert diagnostics["semantic_result"] == "rejected"


def test_batch_semantic_validation_reports_two_invalid_questions():
    context = "[chapter-s03]\nREST resources use HTTP methods and status codes for API interactions."
    sources = [{"source_id": "chapter-s03"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)[:2]
    questions=[{
        "question": f"Câu REST không hợp lệ {number}?", "type": "mcq",
        "evidence_id": span["evidence_id"], "answer_span_id": span["answer_span_id"],
        "options": [{"id": "A", "text": f"wrong-{number}"}, {"id": "B", "text": f"b-{number}"},
                    {"id": "C", "text": f"c-{number}"}, {"id": "D", "text": f"d-{number}"}],
        "correct_option_id": "A", "explanation": "Evidence-first fixture.",
    } for number, span in enumerate(spans, 1)]
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA") as error:
        QuizService.validate_and_parse_quiz(json.dumps({"questions": questions}), question_count=2,
            source_metadata=sources, grounding_context=context, evidence_snapshot=evidence,
            answer_spans=QuizService._answer_span_snapshot(evidence))
    assert error.value.diagnostics["validated_count"] == 0
    assert error.value.diagnostics["requested_count"] == 2
    assert error.value.diagnostics["rejected_count"] == 2


def test_candidate_selection_binds_distinct_spans_before_generation():
    context = "[chapter-a]\nREST uses GET and POST methods.\n\n[chapter-b]\nProblemDetails describes API errors."
    sources = [{"source_id": "chapter-a"}, {"source_id": "chapter-b"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    candidates = QuizService._select_question_candidates(QuizService._answer_span_snapshot(evidence), 2)
    assert len(candidates) == 2
    assert len({candidate["answer_span_id"] for candidate in candidates}) == 2
    assert len({candidate["evidence_id"] for candidate in candidates}) == 2


def test_candidate_binding_rejects_a_valid_span_assigned_to_the_wrong_question():
    context = "[chapter-a]\nREST uses GET and POST methods."
    sources = [{"source_id": "chapter-a"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    candidates = QuizService._select_question_candidates(QuizService._answer_span_snapshot(evidence), 2)
    assert len(candidates) == 2
    questions=[]
    for index, candidate in enumerate(reversed(candidates), 1):
        questions.append({
            "question": f"Câu hỏi candidate {index}?", "type": "mcq",
            "evidence_id": candidate["evidence_id"], "answer_span_id": candidate["answer_span_id"],
            "options": [{"id": "A", "text": candidate["text"]}, {"id": "B", "text": f"wrong-{index}-b"},
                        {"id": "C", "text": f"wrong-{index}-c"}, {"id": "D", "text": f"wrong-{index}-d"}],
            "correct_option_id": "A", "explanation": "Candidate binding fixture.",
        })
    with pytest.raises(ValueError, match="INVALID_QUIZ_SCHEMA") as error:
        QuizService.validate_and_parse_quiz(json.dumps({"questions": questions}), question_count=2,
            source_metadata=sources, grounding_context=context, evidence_snapshot=evidence,
            answer_spans=candidates, candidate_bindings=candidates)
    assert error.value.diagnostics["grounding_failure_reason"] == "answer_span_binding_mismatch"
    assert error.value.diagnostics["validated_count"] == 0
    assert error.value.diagnostics["rejected_count"] == 2


def test_existing_persisted_quiz_without_grounding_field_keeps_historical_grading():
    stored = [{
        "question_id": "historical-question", "question": "Historical question",
        "type": "mcq", "options": [
            {"id": "stored-correct", "text": "private correct text"},
            {"id": "stored-wrong", "text": "private wrong text"},
        ],
        "correct_option_id": "stored-correct", "explanation": "Historical rationale",
    }]
    result = GradingService().grade(stored, [{
        "question_id": "historical-question", "selected_option_id": "stored-wrong",
        "correct": True, "score": 100,
    }])
    assert result["score_percent"] == 0
    assert result["correct_count"] == 0

def test_grounded_answer_repeated_in_model_stem_is_rejected_not_substituted():
    context = ("[source-1]\nbreak là từ khóa đặc biệt dùng để thoát khỏi vòng lặp chứa nó, "
               "while kiểm tra điều kiện, for duyệt qua dãy, continue bỏ qua lượt hiện tại.")
    sources = [{"source_id":"source-1"}]
    evidence = QuizService._evidence_snapshot(context, sources)
    spans = QuizService._answer_span_snapshot(evidence)
    candidate = next(span for span in spans if span["text"] == "thoát khỏi vòng lặp")
    generated = {"questions":[{"question":"Lệnh nào dùng để thoát khỏi vòng lặp?",
        "correct_answer":"thoát khỏi vòng lặp",
        "distractors":["bỏ qua lượt hiện tại","lặp điều kiện","duyệt qua dãy"],
        "explanation":evidence[0]["evidence"]}]}
    with pytest.raises(OutputSchemaError) as error:
        QuizService._assemble_grounded_quiz(
            generated,[candidate],spans,evidence,topic="vòng lặp")
    assert error.value.category=="question_quality"


def test_grounded_distractors_reject_near_duplicate_source_fragments():
    metadata = {"document_id":"doc-break","document_version_id":"v1","source_sha256":"sha-break"}
    evidence = [{"evidence_id":"e1","source_id":"chunk-1",
                 "evidence":"break là từ khóa đặc biệt dùng để thoát khỏi vòng lặp chứa nó.", **metadata}]
    answer = {"answer_span_id":"a1","evidence_id":"e1","span_kind":"phrase",
              "text":"thoát khỏi vòng lặp"}
    spans = [answer,
             {"answer_span_id":"a2","evidence_id":"e1","span_kind":"phrase","text":"khỏi vòng lặp chứa"},
             {"answer_span_id":"a3","evidence_id":"e1","span_kind":"phrase","text":"vòng lặp chứa nó"},
             {"answer_span_id":"a4","evidence_id":"e1","span_kind":"phrase","text":"vòng lặp chứa"}]

    distractors = QuizService._grounded_distractors(answer, spans, evidence)

    assert len(distractors) < 3
    normalized = [" ".join(item["text"].casefold().split()) for item in distractors]
    assert len(normalized) == len(set(normalized))


def test_topic_grounded_distractors_reject_ocr_fragments_and_unrelated_phrases():
    metadata={"document_id":"chapter-2","document_version_id":"v1","source_sha256":"hash"}
    evidence=[{"evidence_id":"e1","source_id":"chunk-1",**metadata}]
    answer={"answer_span_id":"a0","evidence_id":"e1","span_kind":"phrase",
            "text":"đảo danh sách list"}
    spans=[
        answer,
        {"answer_span_id":"bad-1","evidence_id":"e1","span_kind":"phrase",
         "text":"thức reverse trong list"},
        {"answer_span_id":"bad-2","evidence_id":"e1","span_kind":"phrase",
         "text":"reverse Phương"},
        {"answer_span_id":"bad-3","evidence_id":"e1","span_kind":"phrase",
         "text":"Python là một đối"},
        {"answer_span_id":"good-1","evidence_id":"e1","span_kind":"phrase",
         "text":"Python List append"},
    ]

    distractors=QuizService._grounded_distractors(
        answer,spans,evidence,topic="danh sách List trong Python")

    assert {item["answer_span_id"] for item in distractors}=={"good-1"}
    assert len(distractors)<3


def test_line_preserving_pdf_evidence_builds_plausible_definition_distractors():
    source_text = """2.4. Phương thức insert
Phương thức insert trong list: chèn giá trị vào vị trí thích hợp.
list.insert(vị trí, giá trị)
2.5. Phương thức append
Phương thức append trong list: chèn giá trị vào cuối danh sách.
list.append(giá trị)
2.6. Phương thức remove
Phương thức remove trong list: xóa giá trị đầu danh sách.
list.remove(giá trị)
2.7. Phương thức reverse
Phương thức reverse trong list: đảo danh sách.
list.reverse()
2.8. Phương thức sort
Phương thức sort trong list: sắp xếp danh sách.
list.sort()"""
    metadata = [{"source_id": "chapter-2", "document_id": "moodle:resource:16",
                 "document_version_id": "chapter-2-v1", "source_sha256": "verified-source"}]
    evidence = QuizService._evidence_snapshot("[chapter-2]\n" + source_text, metadata)
    spans = QuizService._answer_span_snapshot(evidence)
    topic = "Danh sách Python và phương thức reverse"
    qualified = [span for span in spans
                 if QuizService._readable_source_phrase(span["text"])
                 and QuizService._has_nonempty_grounding_cloze(span, evidence)
                 and len(QuizService._grounded_distractors(span, spans, evidence, topic=topic)) == 3]
    selected = QuizService._select_question_candidates(qualified, 1, topic=topic, evidence_snapshot=evidence)
    assert selected[0]["span_kind"] == "definition_value"
    assert selected[0]["text"] == "đảo danh sách"
    answer = selected[0]

    distractors = QuizService._grounded_distractors(answer, spans, evidence, topic=topic)

    assert len(distractors) == 3
    assert {item["text"] for item in distractors} == {
        "sắp xếp danh sách",
        "xóa giá trị đầu danh sách",
        "chèn giá trị vào cuối danh sách",
    }
    assert all(item["document_id"] == "moodle:resource:16"
               and item["document_version_id"] == "chapter-2-v1"
               and item["source_sha256"] == "verified-source" for item in evidence)


def test_generation_skips_whole_evidence_answer_but_keeps_source_definition_distractors():
    metadata = [{"source_id": "chapter-2", "document_id": "moodle:resource:16",
                 "document_version_id": "chapter-2-v1", "source_sha256": "verified-source"}]
    evidence = QuizService._evidence_snapshot(
        "[chapter-2]\nPhương thức reverse trong list: đảo danh sách", metadata)
    spans = QuizService._answer_span_snapshot(evidence)
    whole_statement = next(span for span in spans if span["span_kind"] == "statement")
    concise_answer = next(span for span in spans if span["text"] == "đảo danh sách")

    assert whole_statement["text"] == evidence[0]["evidence"]
    assert not QuizService._has_nonempty_grounding_cloze(whole_statement, evidence)
    assert QuizService._has_nonempty_grounding_cloze(concise_answer, evidence)
    assert whole_statement in spans


def test_answer_span_reveal_detection_covers_single_word_code_answers():
    assert QuizService._answer_span_revealed(
        "Lệnh nào xác định đoạn mã sau vòng lặp while kết thúc?", "while"
    )
    assert QuizService._answer_span_revealed(
        "Lệnh break được sử dụng để dừng vòng lặp?", "break"
    )
    assert not QuizService._answer_span_revealed(
        "Lệnh nào giúp dừng vòng lặp hiện tại?", "continue"
    )
    assert not QuizService._answer_span_revealed(
        "What does the different condition evaluate?", "if"
    )


def test_stem_cannot_refer_to_a_code_example_the_learner_cannot_see():
    stem="Đoạn mã sau này sử dụng từ khóa nào để tạo vòng lặp?"
    assert QuizService._learner_question_issue(stem)=="missing_code_in_question"
    assert QuizService._learner_question_issue(stem+"\n```python\nfor i in range(3):\n    print(i)\n```") is None


def test_topic_relevance_requires_supporting_terms_in_the_candidate_evidence():
    evidence = [
        {"evidence_id":"e1", "evidence":"Hàm là một khối lệnh thực hiện một công việc hoàn chỉnh."},
        {"evidence_id":"e2", "evidence":"factorial(n) returns 1 when n == 0; otherwise it calls factorial(n - 1)."},
    ]
    unrelated = {"evidence_id":"e1", "text":"khối lệnh thực hiện"}
    relevant = {"evidence_id":"e2", "text":"factorial"}
    assert not QuizService._topic_relevant_span(unrelated, "recursion factorial", evidence)
    assert QuizService._topic_relevant_span(relevant, "recursion factorial", evidence)
    loop_evidence = [{"evidence_id":"loop", "evidence":"The for loop iterates over range values."}]
    assert QuizService._topic_relevant_span(
        {"evidence_id":"loop", "text":"for"}, "for", loop_evidence)
