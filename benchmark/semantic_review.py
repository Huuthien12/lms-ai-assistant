"""Offline validation and aggregation helpers for locked semantic reviews."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path


RUBRIC_VERSION = "semantic-review-v1"
QUALITY_FIELDS = ("correctness", "relevance", "clarity", "completeness")
REVIEWERS = {"AI_CODEX", "AI_CHATGPT"}
STATES = {"COMPLETE", "PENDING", "UNVERIFIABLE"}


class ReviewValidationError(ValueError):
    pass


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_manifest(path: Path) -> dict:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest.get("record_hashes"), dict) or not isinstance(manifest.get("blind_ids"), list):
        raise ReviewValidationError("Manifest lacks locked blind IDs or record hashes")
    return manifest


def _pending_value(value: object) -> bool:
    return value is None or value == ""


def validate_rows(rows: list[dict], manifest: dict, reviewer: str) -> str:
    if reviewer not in REVIEWERS:
        raise ReviewValidationError("reviewer must be AI_CODEX or AI_CHATGPT")
    wanted = set(manifest["blind_ids"])
    ids = [row.get("blind_id") for row in rows]
    if len(rows) != len(wanted) or set(ids) != wanted or len(ids) != len(set(ids)):
        raise ReviewValidationError("Blind IDs must match the locked packet exactly")
    states = []
    for row in rows:
        blind_id = row["blind_id"]
        if row.get("input_record_sha256") != manifest["record_hashes"].get(blind_id):
            raise ReviewValidationError(f"{blind_id}: input_record_sha256 mismatch")
        if row.get("rubric_version") != RUBRIC_VERSION:
            raise ReviewValidationError(f"{blind_id}: unsupported rubric_version")
        if row.get("reviewer_identity") != reviewer:
            raise ReviewValidationError(f"{blind_id}: reviewer_identity mismatch")
        if not isinstance(row.get("review_method"), str) or not row["review_method"].strip():
            raise ReviewValidationError(f"{blind_id}: review_method is required")
        state = row.get("review_status")
        if state not in STATES:
            raise ReviewValidationError(f"{blind_id}: invalid review_status")
        states.append(state)
        if state != "COMPLETE":
            if any(not _pending_value(row.get(field)) for field in (*QUALITY_FIELDS, "total_8")):
                raise ReviewValidationError(f"{blind_id}: {state} may not contain quality scores")
            continue
        scores = []
        for field in QUALITY_FIELDS:
            value = row.get(field)
            if type(value) is not int or not 0 <= value <= 2:
                raise ReviewValidationError(f"{blind_id}: invalid {field}")
            rationale = (row.get("rationale_by_criterion") or {}).get(field)
            if not isinstance(rationale, str) or not rationale.strip():
                raise ReviewValidationError(f"{blind_id}: rationale missing for {field}")
            scores.append(value)
        if row.get("total_8") != sum(scores):
            raise ReviewValidationError(f"{blind_id}: total_8 mismatch")
        for field in ("reference_answer_coverage", "identified_factual_errors", "refusal_classification", "evidence_verification_status"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ReviewValidationError(f"{blind_id}: {field} is required for COMPLETE")
    return "COMPLETE" if set(states) == {"COMPLETE"} else "PENDING"


def weighted_kappa(left: list[int], right: list[int]) -> float | None:
    """Quadratic weighted Cohen's kappa for the 0..2 ordinal rubric."""
    if len(left) < 2:
        return None
    n = len(left)
    observed = sum(1 - ((a - b) ** 2) / 4 for a, b in zip(left, right)) / n
    counts_a, counts_b = Counter(left), Counter(right)
    expected = sum((counts_a[a] / n) * (counts_b[b] / n) * (1 - ((a - b) ** 2) / 4)
                   for a in range(3) for b in range(3))
    return None if expected == 1 else (observed - expected) / (1 - expected)
