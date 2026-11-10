"""Offline finalizer; refuses unblinding before two valid semantic reviews exist."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

try:
    from semantic_review import QUALITY_FIELDS, ReviewValidationError, load_manifest, read_jsonl, validate_rows, weighted_kappa
except ModuleNotFoundError:  # package import used by offline tests
    from benchmark.semantic_review import QUALITY_FIELDS, ReviewValidationError, load_manifest, read_jsonl, validate_rows, weighted_kappa


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def svg(path: Path, title: str, values: list[tuple[str, float]]) -> None:
    maximum = max((abs(value) for _, value in values), default=1) or 1
    parts = []
    for index, (label, value) in enumerate(values):
        width = 500 * abs(value) / maximum
        y = 50 + index * 42
        x = 300 if value >= 0 else 800 - width
        color = "#2563eb" if value >= 0 else "#dc2626"
        parts.append(f'<text x="10" y="{y + 17}" font-size="13">{label}</text><rect x="{x:.1f}" y="{y}" width="{width:.1f}" height="24" fill="{color}"/><text x="{808 if value >= 0 else x - 55:.1f}" y="{y + 17}" font-size="13">{value:.3f}</text>')
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{100 + 42 * len(values)}"><style>text{{font-family:Arial;fill:#111827}}</style><text x="10" y="24" font-size="18" font-weight="bold">{title}</text>{"".join(parts)}</svg>', encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline semantic review agreement and paired RAG analysis")
    parser.add_argument("--scores-a", required=True, type=Path)
    parser.add_argument("--scores-b", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--blind-key", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--adjudication", type=Path)
    parser.add_argument("--locked-by", required=True)
    parser.add_argument("--unlock-key", action="store_true")
    args = parser.parse_args()
    if not args.unlock_key:
        raise ReviewValidationError("Refusing to read blind key without --unlock-key after both reviews are locked")
    manifest = load_manifest(args.manifest)
    a_rows, b_rows = read_jsonl(args.scores_a), read_jsonl(args.scores_b)
    if validate_rows(a_rows, manifest, "AI_CODEX") != "COMPLETE" or validate_rows(b_rows, manifest, "AI_CHATGPT") != "COMPLETE":
        raise ReviewValidationError("Both semantic reviews must be COMPLETE before unblinding")
    by_a, by_b = {row["blind_id"]: row for row in a_rows}, {row["blind_id"]: row for row in b_rows}
    disagreements = []
    metrics = []
    for field in QUALITY_FIELDS:
        left, right = [by_a[key][field] for key in manifest["blind_ids"]], [by_b[key][field] for key in manifest["blind_ids"]]
        kappa = weighted_kappa(left, right)
        metrics.append((field, sum(a == b for a, b in zip(left, right)), len(left), kappa))
    for blind_id in manifest["blind_ids"]:
        fields = [field for field in QUALITY_FIELDS if by_a[blind_id][field] != by_b[blind_id][field]]
        if fields:
            disagreements.append({"blind_id": blind_id, "input_record_sha256": by_a[blind_id]["input_record_sha256"], "differing_criteria": fields,
                                  "a_total_8": by_a[blind_id]["total_8"], "b_total_8": by_b[blind_id]["total_8"],
                                  "final_total_8": None, "adjudicated_by": None, "adjudication_reason": None})
    if disagreements and not args.adjudication:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        template = args.output.with_name(args.output.stem + "-adjudication-template.jsonl")
        template.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in disagreements), encoding="utf-8")
        raise ReviewValidationError(f"{len(disagreements)} disagreements require adjudication; template written to {template}")
    # This intentionally has no averaging: either reviewers agree, or a separately auditable decision is required.
    finals = {blind_id: by_a[blind_id]["total_8"] for blind_id in manifest["blind_ids"]}
    if args.adjudication:
        adjudications = {row["blind_id"]: row for row in read_jsonl(args.adjudication)}
        if set(adjudications) != {row["blind_id"] for row in disagreements}:
            raise ReviewValidationError("Adjudication must cover exactly the disagreements")
        for blind_id, row in adjudications.items():
            if row.get("input_record_sha256") != manifest["record_hashes"][blind_id] or type(row.get("final_total_8")) is not int or not 0 <= row["final_total_8"] <= 8 or not str(row.get("adjudicated_by", "")).strip() or not str(row.get("adjudication_reason", "")).strip():
                raise ReviewValidationError(f"{blind_id}: invalid adjudication trail")
            finals[blind_id] = row["final_total_8"]
    key = {row["blind_id"]: row for row in read_jsonl(args.blind_key)}
    if set(key) != set(manifest["blind_ids"]):
        raise ReviewValidationError("Blind key does not match the locked packet")
    if any(not isinstance(row.get("question_id"), str) or not row["question_id"] for row in key.values()):
        raise ReviewValidationError("Blind key lacks question_id; cannot form valid RAG/No-RAG pairs")
    paired = defaultdict(dict)
    for blind_id, total in finals.items():
        item = key[blind_id]
        paired[(item["run_id"], item["question_id"], item["provider"], item["model"])][item["condition"]] = total
    deltas = [values["rag"] - values["no-rag"] for values in paired.values() if set(values) == {"rag", "no-rag"}]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows = "\n".join(
        f"| {field} | {exact}/{count} | {f'{kappa:.3f}' if kappa is not None else 'NA'} |"
        for field, exact, count, kappa in metrics
    )
    # Preserve a machine-readable locked audit record; it has no answer text.
    audit = {"a_sha256": sha256_file(args.scores_a), "b_sha256": sha256_file(args.scores_b), "manifest_hash": manifest.get("manifest_hash"), "locked_by": args.locked_by, "paired_count": len(deltas), "rag_minus_no_rag_mean": sum(deltas) / len(deltas) if deltas else None}
    args.output.write_text(f"# Kết quả semantic review đã khóa\n\n| Criterion | Exact agreement | Quadratic weighted Cohen's kappa |\n| --- | --- | ---: |\n{rows}\n\n- Paired RAG − No-RAG: n={len(deltas)}, mean={audit['rag_minus_no_rag_mean']}.\n- Không lấy trung bình giữa hai reviewer; bất đồng được xử lý bằng adjudication trail.\n", encoding="utf-8")
    args.output.with_suffix(".audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    svg(args.output.with_name(args.output.stem + "-reliability.svg"), "Quadratic weighted Cohen's kappa", [(field, kappa or 0.0) for field, _, _, kappa in metrics])
    svg(args.output.with_name(args.output.stem + "-paired-deltas.svg"), "RAG minus No-RAG quality total", [(f"pair {index:02d}", delta) for index, delta in enumerate(deltas, 1)])
    print(json.dumps({"status": "COMPLETE", "paired": len(deltas), "providers_called": 0}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ReviewValidationError as error:
        raise SystemExit(f"VALIDATION_ERROR: {error}")
