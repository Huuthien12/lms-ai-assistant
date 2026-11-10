"""Offline-only preparation for blinded AI-assisted evaluation."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.services.ai.ablation_prompt_strictness import create_private_run_directory, create_private_subdirectory


QUESTIONS = {f"int1339-v2-0{i}" for i in range(1, 5)} | {f"int2001-v2-0{i}" for i in range(1, 5)}
RUBRIC = "semantic-review-v1"


def write_jsonl(path: Path, rows: list[dict]) -> str:
    body = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    path.write_text(body, encoding="utf-8", newline="\n")
    return sha256(body.encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, default=Path("benchmark/runs-v2/official-verified-28-r1"))
    parser.add_argument("--private-root", type=Path, default=Path("private-evaluation"))
    args = parser.parse_args()
    if args.private_root.exists():
        raise FileExistsError("private-evaluation already exists")
    rows = []
    references = {}
    for line in Path("benchmark/questions-30-v2.jsonl").read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            item = json.loads(line)
            references[item["question_id"]] = item["reference_answer"]
    for path in args.run_root.rglob("*.jsonl"):
        if path.name.endswith(".groups.jsonl"):
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                if item.get("question_id") in QUESTIONS and item.get("condition") in {"rag", "no-rag"} and item.get("status") == "success":
                    rows.append(item)
    if len(rows) != 69 or len({(r["question_id"], r["condition"], r["provider"], r["model"]) for r in rows}) != 69:
        raise ValueError("Expected exactly 69 unique successful responses")
    account, sid = create_private_run_directory(args.private_root)
    a_dir, b_dir = args.private_root / "evaluator-a", args.private_root / "evaluator-b"
    create_private_subdirectory(a_dir, account, sid); create_private_subdirectory(b_dir, account, sid)
    indexed = sorted(rows, key=lambda r: sha256((r["question_id"] + r["condition"] + r["provider"] + r["model"]).encode()).hexdigest())
    blind, key = [], []
    for n, row in enumerate(indexed, 1):
        blind_id = f"B{n:03d}"
        blind.append({"blind_id": blind_id, "question_text": row["question"],
                      "reference_answer": references[row["question_id"]],
                      "raw_response": row["raw_response"], "rubric_version": RUBRIC,
                      "selected_evidence": None, "evidence_verification_status": "UNVERIFIABLE"})
        key.append({"blind_id": blind_id, "question_id": row["question_id"], "condition": row["condition"],
                    "provider": row["provider"], "model": row["model"], "run_id": row["run_id"]})
    packet_dir = b_dir / "chatgpt-blind-packet"; create_private_subdirectory(packet_dir, account, sid)
    parts = [blind[index:index + 12] for index in range(0, len(blind), 12)]
    part_hashes = [write_jsonl(packet_dir / f"part-{index + 1:02d}.jsonl", part) for index, part in enumerate(parts)]
    manifest = {"response_count": len(blind), "blind_ids": [item["blind_id"] for item in blind],
                "record_hashes": {item["blind_id"]: sha256(json.dumps(item, ensure_ascii=False, sort_keys=True).encode()).hexdigest() for item in blind},
                "packet_hashes": part_hashes, "rubric_version": RUBRIC,
                "sharing_status": "SHARING_REVIEW_REQUIRED", "reason": "Moodle-derived raw response/reference sharing rights not verified",
                "return_schema": {"blind_id": "string", "input_record_sha256": "manifest.record_hashes[blind_id]", "rubric_version": RUBRIC, "correctness": "0..2|null", "relevance": "0..2|null", "clarity": "0..2|null", "completeness": "0..2|null", "total_8": "0..8|null", "rationale_by_criterion": "object", "reference_answer_coverage": "string|null", "identified_factual_errors": "string|null", "refusal_classification": "yes|no|partial|null", "evidence_verification_status": "string|null", "reviewer_identity": "AI_CODEX|AI_CHATGPT", "review_method": "string", "review_status": "COMPLETE|PENDING|UNVERIFIABLE"}}
    manifest_hash = sha256(json.dumps(manifest, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    (packet_dir / "manifest.json").write_text(json.dumps({**manifest, "manifest_hash": manifest_hash}, ensure_ascii=False, indent=2), encoding="utf-8")
    template = [{"blind_id": item["blind_id"], "input_record_sha256": manifest["record_hashes"][item["blind_id"]],
                 "rubric_version": RUBRIC, "correctness": None, "relevance": None, "clarity": None,
                 "completeness": None, "total_8": None, "rationale_by_criterion": {},
                 "reference_answer_coverage": None, "identified_factual_errors": None,
                 "refusal_classification": None, "evidence_verification_status": "UNVERIFIABLE",
                 "reviewer_identity": "AI_CODEX", "review_method": "PENDING_PERMISSION_REVIEW",
                 "review_status": "PENDING"} for item in blind]
    a_hash = write_jsonl(a_dir / "scores-template.jsonl", template)
    key_hash = write_jsonl(a_dir / "blind-key.jsonl", key)
    print(json.dumps({"responses": len(blind), "evaluator_a_template_hash": a_hash, "key_hash": key_hash,
                      "packet_parts": len(parts), "sharing_status": manifest["sharing_status"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
