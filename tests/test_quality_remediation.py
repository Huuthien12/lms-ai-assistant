"""Source safety regression cases from the six-session review."""
import ast
import re
from types import SimpleNamespace

import pytest

from curated_knowledge_bank import load_knowledge_bank
from knowledge_first_tutor import match_knowledge_entry, readable_evidence, select_direct_excerpts


@pytest.mark.parametrize("text", [
    "if 1<=n and n>=100:\n break",
    "def GiaiPTB1(a,b): def XuatChuoi(chuoi):",
    'app.MapGet("/todos", (IRepo r) => mô tả cột thứ hai',
    "| LIFO | footer | 12 |",
])
def test_unreliable_extraction_is_not_instructional_code(text):
    assert not readable_evidence(text)
    assert not select_direct_excerpts(text,[SimpleNamespace(content=text, score=1)])


@pytest.mark.parametrize("question,key,page",[
    ("Cho em ví dụ cách gọi hàm GiaiPTB1 trong bài giảng.","01-002",3),
    ("Cho ví dụ về Dependency Injection trong Minimal API","06-005",9),
    ("Kiểm tra khoảng từ 1 đến 100 thế nào?","03-019",8),
    ("Khi nào nên dùng while thay vì for?","03-020",7),
])
def test_verified_code_and_page(question,key,page):
    entries=load_knowledge_bank()["entries"]
    entry=match_knowledge_entry(question,entries)
    assert entry and entry["id"].endswith(key)
    assert entry["source"]["pdf_pages"][0]==page
    code=entry["example"]["text"].splitlines()[1:-1]
    if key=="06-005":
        assert code==["builder.Services.AddScoped<IRepo, Repo>();"]
    else:
        ast.parse("\n".join(code))
    if key=="03-019":
        assert "đính chính" in entry["explanation"]
        assert "1 <= n <= 100" in entry["explanation"]
        assert [1 <= n <= 100 for n in (0,1,80,100,200)]==[False,True,True,True,False]


@pytest.mark.parametrize("question", [
    "append làm gì?", "append có thêm nhiều phần tử không?",
    "Tại sao append([2,3]) lại tạo list lồng?", "append khác extend ở điểm nào?",
    "Vì sao append() thêm cả danh sách con mà không tách từng phần tử?",
])
def test_append_semantics(question):
    result=match_knowledge_entry(question,load_knowledge_bank()["entries"])
    assert result["id"].endswith("02-024")
    assert "từng phần tử" in result["explanation"]


@pytest.mark.parametrize("question",["append() khác pop() thế nào?", "append trong pandas là gì?",
    "Độ phức tạp của append?", "CQRS và append có gì khác nhau?", "Quiz câu 4 chọn gì?"])
def test_no_speculative_curated_match(question):
    assert match_knowledge_entry(question,load_knowledge_bank()["entries"]) is None


def test_followups_are_pinned_to_current_document_and_version():
    from knowledge_first_tutor import followup_entry
    item=next(x for x in load_knowledge_bank()["entries"] if x["id"].endswith("02-024"))
    source=dict(document_id="doc",document_version_id="v1",source_sha256=item["source"]["sha256"])
    item["authorized_source"]=source
    previous=dict(knowledge_id=item["id"],sources=[source])
    assert followup_entry(previous,[item],"Cho em ví dụ?")==item
    for prop in source:
        assert followup_entry(dict(previous,sources=[{**source,prop:"different"}]),[item],"Cho em ví dụ?") is None
    assert not followup_entry(previous,[item],"Cho em ví dụ về HTTP?")


def test_scope_limited_shortcut_filters_and_revocation():
    from curated_knowledge_bank import activity_bank
    from curated_question_bank import load_curated_question_bank
    from curated_flashcard_bank import load_curated_flashcard_bank
    item=next(x for x in load_knowledge_bank()["entries"] if x["id"].endswith("02-024"))
    cards=load_curated_flashcard_bank()
    source=next(x["source_binding"] for x in cards["flashcards"] if x["id"].endswith("02-004"))
    active=dict(source,status="ACTIVE",artifact_sha256=source["publication_artifact_sha256"])
    for kind,bank in [("questions",load_curated_question_bank()),("flashcards",cards)]:
        def selected(doc,course="INT1339",topic=item["title"]):
            return activity_bank(bank,kind,course,[doc],source["document_id"],topic,item["id"])[kind]
        assert len(selected(active))==2
        assert not selected(active,course="INT2001")
        assert not selected(active,topic="Functions")
        assert not selected(dict(active,status="RETIRED"))
        assert not selected(dict(active,document_version_id="changed"))
