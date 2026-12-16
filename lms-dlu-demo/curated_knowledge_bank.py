"""Curated, source-bound learning explanations (no retrieval or generation)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_knowledge_bank(path: Path | None = None) -> dict[str, Any]:
    source = path or Path(__file__).resolve().parents[1] / "DeepTutor_Knowledge_Bank_v1" / "knowledge_bank.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0" or data.get("bank_id") != "deeptutor_knowledge_v1":
        raise ValueError("knowledge_bank_invalid")
    documents, entries = data.get("documents"), data.get("entries")
    if not isinstance(documents, list) or not isinstance(entries, list) or not entries:
        raise ValueError("knowledge_bank_invalid")
    docmap = {item.get("id"): item for item in documents if isinstance(item, dict)}
    if len(docmap) != len(documents) or len({item.get("id") for item in entries}) != len(entries):
        raise ValueError("knowledge_bank_invalid")
    for item in entries:
        doc = docmap.get(item.get("document_id"))
        pages = (item.get("source") or {}).get("pdf_pages")
        intents = item.get("supported_intents", ["explanation"])
        keywords = item.get("keywords_vi", [])
        aliases = item.get("question_aliases_vi", [])
        if (not doc or item.get("course_code") != doc.get("course_code")
                or (item.get("source") or {}).get("sha256") != doc.get("sha256")
                or not isinstance(pages, list) or not pages
                or any(type(page) is not int or page < 1 or page > doc.get("page_count", 0) for page in pages)
                or not isinstance(intents, list) or not set(intents) <= {"explanation", "example", "comparison", "steps", "reason"}
                or not isinstance(keywords, list) or any(not isinstance(value, str) or not value.strip() for value in keywords)
                or not isinstance(aliases, list) or any(not isinstance(value, str) or not value.strip() for value in aliases)):
            raise ValueError("knowledge_bank_invalid")
    quiz_path = Path(__file__).with_name("curated_question_bank_v1.json")
    flashcard_path = Path(__file__).with_name("curated_flashcard_bank_v1.json")
    quiz_ids = {item.get("id") for item in json.loads(quiz_path.read_text(encoding="utf-8")).get("questions", [])}
    flashcard_ids = {item.get("id") for item in json.loads(flashcard_path.read_text(encoding="utf-8")).get("flashcards", [])}
    for item in entries:
        if (not set(item.get("related_quiz_ids", [])) <= quiz_ids
                or not set(item.get("related_flashcard_ids", [])) <= flashcard_ids):
            raise ValueError("knowledge_bank_invalid_links")
    return data


def select_knowledge_entries(bank: dict[str, Any], course_id: str, active_documents: list[dict],
                             document_id: str | None = None) -> list[dict]:
    """Return only entries whose course and SHA match a current ACTIVE publication."""
    docs = {doc.get("id"): doc for doc in bank.get("documents", [])}
    active = [doc for doc in active_documents if doc.get("status") == "ACTIVE"
              and doc.get("document_id") and doc.get("document_version_id") and doc.get("source_sha256")
              and doc.get("course_id",course_id)==course_id]
    found = []
    for entry in bank.get("entries", []):
        authored = docs.get(entry.get("document_id"), {})
        if entry.get("course_code") != course_id or authored.get("course_code") != course_id:
            continue
        if document_id and not any(doc.get("document_id") == document_id for doc in active):
            continue
        matches = [doc for doc in active if doc.get("source_sha256") == authored.get("sha256")
                   and (not document_id or doc.get("document_id") == document_id)]
        if len(matches) != 1 or (entry.get("source") or {}).get("sha256") != matches[0].get("source_sha256"):
            continue
        result = dict(entry)
        result["authorized_source"] = {"document_id": matches[0]["document_id"],
            "document_version_id": matches[0].get("document_version_id"),
            "title": authored.get("display_name"), "pdf_pages": entry["source"]["pdf_pages"]}
        found.append(result)
    return sorted(found, key=lambda item: item["id"])


def related_active_items(entry: dict[str, Any], course_id: str, active_documents: list[dict]) -> dict[str, list[str]]:
    """Resolve bank references through the existing ACTIVE-only selectors."""
    from curated_flashcard_bank import eligible_curated_flashcards, load_curated_flashcard_bank
    from curated_question_bank import load_curated_question_bank, select_curated_questions

    document_id = entry["authorized_source"]["document_id"]
    questions = load_curated_question_bank()
    cards = load_curated_flashcard_bank()
    # Different authored labels are allowed only for explicitly mapped IDs.
    valid_quiz = {item["id"] for topic in {entry["topic"], *entry.get("quiz_topics", {}).values()}
                  for item in select_curated_questions(questions, course_id, active_documents,
                                                        topic, "mixed", 100, document_id)
                  if item["topic"] == entry.get("quiz_topics", {}).get(item["id"], entry["topic"])}
    valid_cards = {item["id"] for topic in {entry["topic"], *entry.get("flashcard_topics", {}).values()}
                   for item in eligible_curated_flashcards(cards, course_id, active_documents,
                                                           topic, "mixed", document_id)
                   if item["topic"] == entry.get("flashcard_topics", {}).get(item["id"], entry["topic"])}
    return {"quiz_ids": [item for item in entry.get("related_quiz_ids", []) if item in valid_quiz],
            "flashcard_ids": [item for item in entry.get("related_flashcard_ids", []) if item in valid_cards]}


def activity_bank(bank, kind, course, active, document_id, topic, knowledge_id):
    """Narrow an Agent shortcut to current, explicitly related practice items."""
    if not knowledge_id:
        return bank
    entries = select_knowledge_entries(load_knowledge_bank(), course, active, document_id)
    entry = next((x for x in entries if x["id"] == knowledge_id and x["title"] == topic), None)
    ids = set()
    if document_id and entry:
        links = related_active_items(entry, course, active)
        ids.update(links["quiz_ids" if kind == "questions" else "flashcard_ids"])
    return {kind: [item for item in bank[kind] if item["id"] in ids]}
