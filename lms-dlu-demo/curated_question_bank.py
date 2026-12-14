"""Source-bound, practice-only selection for the curated v1 question bank."""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path


_DIFFICULTY = {"basic": "easy", "intermediate": "medium", "advanced": "hard"}
_MIXED_ORDER = ("basic", "intermediate", "advanced")


def _topic_key(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    return " ".join("".join(ch for ch in text if not unicodedata.combining(ch)).split())


def load_curated_question_bank(path: Path | None = None) -> dict:
    source = path or Path(__file__).with_name("curated_question_bank_v1.json")
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != "curated-practice/v1":
        raise ValueError("curated_question_bank_invalid")
    return data


def select_curated_questions(bank: dict, course_id: str, active_documents: list[dict],
                             topic: str | None, difficulty: str, count: int,
                             document_id: str | None = None) -> list[dict]:
    """Intersect requests with exact ACTIVE publication bindings and select without replacement."""
    active = {}
    for document in active_documents:
        if document.get("status") == "ACTIVE" and document.get("document_id"):
            active[document["document_id"]] = document
    requested_topic = _topic_key(topic) if topic else None
    candidates = []
    for question in bank.get("questions", []):
        binding = question.get("source_binding") or {}
        publication = active.get(binding.get("document_id"))
        if (question.get("course_code") != course_id or publication is None
                or (document_id is not None and binding.get("document_id") != document_id)
                or publication.get("document_version_id") != binding.get("document_version_id")
                or publication.get("source_sha256") != binding.get("source_sha256")
                or binding.get("publication_status") != "ACTIVE"
                or not binding.get("indexed_source_ids")
                or question.get("assessment_eligible") is not False
                or question.get("review_status") != "pending_instructor_review"):
            continue
        if requested_topic is not None and _topic_key(question.get("topic", "")) != requested_topic:
            continue
        item_difficulty = question.get("difficulty")
        if difficulty != "mixed" and _DIFFICULTY.get(item_difficulty) != difficulty:
            continue
        candidates.append(question)
    candidates.sort(key=lambda item: item["id"])
    if difficulty != "mixed":
        return candidates[:count]

    by_level = {level: [item for item in candidates if item.get("difficulty") == level]
                for level in _MIXED_ORDER}
    selected = []
    while len(selected) < count and any(by_level.values()):
        for level in _MIXED_ORDER:
            if by_level[level] and len(selected) < count:
                selected.append(by_level[level].pop(0))
    return selected
