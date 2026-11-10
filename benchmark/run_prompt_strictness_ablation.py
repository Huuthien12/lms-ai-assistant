"""Diagnostic A/B/C runner. Mock is the default; real access needs the v2 double opt-in."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import nullcontext
import os
from pathlib import Path
import re
import sys
import json
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.services.ai.ablation_prompt_strictness import (
    AblationPreflightError,
    build_strict_flexible_pair,
    create_private_run_directory,
    create_private_subdirectory,
    append_request_event,
    write_private_evidence_snapshot,
)
from backend.services.ai.benchmark_v2 import (
    REAL_RUN_ENV,
    _parser as benchmark_parser,
    _real_rag_factory,
    _select_questions,
    _targets,
    load_questions_v2,
    mock_rag_snapshot,
    prepare_no_rag,
    run_benchmark_v2,
    prompt_hash,
)
from deeptutor_integration.config import DeepTutorConfig


MODELS = ("gemini:gemini-3.5-flash-lite", "groq:qwen/qwen3.8-27b")
QUESTION_IDS = {
    "INT1339": ("int1339-v2-01", "int1339-v2-02"),
    "INT2001": ("int2001-v2-01", "int2001-v2-02"),
}
CONDITIONS = ("no-rag", "rag-strict", "rag-flexible")
REQUIRED_ENVIRONMENT = ("MOODLE_BASE_URL", "MOODLE_PERSONAL_TOKEN", "GEMINI_API_KEY", "GROQ_API_KEY")


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prompt-strictness RAG ablation")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--course", choices=QUESTION_IDS, required=True)
    parser.add_argument("--question-id", action="append", required=True)
    parser.add_argument("--conditions", default=",".join(CONDITIONS))
    parser.add_argument("--input", type=Path, default=Path("benchmark/questions-30-v2.jsonl"))
    parser.add_argument("--output-root", type=Path, default=Path("benchmark/diagnostic-runs"))
    parser.add_argument("--execute-real", action="store_true")
    parser.add_argument("--allow-cloud", action="store_true")
    parser.add_argument("--allow-cloud-document-content", action="store_true")
    parser.add_argument("--moodle-token-env", default="MOODLE_PERSONAL_TOKEN")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--plan", action="store_true", help="Print the non-sensitive request plan and exit")
    return parser.parse_args()


def _conditions(value: str) -> tuple[str, ...]:
    items = tuple(item.strip() for item in value.split(",") if item.strip())
    if not items or len(set(items)) != len(items) or any(item not in CONDITIONS for item in items):
        raise ValueError("--conditions must be a unique comma-separated subset of no-rag,rag-strict,rag-flexible")
    return items


def _questions(args: argparse.Namespace):
    if len(args.question_id) != len(set(args.question_id)):
        raise ValueError("--question-id must not contain duplicates")
    selected = [question for question in load_questions_v2(args.input)
                if question.question_id in set(args.question_id)]
    if len(selected) != len(set(args.question_id)):
        raise ValueError("Every --question-id must exist exactly once")
    if any(question.course_id != args.course for question in selected):
        raise ValueError("Every --question-id must belong to --course")
    if any(question.reference_answer_status != "VERIFIED_ACTIVE" for question in selected):
        raise ValueError("Every --question-id must be VERIFIED_ACTIVE")
    return selected


def _preflight(args: argparse.Namespace, root: Path) -> tuple[str, str]:
    if os.name != "nt":
        raise AblationPreflightError("Private evidence preflight requires Windows NTFS")
    expected_python = Path("lms-dlu-demo/venv/Scripts/python.exe").resolve()
    if Path(sys.executable).resolve() != expected_python or not expected_python.is_file():
        raise AblationPreflightError("Run this harness with lms-dlu-demo\\venv\\Scripts\\python.exe")
    missing = [name for name in REQUIRED_ENVIRONMENT if not os.getenv(name, "").strip()]
    if missing:
        raise AblationPreflightError("Required environment is not configured")
    account, sid = create_private_run_directory(root)
    ignored = subprocess.run(["git", "check-ignore", "-q", "--", str(root)]).returncode == 0
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", "--", str(root)],
                             capture_output=True).returncode == 0
    if not ignored or tracked:
        raise AblationPreflightError("Diagnostic output is not safely ignored by Git")
    if (root / ".git").exists():
        raise AblationPreflightError("Diagnostic output must not contain Git metadata")
    return account, sid


async def _main(args: argparse.Namespace) -> int:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", args.run_id):
        raise ValueError("--run-id must be 1-80 safe filename characters")
    if args.execute_real and os.getenv(REAL_RUN_ENV) != "YES":
        raise ValueError(f"Real execution requires {REAL_RUN_ENV}=YES and --execute-real")
    conditions = _conditions(args.conditions)
    questions = _questions(args)
    root = args.output_root / args.run_id
    diagnostic_root = Path("benchmark/diagnostic-runs").resolve()
    if args.output_root.resolve() != diagnostic_root:
        raise ValueError("Ablation output root must be benchmark/diagnostic-runs")
    official_root = Path("benchmark/runs-v2").resolve()
    if official_root == root.resolve() or official_root in root.resolve().parents:
        raise ValueError("Ablation output must not be written under benchmark/runs-v2")
    if root.exists():
        raise FileExistsError("Run id already exists; choose a new diagnostic run id")
    plan = {"run_id": args.run_id, "course": args.course, "question_ids": [q.question_id for q in questions],
            "conditions": conditions, "models": MODELS,
            "provider_calls": len(questions) * len(conditions) * len(MODELS)}
    if args.plan:
        print(json.dumps(plan, ensure_ascii=False))
        return 0
    identity = _preflight(args, root) if args.execute_real else None
    config = DeepTutorConfig.from_env()
    compatibility = benchmark_parser().parse_args([
        "--run-id", args.run_id, "--course", args.course, "--condition", "rag-strict",
        *sum((["--model", model] for model in MODELS), []),
        *(["--execute-real"] if args.execute_real else []),
        *(["--allow-cloud"] if args.allow_cloud else []),
        *(["--allow-cloud-document-content"] if args.allow_cloud_document_content else []),
    ])
    targets = _targets([("gemini", "gemini-3.5-flash-lite"),
                        ("groq", "qwen/qwen3.8-27b")], compatibility, config)
    compatibility.question_id = list(args.question_id)
    compatibility.input = args.input
    retrieval_factory = (_real_rag_factory(args, config) if args.execute_real else
                         lambda question: nullcontext(mock_rag_snapshot(question, args.top_k)))
    mode = "real" if args.execute_real else "mock"
    for question in questions:
        if identity is not None:
            create_private_subdirectory(root / "private-evidence" / args.course, *identity)
        with retrieval_factory(question) as captured:
            strict, flexible = build_strict_flexible_pair(captured)
        write_private_evidence_snapshot(
            root / "private-evidence" / args.course / f"{question.question_id}.json",
            args.run_id, question.question_id, strict,
        )
        snapshots = {"no-rag": prepare_no_rag(question), "rag-strict": strict,
                     "rag-flexible": flexible}
        for condition in conditions:
            def journal(event, journal_question, target, prepared, record, error_code):
                append_request_event(
                    root / "request-events.jsonl", event, run_id=args.run_id,
                    question_id=journal_question.question_id, model=target.config.model,
                    condition=condition, evidence_snapshot_hash=snapshots[condition].evidence_snapshot_hash,
                    prompt_hash=prompt_hash(prepared),
                    status=record.status if record is not None else None, error_code=error_code,
                )
            await run_benchmark_v2(
                [question], root / args.course / f"{condition}.jsonl", args.run_id,
                condition, targets, lambda _question, value=snapshots[condition]: nullcontext(value),
                execution_mode=mode, request_event_writer=journal,
            )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    try:
        return asyncio.run(_main(_args()))
    except (AblationPreflightError, FileExistsError, PermissionError, ValueError) as error:
        parser.error(str(error))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

