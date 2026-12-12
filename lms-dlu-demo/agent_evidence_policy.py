"""Pilot topic catalog and assessment decisions for the personalized profile."""
from hashlib import sha256
import json
import re
import unicodedata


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
    "list-append": ("Phương thức append của list", "list", ("append", "Phương thức append của list trong Python")),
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


FACTORIAL_ITEM = "11451c5773895e44a09814d19fa161ff22a03b78457e5c1ba7716df69ae1d497"
REJECTED_PYTHON_ITEMS = {
    "b3e1add070d96570c4db1f0686cd7c4e6300ea56755ddae54e778e98c10a7d89": "source_location",
    "9f23ae4194ab022b4b0b0b5d41a518f2da763d4eecfef1de0acffa5612caafda": "incomplete_stem",
    "4612021f0d1819b62b97fc9f1ae75ba7fd907e8e8f192bce8ef80b5dfc75c264": "answer_in_stem",
}


def assess_question(course_id, quiz_topic, question, sources):
    """A source binding and model agreement alone confer no assessment credit."""
    stem = question.get("question")
    options = question.get("options") or []
    key = question.get("correct_option_id")
    texts = [item.get("text") for item in options if isinstance(item, dict)]
    answers = [item.get("text") for item in options if isinstance(item, dict) and item.get("id")==key]
    if (not isinstance(stem, str) or not stem.strip() or len(texts)<2 or len(answers)!=1
            or any(not isinstance(text,str) or not text.strip() for text in texts)
            or len({label_key(text) for text in texts})!=len(texts)):
        return "invalid", "invalid_question_record", None
    digest = sha256(json.dumps([stem,sorted(texts),answers[0]],ensure_ascii=False,
                              separators=(",",":")).encode()).hexdigest()
    if course_id == "INT1339":
        if digest in REJECTED_PYTHON_ITEMS:
            return "invalid", REJECTED_PYTHON_ITEMS[digest], digest
        topic = resolve_topic(course_id,quiz_topic)
        if (digest == FACTORIAL_ITEM and topic and topic[0] == "factorial-recursion"
                and any(source.get("provenance_status")=="verified"
                        and source.get("content_hash")=="a4f5c7a8ae16ec9902284920bff60246a36043a191e035cbb4c58ddfa7444489"
                        for source in sources)):
            return "reliable", "source_and_item_reviewed", digest
    return "unverified", "no_independent_item_review", digest
