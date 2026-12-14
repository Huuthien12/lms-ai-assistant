"""Verified, practice-only selection from Curated Flashcard Bank V1."""
from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path
from typing import Any


_DIFFICULTY = {"basic": "easy", "intermediate": "medium", "advanced": "hard"}
_MIXED_ORDER = ("basic", "intermediate", "advanced")
_REVIEW_PRIORITY = {"AGAIN": 0, "HARD": 1, None: 2, "GOOD": 3, "EASY": 4}


def _topic_key(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    return " ".join("".join(ch for ch in text if not unicodedata.combining(ch)).split())


def load_curated_flashcard_bank(manifest_path: Path | None = None) -> dict[str, Any]:
    source = manifest_path or Path(__file__).with_name("curated_flashcard_bank_v1.json")
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != "flashcard-practice/v1":
        raise ValueError("curated_flashcard_bank_invalid")
    root = Path(__file__).resolve().parents[1]
    author_path = root / "DeepTutor_Flashcard_Bank_v1" / "flashcard_bank.json"
    if hashlib.sha256(author_path.read_bytes()).hexdigest() != data.get("input_sha256"):
        raise ValueError("curated_flashcard_bank_stale")
    cards = data.get("flashcards")
    if not isinstance(cards, list) or not cards:
        raise ValueError("curated_flashcard_bank_invalid")
    if len({item.get("id") for item in cards if isinstance(item, dict)}) != len(cards):
        raise ValueError("curated_flashcard_bank_invalid")
    return data


def eligible_curated_flashcards(bank: dict[str, Any], course_id: str, active_documents: list[dict],
                                 topic: str | None = None, difficulty: str = "mixed",
                                 document_id: str | None = None) -> list[dict[str, Any]]:
    """Filter by authenticated course, exact current publication and explicit request filters."""
    if difficulty not in {"easy", "medium", "hard", "mixed"}:
        raise ValueError("invalid_flashcard_difficulty")
    active = {item["document_id"]: item for item in active_documents
              if item.get("status") == "ACTIVE" and item.get("document_id")}
    requested_topic = _topic_key(topic) if topic else None
    result = []
    for card in bank.get("flashcards", []):
        binding = card.get("source_binding") or {}
        publication = active.get(binding.get("document_id"))
        if (card.get("course_code") != course_id or publication is None
                or (document_id is not None and binding.get("document_id") != document_id)
                or publication.get("document_version_id") != binding.get("document_version_id")
                or publication.get("source_sha256") != binding.get("source_sha256")
                or binding.get("publication_artifact_sha256") != publication.get("artifact_sha256")
                or card.get("assessment_eligible") is not False
                or card.get("review_status") != "pending_instructor_review"
                or card.get("selection_status") != "practice_pending_instructor_review"):
            continue
        if requested_topic is not None and _topic_key(card.get("topic", "")) != requested_topic:
            continue
        if difficulty != "mixed" and _DIFFICULTY.get(card.get("difficulty")) != difficulty:
            continue
        result.append(card)
    return result


def _review_key(card: dict[str, Any], review_states: dict[str, dict[str, Any]]) -> tuple:
    state = review_states.get(card["id"], {})
    rating = state.get("rating")
    return (_REVIEW_PRIORITY.get(rating, 2), state.get("reviewed_at") or "", card["id"])


def _round_robin_topics(cards: list[dict[str, Any]], review_states: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    if not cards:
        return []
    first=min(cards,key=lambda item:_review_key(item,review_states))
    groups: dict[str, list[dict[str, Any]]] = {}
    for card in cards:
        if card["id"]==first["id"]:
            continue
        groups.setdefault(_topic_key(card.get("topic", "")), []).append(card)
    queues = {topic: sorted(items, key=lambda item: _review_key(item, review_states))
              for topic, items in groups.items()}
    ordered = []
    while any(queues.values()):
        for topic in sorted(queues):
            if queues[topic]:
                ordered.append(queues[topic].pop(0))
    return [first,*ordered]


def select_curated_flashcards(bank: dict[str, Any], course_id: str, active_documents: list[dict],
                               topic: str | None, difficulty: str, count: int,
                               document_id: str | None = None,
                               review_states: dict[str, dict[str, Any]] | None = None) -> tuple[list[dict[str, Any]], int]:
    if type(count) is not int or not 1 <= count <= 20:
        raise ValueError("invalid_flashcard_count")
    review_states = review_states or {}
    candidates = eligible_curated_flashcards(bank, course_id, active_documents, topic, difficulty, document_id)
    if difficulty != "mixed":
        candidates = _round_robin_topics(candidates, review_states)
    else:
        levels = {level: _round_robin_topics(
            [card for card in candidates if card.get("difficulty") == level], review_states)
            for level in _MIXED_ORDER}
        candidates = []
        while any(levels.values()):
            for level in _MIXED_ORDER:
                if levels[level]:
                    candidates.append(levels[level].pop(0))
    available = len(candidates)
    return candidates[:count], available


def scoped_flashcard_id(owner_ref: str, course_id: str, curated_card_id: str) -> str:
    identity = "\0".join((owner_ref, course_id, curated_card_id)).encode("utf-8")
    return "FCV1-" + hashlib.sha256(identity).hexdigest()[:48]
