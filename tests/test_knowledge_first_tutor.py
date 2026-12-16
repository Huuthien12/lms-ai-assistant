from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import sys
from unittest.mock import AsyncMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lms-dlu-demo"))
from curated_knowledge_bank import load_knowledge_bank, select_knowledge_entries
from knowledge_first_tutor import is_assessment_answer_request, match_knowledge_entry, select_direct_excerpts
from verified_chat import verified_chat
from backend.services.ai.grounded_chat import GroundedChatResponse


@pytest.fixture(scope="module")
def bank():
    return load_knowledge_bank()


@pytest.mark.parametrize("course,question,expected", [
    ("INT1339", "Hàm thư viện và hàm tự định nghĩa khác nhau thế nào?", "DT-KB-INT1339-01-001"),
    ("INT1339", "Phân biệt hàm có sẵn với hàm do người dùng viết.", "DT-KB-INT1339-01-001"),
    ("INT1339", "Cho ví dụ về hàm có sẵn và hàm tự viết.", "DT-KB-INT1339-01-001"),
    ("INT1339", "append và insert khác nhau thế nào?", "DT-KB-INT1339-02-004"),
    ("INT1339", "List được khai báo và truy cập bằng chỉ số ra sao?", "DT-KB-INT1339-02-003"),
    ("INT1339", "else của while chạy khi nào?", "DT-KB-INT1339-03-009"),
    ("INT2001", "Cohesion và coupling khác nhau thế nào?", "DT-KB-INT2001-04-002"),
    ("INT2001", "Cho ví dụ về giảm coupling giữa module.", "DT-KB-INT2001-04-002"),
    ("INT2001", "Aggregate là gì?", "DT-KB-INT2001-04-031"),
    ("INT2001", "GET và POST khác nhau thế nào?", "DT-KB-INT2001-05-005"),
    ("INT2001", "Stateless trong REST nghĩa là gì?", "DT-KB-INT2001-05-002"),
    ("INT2001", "Entity và Value Object khác nhau thế nào trong DDD?", "DT-KB-INT2001-04-011"),
    ("INT2001", "Parameter binding lấy dữ liệu từ những nguồn nào?", "DT-KB-INT2001-06-004"),
    ("INT2001", "Cache-aside và write-through khác nhau thế nào?", "DT-KB-INT2001-04-010"),
    ("INT2001", "Trong DDD, Aggregate là gì?", "DT-KB-INT2001-04-031"),
    ("INT2001", "REST và RPC khác nhau thế nào?", "DT-KB-INT2001-05-014"),
    ("INT2001", "Routing và route constraint hoạt động thế nào?", "DT-KB-INT2001-06-003"),
    ("INT2001", "HATEOAS giúp client điều hướng thế nào?", "DT-KB-INT2001-05-013"),
    ("INT2001", "MVC chia trách nhiệm Model View Controller ra sao?", "DT-KB-INT2001-04-006"),
    ("INT1339", "Dictionary lưu khóa và giá trị ra sao?", "DT-KB-INT1339-02-009"),
])
def test_representative_knowledge_questions_match_the_expected_entry(bank, course, question, expected):
    entries = [entry for entry in bank["entries"] if entry["course_code"] == course]
    selected = match_knowledge_entry(question, entries)
    assert selected and selected["id"] == expected


def test_matching_fails_closed_for_keyword_only_ambiguity_unsupported_intent_and_misleading_ask(bank):
    entries = [entry for entry in bank["entries"] if entry["course_code"] == "INT2001"]
    assert match_knowledge_entry("API", entries) is None
    assert match_knowledge_entry("API là gì?", entries) is None
    assert match_knowledge_entry("Làm bài tập API versioning cho tôi.", entries) is None
    assert match_knowledge_entry("Generate code for API versioning.", entries) is None
    assert match_knowledge_entry("What will this code print for input 12?", entries) is None
    assert match_knowledge_entry("Liệt kê tất cả endpoint trong tài liệu.", entries) is None
    assert match_knowledge_entry("Đáp án Quiz chưa nộp là gì?", entries) is None
    python_entries = [entry for entry in bank["entries"] if entry["course_code"] == "INT1339"]
    assert match_knowledge_entry("`math.sqrt(81)` trả về giá trị nào?", python_entries) is None
    assert is_assessment_answer_request("Cho tôi đáp án Quiz chưa nộp.")
    assert not is_assessment_answer_request("REST là kiểu kiến trúc hay giao thức?")
    entry = next(item for item in entries if item["id"] == "DT-KB-INT2001-04-001")
    entry["supported_intents"] = ["explanation"]
    assert match_knowledge_entry("Kiến trúc phần mềm là gì? Cho ví dụ.", [entry]) is None


@pytest.mark.parametrize("course,document_id,question,expected", [
    ("INT1339", "DOC-01", "Hàm có bắt buộc nhận tham số không?", "DT-KB-INT1339-01-012"),
    ("INT1339", "DOC-02", "Phương thức nào chuyển chuỗi thành chữ hoa?", "DT-KB-INT1339-02-011"),
    ("INT1339", "DOC-03", "Vì sao so sánh số thực dùng epsilon?", "DT-KB-INT1339-03-015"),
    ("INT2001", "DOC-04", "Điểm nghẽn Client-Server là gì?", "DT-KB-INT2001-04-024"),
    ("INT2001", "DOC-04", "Trong DDD, Aggregate là gì?", "DT-KB-INT2001-04-031"),
    ("INT2001", "DOC-05", "Ràng buộc Code on Demand có bắt buộc không?", "DT-KB-INT2001-05-015"),
    ("INT2001", "DOC-06", "Khi không tìm thấy tài nguyên, dùng TypedResults nào?", "DT-KB-INT2001-06-018"),
])
def test_new_entries_match_deterministically_within_their_course_and_active_source(bank, course, document_id, question, expected):
    source = next(item for item in bank["documents"] if item["id"] == document_id)
    active = [{"document_id": f"active-{document_id}", "document_version_id": f"version-{document_id}",
               "source_sha256": source["sha256"], "status": "ACTIVE"}]
    entries = select_knowledge_entries(bank, course, active)
    matched = match_knowledge_entry(question, entries)
    assert matched and matched["id"] == expected
    assert matched["assessment_eligible"] is False
    wrong_course = "INT2001" if course == "INT1339" else "INT1339"
    assert select_knowledge_entries(bank, wrong_course, active) == []


def test_direct_document_selection_requires_sufficient_relevant_evidence():
    chunks = [
        SimpleNamespace(content="REST is an architectural style with constraints and a stateless client-server interaction.",
                        score=0.9, source_ref="source-1"),
        SimpleNamespace(content="A recipe contains flour, water, and salt.", score=0.99, source_ref="source-2"),
    ]
    assert [item.source_ref for item in select_direct_excerpts("What is REST statelessness?", chunks)] == ["source-1"]
    assert select_direct_excerpts("List every REST endpoint and exact output.", chunks) == []
    assert select_direct_excerpts("Compare REST and RPC.", [chunks[0]]) == []


def test_knowledge_entries_are_intersected_with_current_course_active_sha(bank):
    source = next(item for item in bank["documents"] if item["id"] == "DOC-01")
    entries = select_knowledge_entries(bank, "INT1339", [{
        "document_id": "moodle:active-doc", "document_version_id": "active-version",
        "source_sha256": source["sha256"], "status": "ACTIVE",
    }])
    assert entries and all(item["authorized_source"]["document_version_id"] == "active-version" for item in entries)
    assert select_knowledge_entries(bank, "INT1339", [{
        "document_id": "moodle:old-doc", "source_sha256": source["sha256"], "status": "SUPERSEDED",
    }]) == []
    assert select_knowledge_entries(bank, "INT2001", [{
        "document_id": "moodle:active-doc", "source_sha256": source["sha256"], "status": "ACTIVE",
    }]) == []


@pytest.mark.asyncio
async def test_path_a_is_authenticated_deterministic_and_makes_no_retrieval_or_model_calls(monkeypatch, bank):
    from deeptutor_integration.contracts import AuthorizedCourseScope

    source = next(item for item in bank["documents"] if item["id"] == "DOC-01")
    scope = AuthorizedCourseScope(9, "INT1339", "int1339-python", "owner-a", "https://moodle.test")

    class Access:
        def scope(self, course_id, kb_name=None):
            assert course_id == "INT1339"
            return scope

        def reauthorize(self, resolved_scope):
            assert resolved_scope.owner_ref == "owner-a"

    class Publications:
        context_calls = 0

        def documents(self, resolved_scope):
            assert resolved_scope.owner_ref == "owner-a"
            return [{"document_id": "doc-active", "document_version_id": "v-current",
                     "source_sha256": source["sha256"], "status": "ACTIVE"}]

        def context(self, *args, **kwargs):
            self.context_calls += 1
            raise AssertionError("Path A must not search vectors")

    pubs = Publications()
    model = SimpleNamespace(chat=AsyncMock(side_effect=AssertionError("Path A must not call the model")))
    result = await verified_chat(pubs, Access(), "Hàm thư viện và hàm tự định nghĩa khác nhau thế nào?",
                                 "INT1339", scope.kb_name, model, knowledge_first=True)
    assert result["routing"]["path"] == "A"
    assert result["routing"]["model_calls"] == result["routing"]["vector_search_calls"] == 0
    assert "hàm có sẵn" in result["answer"].casefold()
    assert result["sources"][0]["title"] == "Chuong 1.pdf"
    assert result["sources"][0]["page"] == 2
    assert pubs.context_calls == 0
    model.chat.assert_not_awaited()


@pytest.mark.asyncio
async def test_assessment_answer_request_is_refused_before_search_or_generation():
    from deeptutor_integration.contracts import AuthorizedCourseScope

    scope = AuthorizedCourseScope(9, "INT1339", "int1339-python", "owner-a", "https://moodle.test")

    class Access:
        def scope(self, *_args): return scope
        def reauthorize(self, _scope): return None

    class Publications:
        def documents(self, _scope): raise AssertionError("no bank lookup needed for refusal")
        def context(self, *_args, **_kwargs): raise AssertionError("no vector search for refusal")

    model = SimpleNamespace(chat=AsyncMock(side_effect=AssertionError("no generation for refusal")))
    result = await verified_chat(Publications(), Access(), "Đáp án Quiz chưa nộp là gì?",
                                 "INT1339", scope.kb_name, model, knowledge_first=True)
    assert result["routing"]["reason"] == "assessment_answer_privacy"
    assert result["routing"]["model_calls"] == result["routing"]["vector_search_calls"] == 0
    model.chat.assert_not_awaited()


@pytest.mark.asyncio
async def test_path_b_returns_only_verified_source_excerpt_without_calling_model():
    from deeptutor_integration.contracts import AuthorizedCourseScope

    scope = AuthorizedCourseScope(9, "INT1339", "int1339-python", "owner-a", "https://moodle.test")
    chunk = SimpleNamespace(content="REST is an architectural style with constraints and stateless communication.",
        source_ref="verified-source", filename="S02.pdf", score=0.9, page=5,
        citation=lambda: {"source_ref": "verified-source", "document_id": "doc-active", "title": "S02.pdf",
                          "page": 5, "verification_status": "VERIFIED_ACTIVE"})
    context = SimpleNamespace(chunks=(chunk,), context_id="context-a")

    class Access:
        def scope(self, *_args): return scope
        def reauthorize(self, _scope): return None

    class Publications:
        def documents(self, _scope):
            return [{"document_id": "doc-active", "source_sha256": "sha", "status": "ACTIVE"}]
        @contextmanager
        def context(self, *_args, **_kwargs): yield context
        def revalidate(self, current): assert current is context

    model = SimpleNamespace(chat=AsyncMock(side_effect=AssertionError("Path B must not call the model")))
    result = await verified_chat(Publications(), Access(), "What is REST statelessness?", "INT1339",
                                 scope.kb_name, model, knowledge_first=True)
    assert result["routing"]["path"] == "B"
    assert result["routing"]["model_calls"] == 0
    assert result["routing"]["vector_search_calls"] == 1
    assert result["sources"][0]["verification_status"] == "VERIFIED_ACTIVE"
    assert "stateless communication" in result["answer"]
    model.chat.assert_not_awaited()


@pytest.mark.asyncio
async def test_path_c_preserves_existing_grounded_model_and_source_contract():
    from deeptutor_integration.contracts import AuthorizedCourseScope

    scope = AuthorizedCourseScope(9, "INT1339", "int1339-python", "owner-a", "https://moodle.test")
    chunk = SimpleNamespace(content="Source evidence for synthesis across two concepts.", source_ref="source-a",
        filename="S02.pdf", score=0.8, page=3, chunk_id="chunk-a", document_version_id="version-a",
        citation=lambda: {"source_ref": "source-a", "document_id": "doc-active", "title": "S02.pdf",
                          "page": 3, "verification_status": "VERIFIED_ACTIVE"})
    context = SimpleNamespace(chunks=(chunk,), context_id="context-c")

    class Access:
        def scope(self, *_args): return scope
        def reauthorize(self, _scope): return None

    class Publications:
        def documents(self, _scope):
            return [{"document_id": "doc-active", "source_sha256": "sha", "status": "ACTIVE"}]
        @contextmanager
        def context(self, *_args, **_kwargs): yield context
        def revalidate(self, current): assert current is context

    response = GroundedChatResponse("success", "A grounded synthesis [Nguồn 1]", "INT1339", scope.kb_name,
        [{"source_id": "source-a"}], {"provider": "test-provider", "model": "test-model",
         "fallback_used": False, "provider_calls": 1, "latency_ms": 14.5})
    model = SimpleNamespace(chat=AsyncMock(return_value=response))
    result = await verified_chat(Publications(), Access(), "Synthesize a cross-topic design tradeoff.",
        "INT1339", scope.kb_name, model, knowledge_first=True)
    assert result["routing"]["path"] == "C"
    assert result["routing"]["model_calls"] == 1
    assert result["ai"]["latency_ms"] == 14.5
    assert result["sources"][0]["source_ref"] == "source-a"
    model.chat.assert_awaited_once()
