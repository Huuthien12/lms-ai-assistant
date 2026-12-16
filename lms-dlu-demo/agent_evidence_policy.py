"""Pilot topic catalog and assessment decisions for the personalized profile."""
from hashlib import sha256
import json
import re
import unicodedata
from pathlib import Path


def label_key(label):
    text = unicodedata.normalize("NFKD", label.casefold().replace("đ", "d"))
    return " ".join("".join(char for char in text if not unicodedata.combining(char)).split())


# IDs belong to this course. Parent topics are navigation groups and do not
# inherit a child's score. Aliases are explicit, never inferred from overlap.
PYTHON_TOPICS = {
    "functions": ("Hàm trong Python", None, ("Hàm", "Functions")),
    "recursion": ("Đệ quy", "functions", ("Recursion",)),
    "factorial-recursion": ("Giai thừa đệ quy", "recursion", ("giai thừa bằng đệ quy",)),
    "recursion-base-case": ("Điều kiện dừng đệ quy", "recursion", ("Đệ quy và điều kiện dừng",)),
    "data-structures": ("Cấu trúc dữ liệu Python", None, ("Kiểu dữ liệu Python",)),
    "list": ("Danh sách List trong Python", "data-structures", ("List", "List trong Python")),
    "list-append": ("Phương thức append của list", "list", ("append", "List append", "Phương thức append của list trong Python")),
    "list-reverse": ("Phương thức reverse của list", "list", ("Danh sách Python và phương thức reverse",)),
    "string": ("Chuỗi (String)", "data-structures", ("String",)),
    "tuple": ("Tuple", "data-structures", ()),
    "dictionary": ("Dictionary", "data-structures", ()),
    "set": ("Set", "data-structures", ()),
    "control-flow": ("Cấu trúc điều khiển", None, ("Cấu trúc rẽ nhánh và cấu trúc lặp",)),
    "loops": ("Vòng lặp và điều khiển", "control-flow", ("Vòng lặp",)),
    "while": ("Vòng lặp while", "loops", ("while",)),
    "while-else": ("Vòng lặp while/else", "while", ("while else", "while/else")),
    "for": ("Vòng lặp for", "loops", ("for",)),
    "break": ("Lệnh break", "loops", ("break",)),
    "continue": ("Lệnh continue", "loops", ("continue",)),
}
ALIASES = {label_key(label): identifier for identifier, (title, _, aliases) in PYTHON_TOPICS.items()
           for label in (title, *aliases)}


def course_catalog(course_id):
    return PYTHON_TOPICS if course_id == "INT1339" else {}


def resolve_topic(course_id, label):
    key = label_key(label)
    if re.fullmatch(r"(?:chuong|chapter)\s*\d+", key) or re.search(r"\.(pdf|docx?|pptx?)$", key):
        return None
    if key in {"kien thuc tong hop", "hoc lieu da chon"} or key.isdecimal() or key.startswith("moodle:"):
        return None
    if course_id == "INT1339" and key in ALIASES:
        identifier = ALIASES[key]
        title, parent, _ = PYTHON_TOPICS[identifier]
        return identifier, title, parent
    return "local-" + sha256(key.encode()).hexdigest()[:16], label, None


def approved_items_for_topic(course_id, label, difficulty=None, document_id=None):
    """Return only exact operator-approved question/page bindings in this course."""
    if not isinstance(label,str) or not label.strip():
        return []
    topic=resolve_topic(course_id,label)
    if course_id!="INT1339" or not topic or topic[0] not in course_catalog(course_id):
        return []
    return [item for item in REVIEWED_ITEMS.values()
            if item.get("topic_id")==topic[0]
            and (difficulty is None or item.get("difficulty")==difficulty)
            and (document_id is None or item.get("active_document_id")==document_id)
            and item.get("source_evidence_kind")=="operator_approved_pdf_page"
            and item.get("active_source_id") and item.get("active_source_content_hash")]


def approved_items_for_scope(course_id, difficulty=None, document_ids=()):
    """Return only approved items whose exact source documents are currently in scope."""
    if course_id!="INT1339": return []
    active=set(document_ids)
    return [item for item in REVIEWED_ITEMS.values()
            if item.get("topic_id") in course_catalog(course_id)
            and (difficulty is None or item.get("difficulty")==difficulty)
            and item.get("active_document_id") in active
            and item.get("source_evidence_kind")=="operator_approved_pdf_page"
            and item.get("active_source_id") and item.get("active_source_content_hash")]


FACTORIAL_ITEM = "11451c5773895e44a09814d19fa161ff22a03b78457e5c1ba7716df69ae1d497"
REJECTED_PYTHON_ITEMS = {
    "b3e1add070d96570c4db1f0686cd7c4e6300ea56755ddae54e778e98c10a7d89": "source_location",
    "9f23ae4194ab022b4b0b0b5d41a518f2da763d4eecfef1de0acffa5612caafda": "incomplete_stem",
    "4612021f0d1819b62b97fc9f1ae75ba7fd907e8e8f192bce8ef80b5dfc75c264": "answer_in_stem",
}


def _approved_bank():
    """Load the operator-approved prototype items and their immutable fingerprints."""
    try:
        bank = json.loads(Path(__file__).with_name("int1339_reviewed_question_bank.json").read_text(encoding="utf-8"))
        approval = bank.get("approval", {})
        items = bank.get("items", [])
        if (bank.get("course_id") != "INT1339" or approval.get("status") != "approved"
                or approval.get("reviewer") != "Luong Huu Thien"
                or approval.get("date") != "2026-12-13"
                or "isolated INT1339 prototype assessment only" not in approval.get("scope", "")
                or len(items) != 17):
            return {}
        return {item["question_id"]: item for item in items
                if isinstance(item, dict) and isinstance(item.get("question_id"), str)}
    except (OSError, ValueError, TypeError, KeyError):
        return {}


REVIEWED_ITEMS = _approved_bank()


def assess_question(course_id, quiz_topic, question, sources):
    """A source binding and model agreement alone confer no assessment credit."""
    stem = question.get("question")
    options = question.get("options") or []
    key = question.get("correct_option_id")
    texts = [item.get("text") for item in options if isinstance(item, dict)]
    answers = [item.get("text") for item in options if isinstance(item, dict) and item.get("id")==key]
    case_conversion = isinstance(stem, str) and bool(re.search(
        r"\b(?:upper|lower|casefold)\s*\(\s*\)", stem, re.IGNORECASE))
    if (not isinstance(stem, str) or not stem.strip() or len(texts)<2 or len(answers)!=1
            or any(not isinstance(text,str) or not text.strip() for text in texts)
            ):
        return "invalid", "invalid_question_record", None
    duplicate_options = (len({label_key(text) for text in texts}) != len(texts)
                         and not (case_conversion and len({" ".join(text.split()) for text in texts}) == len(texts)))
    if duplicate_options:
        return "invalid", "invalid_question_record", None
    digest = sha256(json.dumps([stem,sorted(texts),answers[0]],ensure_ascii=False,
                              separators=(",",":")).encode()).hexdigest()
    if course_id == "INT1339":
        if digest in REJECTED_PYTHON_ITEMS:
            return "invalid", REJECTED_PYTHON_ITEMS[digest], digest
        if question.get("assessment_use") == "practice":
            return "unverified", "generated_practice", digest
        topic = resolve_topic(course_id,quiz_topic)
        reviewed = REVIEWED_ITEMS.get(question.get("question_id"))
        if reviewed is not None:
            if digest != reviewed.get("fingerprint") or not topic or topic[0] != reviewed.get("topic_id"):
                return "invalid", "reviewed_question_binding_mismatch", digest
            if any(source.get("provenance_status") != "verified"
                   or not all(source.get(key) for key in ("document_id", "version", "content_hash"))
                   for source in sources):
                return "unverified", "reviewed_item_missing_current_source", digest
            if not any(
                source.get("document_id") == reviewed.get("active_document_id")
                and source.get("version") == reviewed.get("active_source_version")
                and source.get("content_hash") == reviewed.get("active_source_content_hash")
                and source.get("page") == reviewed.get("page")
                and source.get("source_id") == reviewed.get("active_source_id")
                for source in sources
            ):
                return "unverified", "reviewed_item_source_not_current", digest
            return "reliable", "operator_approved_source_bound_item", digest
        if (digest == FACTORIAL_ITEM and topic and topic[0] == "factorial-recursion"
                and any(source.get("provenance_status")=="verified"
                        and source.get("content_hash")=="a4f5c7a8ae16ec9902284920bff60246a36043a191e035cbb4c58ddfa7444489"
                        for source in sources)):
            return "reliable", "source_and_item_reviewed", digest
    return "unverified", "no_independent_item_review", digest
