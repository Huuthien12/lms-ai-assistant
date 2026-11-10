#!/usr/bin/env python3
"""Offline validation for the 30-question benchmark preparation set.

This script reads only local JSON/JSONL files and never initializes a provider,
retriever, Moodle client, or database connection.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
BENCHMARK = ROOT / "benchmark"
DATASET = BENCHMARK / "questions-30-v2.jsonl"
LEDGER = ROOT / ".deeptutor-runtime" / "moodle-ingestion-ledger-v2.json"
HISTORICAL_HASHES = BENCHMARK / "historical-artifacts.sha256"
QUESTIONS_10 = BENCHMARK / "questions-10.jsonl"

COURSES = {"INT1339", "INT2001"}
QUESTION_TYPES = {"recognition", "explanation", "application", "insufficient_evidence"}
DIFFICULTIES = {"easy", "medium", "hard"}
STATUSES = {"VERIFIED_ACTIVE", "NEEDS_MANUAL_REVIEW"}
FORBIDDEN_PROMPT_KEYS = {"prompt", "model_prompt", "rag_prompt", "no_rag_prompt"}
SENSITIVE_KEY_PARTS = {"api_key", "token", "password", "secret"}


def fail(message: str) -> None:
    raise ValueError(message)


def load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open(encoding="utf-8-sig") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                fail(f"{path.name}:{line_no}: invalid JSON ({error.msg})")
            if not isinstance(row, dict):
                fail(f"{path.name}:{line_no}: record must be an object")
            rows.append(row)
    return rows


def active_sources() -> set[tuple[str, str, str, str]]:
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    records = ledger.get("records")
    if not isinstance(records, dict):
        fail("ledger records are unavailable")
    sources = set()
    for record in records.values():
        if not isinstance(record, dict) or record.get("lifecycle") != "ACTIVE":
            continue
        values = tuple(record.get(name) for name in (
            "course_id", "document_id", "document_version_id", "provider_publication_ref"
        ))
        if all(isinstance(value, str) and value for value in values):
            sources.add(values)  # type: ignore[arg-type]
    return sources


def ensure_safe_keys(value: object, path: str = "record") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                fail(f"{path}: object key must be a string")
            lowered = key.lower()
            if key in FORBIDDEN_PROMPT_KEYS or any(part in lowered for part in SENSITIVE_KEY_PARTS):
                fail(f"{path}: forbidden prompt or sensitive field {key}")
            ensure_safe_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            ensure_safe_keys(child, f"{path}[{index}]")


def check_historical_hashes() -> int:
    checked = 0
    for line_no, line in enumerate(HISTORICAL_HASHES.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            expected, relative = line.split(maxsplit=1)
        except ValueError:
            fail(f"historical-artifacts.sha256:{line_no}: invalid manifest row")
        path = ROOT / relative
        if not path.is_file():
            fail(f"historical artifact missing: {relative}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            fail(f"historical artifact changed: {relative}")
        checked += 1
    return checked


def validate_row(row: dict, old_question_ids: set[str], active: set[tuple[str, str, str, str]]) -> None:
    question_id = row.get("question_id")
    course_id = row.get("course_id")
    if not isinstance(question_id, str) or not question_id.strip():
        fail("question_id must be a non-empty string")
    if course_id not in COURSES:
        fail(f"{question_id}: unsupported course_id")
    for field in ("chapter", "question", "reference_answer", "verification_note"):
        if not isinstance(row.get(field), str) or not row[field].strip():
            fail(f"{question_id}: {field} must be a non-empty string")
    if row.get("schema_version") != "benchmark-question/v2":
        fail(f"{question_id}: unexpected schema_version")
    if row.get("question_type") not in QUESTION_TYPES:
        fail(f"{question_id}: invalid question_type")
    if row.get("difficulty") not in DIFFICULTIES:
        fail(f"{question_id}: invalid difficulty")
    if row.get("reference_answer_status") not in STATUSES:
        fail(f"{question_id}: invalid reference_answer_status")
    overlap = row.get("overlap_with_questions_10")
    if overlap is not None and overlap not in old_question_ids:
        fail(f"{question_id}: overlap reference is not in questions-10.jsonl")
    ensure_safe_keys(row, question_id)
    sources = row.get("reference_sources")
    if not isinstance(sources, list) or not sources:
        fail(f"{question_id}: reference_sources must be a non-empty list")
    for source in sources:
        if not isinstance(source, dict):
            fail(f"{question_id}: invalid reference source")
        identity = (course_id, source.get("document_id"), source.get("document_version_id"), source.get("publication_ref"))
        if identity not in active:
            fail(f"{question_id}: source is not an ACTIVE publication for {course_id}")
        if not isinstance(source.get("evidence_anchor"), str) or not source["evidence_anchor"].strip():
            fail(f"{question_id}: evidence_anchor is required")
        if not isinstance(source.get("evidence_excerpt"), str) or not source["evidence_excerpt"].strip():
            fail(f"{question_id}: evidence_excerpt is required")


def main() -> int:
    historical_count = check_historical_hashes()
    rows = load_jsonl(DATASET)
    if len(rows) != 30:
        fail(f"expected 30 questions, found {len(rows)}")
    identifiers = [row.get("question_id") for row in rows]
    if len(identifiers) != len(set(identifiers)):
        fail("duplicate question_id")
    old_question_ids = {row["question_id"] for row in load_jsonl(QUESTIONS_10)}
    active = active_sources()
    if not active:
        fail("no ACTIVE publication metadata available")
    for row in rows:
        validate_row(row, old_question_ids, active)
    courses = Counter(row["course_id"] for row in rows)
    if courses != Counter({"INT1339": 15, "INT2001": 15}):
        fail(f"unexpected course distribution: {dict(courses)}")
    statuses = Counter(row["reference_answer_status"] for row in rows)
    types = Counter(row["question_type"] for row in rows)
    if not all(types[name] for name in QUESTION_TYPES):
        fail("all question types must be represented")
    print(json.dumps({
        "dataset": str(DATASET.relative_to(ROOT)),
        "questions": len(rows),
        "courses": dict(sorted(courses.items())),
        "reference_answer_status": dict(sorted(statuses.items())),
        "question_types": dict(sorted(types.items())),
        "historical_artifacts_verified": historical_count,
        "active_publication_sources_seen": len(active),
        "providers_called": 0,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
