"""Offline-only builder for the narrowed official benchmark blind-review files."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.services.ai.ablation_prompt_strictness import create_private_run_directory


QUESTIONS = {f"int1339-v2-0{i}" for i in range(1, 5)} | {f"int2001-v2-0{i}" for i in range(1, 5)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build private blind-review files from local official artifacts")
    parser.add_argument("--run-root", type=Path, default=Path("benchmark/runs-v2/official-verified-28-r1"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Private scoring output already exists")
    rows = []
    for path in args.run_root.rglob("*.jsonl"):
        if path.name.endswith(".groups.jsonl"):
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get("question_id") in QUESTIONS and row.get("condition") in {"rag", "no-rag"}:
                    rows.append(row)
    if len(rows) != 80 or len({(r["condition"], r["question_id"], r["provider"], r["model"]) for r in rows}) != 80:
        raise ValueError("Official subset is incomplete or has duplicate targets")
    account, sid = create_private_run_directory(args.output)
    review, key = [], []
    for index, row in enumerate(sorted((r for r in rows if r["status"] == "success"),
                                        key=lambda r: sha256((r["question_id"] + r["condition"] + r["model"]).encode()).hexdigest()), 1):
        code = f"R{index:03d}"
        review.append({"code": code, "question_id": row["question_id"], "question": row["question"],
                       "response": row["raw_response"], "rubric": {"correctness": None, "relevance": None,
                       "clarity": None, "completeness": None, "groundedness": None,
                       "citation_correctness": None, "refusal": None, "unsupported_knowledge": None,
                       "factual_errors": None, "notes": None, "evidence_verification_status": None}})
        key.append({"code": code, "condition": row["condition"], "provider": row["provider"],
                    "model": row["model"], "run_id": row["run_id"]})
    for name, payload in (("blind-review.jsonl", review), ("blind-key.jsonl", key)):
        path = args.output / name
        path.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in payload), encoding="utf-8")
    print(json.dumps({"success_responses": len(review), "output": str(args.output), "account": account, "sid": sid}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
