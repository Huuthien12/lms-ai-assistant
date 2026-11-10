"""Validate a semantic-review JSONL file without reading the blind key."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from semantic_review import ReviewValidationError, load_manifest, read_jsonl, validate_rows
except ModuleNotFoundError:  # package import used by offline tests
    from benchmark.semantic_review import ReviewValidationError, load_manifest, read_jsonl, validate_rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline semantic-review validator")
    parser.add_argument("scores", type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--reviewer", required=True, choices=("AI_CODEX", "AI_CHATGPT"))
    args = parser.parse_args()
    state = validate_rows(read_jsonl(args.scores), load_manifest(args.manifest), args.reviewer)
    print(json.dumps({"status": state, "reviewer": args.reviewer, "providers_called": 0}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ReviewValidationError as error:
        raise SystemExit(f"VALIDATION_ERROR: {error}")
