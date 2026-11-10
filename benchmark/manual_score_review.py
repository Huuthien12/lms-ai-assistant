"""Offline validation, agreement, and post-adjudication reporting for blind score sheets."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import tempfile
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
RUN_ID = "official-verified-28-r1"
REPORTS = ROOT / "benchmark" / "reports"
RUN_ROOT = ROOT / "benchmark" / "runs-v2" / RUN_ID
DEFAULT_A = REPORTS / f"{RUN_ID}-evaluator-a.csv"
DEFAULT_B = REPORTS / f"{RUN_ID}-evaluator-b.csv"
DEFAULT_MAPPING = REPORTS / f"{RUN_ID}-blind-mapping-private.csv"
COMMON = ("factual_correctness_0_2", "relevance_0_2", "clarity_0_2", "completeness_0_2")
RAG = ("groundedness_0_2_or_NA", "citation_correctness_0_2_or_NA")
TOTALS = ("common_score_0_8", "rag_evidence_score_0_4_or_NA")
REQUIRED = {"response_code", "evidence_excerpt_for_verification", "review_status", *COMMON, *RAG, *TOTALS}
ADJUDICATION_FIELDS = ("response_code", "a_common_score_0_8", "b_common_score_0_8", "final_factual_correctness_0_2", "final_relevance_0_2", "final_clarity_0_2", "final_completeness_0_2", "final_common_score_0_8", "final_groundedness_0_2_or_NA", "final_citation_correctness_0_2_or_NA", "final_rag_evidence_score_0_4_or_NA", "adjudicated_by", "adjudication_reason")


class ScoreSheetError(ValueError):
    pass


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not REQUIRED.issubset(reader.fieldnames):
            missing = sorted(REQUIRED - set(reader.fieldnames or []))
            raise ScoreSheetError(f"{path}: thiếu cột bắt buộc: {', '.join(missing)}")
        return list(reader)


def int_score(value: str, name: str, code: str) -> int:
    if value not in {"0", "1", "2"}:
        raise ScoreSheetError(f"{code}: {name} phải là 0, 1 hoặc 2; nhận {value!r}")
    return int(value)


def validate_row(row: dict[str, str]) -> str:
    code = row.get("response_code", "")
    if not code:
        raise ScoreSheetError("Có dòng thiếu response_code.")
    state = row.get("review_status", "")
    scored = [row.get(field, "") for field in (*COMMON, *RAG, *TOTALS)]
    if state == "PENDING":
        if any(value not in {"", "NA"} for value in scored):
            raise ScoreSheetError(f"{code}: PENDING không được chứa điểm đã chấm (không chấp nhận điểm giả lập).")
        return "PENDING"
    if state not in {"COMPLETE", "NEEDS_ADJUDICATION"}:
        raise ScoreSheetError(f"{code}: review_status phải là PENDING, COMPLETE hoặc NEEDS_ADJUDICATION.")

    common = [int_score(row.get(field, ""), field, code) for field in COMMON]
    total = row.get("common_score_0_8", "")
    if total != str(sum(common)):
        raise ScoreSheetError(f"{code}: common_score_0_8={total!r} không bằng tổng tiêu chí ({sum(common)}).")

    is_rag = bool(row.get("evidence_excerpt_for_verification", "").strip())
    rag_values = [row.get(field, "") for field in RAG]
    rag_total = row.get("rag_evidence_score_0_4_or_NA", "")
    if not is_rag:
        if rag_values != ["NA", "NA"] or rag_total != "NA":
            raise ScoreSheetError(f"{code}: No-RAG phải giữ groundedness, citation và rag total là NA.")
        return "COMPLETE"
    rag_scores = [int_score(value, field, code) for field, value in zip(RAG, rag_values)]
    if rag_total != str(sum(rag_scores)):
        raise ScoreSheetError(f"{code}: rag_evidence_score_0_4_or_NA={rag_total!r} không bằng tổng ({sum(rag_scores)}).")
    return "COMPLETE"


def validate_sheet(path: Path) -> tuple[list[dict[str, str]], str]:
    rows = read_csv(path)
    codes = [row.get("response_code", "") for row in rows]
    duplicates = sorted(code for code, count in Counter(codes).items() if count > 1)
    if duplicates:
        raise ScoreSheetError(f"{path}: response_code trùng: {', '.join(duplicates)}")
    states = [validate_row(row) for row in rows]
    return rows, "PENDING_MANUAL_SCORING" if "PENDING" in states else "COMPLETE"


def validate_pair(a_path: Path, b_path: Path, require_complete: bool = False) -> tuple[list[dict[str, str]], list[dict[str, str]], str]:
    a_rows, a_state = validate_sheet(a_path)
    b_rows, b_state = validate_sheet(b_path)
    a_codes, b_codes = {row["response_code"] for row in a_rows}, {row["response_code"] for row in b_rows}
    if a_codes != b_codes:
        raise ScoreSheetError(f"response_code A/B không khớp; chỉ A={sorted(a_codes-b_codes)}, chỉ B={sorted(b_codes-a_codes)}")
    state = "COMPLETE" if a_state == b_state == "COMPLETE" else "PENDING_MANUAL_SCORING"
    if require_complete and state != "COMPLETE":
        raise ScoreSheetError("PENDING_MANUAL_SCORING: chỉ có thể so sánh/tổng hợp sau khi cả A và B hoàn tất.")
    return a_rows, b_rows, state


def weighted_kappa(left: list[int], right: list[int]) -> str:
    if len(left) < 2:
        return "NA (n<2)"
    count_a, count_b = Counter(left), Counter(right)
    n = len(left)
    observed = sum(1 - ((a - b) ** 2) / 4 for a, b in zip(left, right)) / n
    expected = sum((count_a[a] / n) * (count_b[b] / n) * (1 - ((a - b) ** 2) / 4)
                   for a in range(3) for b in range(3))
    if math.isclose(expected, 1.0):
        return "NA (không đủ biến thiên)"
    return f"{(observed - expected) / (1 - expected):.3f}"


def score_tuple(row: dict[str, str]) -> tuple[int, ...]:
    common = tuple(int(row[field]) for field in COMMON)
    rag = () if row[RAG[0]] == "NA" else tuple(int(row[field]) for field in RAG)
    return common + rag


def agreement(a_rows: list[dict[str, str]], b_rows: list[dict[str, str]]) -> tuple[str, list[dict[str, str]]]:
    a_by_code = {row["response_code"]: row for row in a_rows}
    b_by_code = {row["response_code"]: row for row in b_rows}
    active_fields = [*COMMON, *RAG]
    metrics = []
    for field in active_fields:
        pairs = [(int(a_by_code[code][field]), int(b_by_code[code][field])) for code in sorted(a_by_code)
                 if a_by_code[code][field] != "NA"]
        exact = sum(left == right for left, right in pairs)
        metrics.append(f"| {field} | {len(pairs)} | {exact}/{len(pairs)} ({exact/len(pairs):.0%}) | {weighted_kappa([p[0] for p in pairs], [p[1] for p in pairs])} |")

    adjudication = []
    rows = []
    for code in sorted(a_by_code):
        left, right = a_by_code[code], b_by_code[code]
        common_delta = abs(int(left["common_score_0_8"]) - int(right["common_score_0_8"]))
        field_deltas = [field for field in active_fields if left[field] != right[field]]
        needs = bool(field_deltas) or "NEEDS_ADJUDICATION" in {left["review_status"], right["review_status"]}
        if needs:
            adjudication.append({
                "response_code": code,
                "a_common_score_0_8": left["common_score_0_8"],
                "b_common_score_0_8": right["common_score_0_8"],
                "absolute_total_difference": str(common_delta),
                "differing_criteria": ";".join(field_deltas),
                "adjudication_reason": "reviewer_marked" if not field_deltas else "score_disagreement",
            })
        rows.append(f"| {code} | {left['common_score_0_8']} | {right['common_score_0_8']} | {common_delta} | {', '.join(field_deltas) or '—'} | {'YES' if needs else 'NO'} |")
    report = f"""# Đồng thuận chấm tay — {RUN_ID}

Hai phiếu được đối chiếu khi hoàn tất. Các số liệu dưới đây chỉ là agreement; không phải semantic accuracy và không tạo điểm cuối bằng trung bình A/B.

| Tiêu chí | n | Đồng thuận tuyệt đối | Weighted Cohen's kappa |
| --- | ---: | --- | --- |
{chr(10).join(metrics)}

## Chênh lệch theo response

| Response code | A common | B common | |Δ tổng| | Tiêu chí khác | Cần adjudication |
| --- | ---: | ---: | ---: | --- | --- |
{chr(10).join(rows)}

## Quy tắc adjudication

- Cần adjudication: **{len(adjudication)}** response có chênh điểm hoặc được người chấm gắn `NEEDS_ADJUDICATION`.
- Không lấy trung bình hai người chấm. Người adjudicate/giảng viên điền đủ từng tiêu chí cuối, tên người xác nhận và lý do vào template.
- Chỉ các response đồng thuận hoàn toàn hoặc có adjudication hợp lệ mới được dùng trong tổng hợp theo model/condition.
"""
    return report, adjudication


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: tuple[str, ...] | None = None) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else list(fieldnames or ()))
        writer.writeheader()
        writer.writerows(rows)


def load_mapping(path: Path, codes: set[str]) -> dict[str, dict[str, str]]:
    rows = read_csv_mapping(path)
    mapping = {row["response_code"]: row for row in rows}
    if set(mapping) != codes or len(mapping) != len(rows):
        raise ScoreSheetError("Blind mapping không khớp chính xác tập response_code đã chấm.")
    return mapping


def read_csv_mapping(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    required = {"response_code", "course_id", "question_id", "condition", "provider", "model"}
    if not rows or not required.issubset(rows[0]):
        raise ScoreSheetError("Blind mapping thiếu cột provenance bắt buộc.")
    return rows


def adjudication_template(a_rows: list[dict[str, str]], b_rows: list[dict[str, str]], needed: list[dict[str, str]]) -> list[dict[str, str]]:
    by_a, by_b = {row["response_code"]: row for row in a_rows}, {row["response_code"]: row for row in b_rows}
    output = []
    for item in needed:
        code = item["response_code"]
        row = {"response_code": code, "a_common_score_0_8": by_a[code]["common_score_0_8"], "b_common_score_0_8": by_b[code]["common_score_0_8"],
               "final_factual_correctness_0_2": "", "final_relevance_0_2": "", "final_clarity_0_2": "", "final_completeness_0_2": "", "final_common_score_0_8": "",
               "final_groundedness_0_2_or_NA": "", "final_citation_correctness_0_2_or_NA": "", "final_rag_evidence_score_0_4_or_NA": "",
               "adjudicated_by": "", "adjudication_reason": ""}
        output.append(row)
    return output


def final_from_adjudication(row: dict[str, str], rag: bool) -> tuple[int, ...]:
    code = row["response_code"]
    common_names = ("final_factual_correctness_0_2", "final_relevance_0_2", "final_clarity_0_2", "final_completeness_0_2")
    common = [int_score(row.get(name, ""), name, code) for name in common_names]
    if row.get("final_common_score_0_8") != str(sum(common)):
        raise ScoreSheetError(f"{code}: total cuối sau adjudication không khớp bốn tiêu chí.")
    if not row.get("adjudicated_by", "").strip() or not row.get("adjudication_reason", "").strip():
        raise ScoreSheetError(f"{code}: adjudication cần người xác nhận và lý do.")
    if not rag:
        if [row.get("final_groundedness_0_2_or_NA"), row.get("final_citation_correctness_0_2_or_NA"), row.get("final_rag_evidence_score_0_4_or_NA")] != ["NA", "NA", "NA"]:
            raise ScoreSheetError(f"{code}: No-RAG sau adjudication phải giữ RAG metrics là NA.")
        return tuple(common)
    evidence = [int_score(row.get(name, ""), name, code) for name in ("final_groundedness_0_2_or_NA", "final_citation_correctness_0_2_or_NA")]
    if row.get("final_rag_evidence_score_0_4_or_NA") != str(sum(evidence)):
        raise ScoreSheetError(f"{code}: RAG total cuối sau adjudication không khớp.")
    return tuple(common + evidence)


def load_adjudication(path: Path, needed: set[str], rag_by_code: dict[str, bool]) -> dict[str, tuple[int, ...]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    values = {row.get("response_code", ""): row for row in rows}
    if set(values) != needed or len(values) != len(rows):
        raise ScoreSheetError("Adjudication file phải chứa đúng và chỉ các response_code cần adjudication.")
    return {code: final_from_adjudication(row, rag_by_code[code]) for code, row in values.items()}


def load_official_records() -> list[dict]:
    records = []
    for path in RUN_ROOT.rglob("*.jsonl"):
        if path.name.endswith(".groups.jsonl"):
            continue
        records.extend(json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return records


def summary_report(a_rows: list[dict[str, str]], b_rows: list[dict[str, str]], mapping: dict[str, dict[str, str]], finals: dict[str, tuple[int, ...]]) -> str:
    aggregate: dict[tuple[str, str], list[tuple[int, ...]]] = defaultdict(list)
    for code, score in finals.items():
        item = mapping[code]
        aggregate[(f"{item['provider']}:{item['model']}", item["condition"])].append(score)
    score_rows = []
    for (target, condition), values in sorted(aggregate.items()):
        common = [sum(value[:4]) for value in values]
        rag = [sum(value[4:]) for value in values if len(value) == 6]
        score_rows.append(f"| {target} | {condition} | {len(values)} | {statistics.mean(common):.2f} | {statistics.mean(rag):.2f} |" if rag else f"| {target} | {condition} | {len(values)} | {statistics.mean(common):.2f} | NA |")
    records = load_official_records()
    provider_rows = []
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for record in records:
        groups[(f"{record['provider']}:{record['model']}", record["condition"])].append(record)
    for (target, condition), values in sorted(groups.items()):
        success = sum(item["status"] == "success" for item in values)
        errors = Counter(item.get("error_code") or "UNSPECIFIED" for item in values if item["status"] != "success")
        provider_rows.append(f"| {target} | {condition} | {len(values)} | {success} | {len(values)-success} | {success/len(values):.0%} | {', '.join(f'{key}={value}' for key, value in sorted(errors.items())) or '—'} |")
    pairs = []
    by_target_question: dict[tuple[str, str, str], dict[str, tuple[int, ...]]] = defaultdict(dict)
    for code, score in finals.items():
        item = mapping[code]
        by_target_question[(f"{item['provider']}:{item['model']}", item["course_id"], item["question_id"])][item["condition"]] = score
    for key, values in sorted(by_target_question.items()):
        if set(values) == {"rag", "no-rag"}:
            pairs.append(sum(values["rag"][:4]) - sum(values["no-rag"][:4]))
    pair_mean = f"{statistics.mean(pairs):.2f}" if pairs else "NA"
    return f"""# Tổng hợp điểm chấm tay đã khóa — {RUN_ID}

Chỉ có response đã đồng thuận hoàn toàn hoặc có adjudication hợp lệ mới xuất hiện dưới đây. Điểm là manual common score 0–8, không phải accuracy tự động. Lỗi provider không được quy thành 0/8.

## Điểm cuối theo target/condition

| Target | Condition | n đã chốt | Mean common score (0–8) | Mean RAG evidence score (0–4) |
| --- | --- | ---: | ---: | ---: |
{chr(10).join(score_rows)}

## So sánh cặp RAG/No-RAG đã chốt

- Số cặp có điểm cuối ở cả hai điều kiện: **{len(pairs)}**.
- Mean Δ common score (RAG − No-RAG): **{pair_mean}**; không suy diễn thứ hạng model từ một mẫu nhỏ.

## Availability tách biệt với chất lượng

| Target | Condition | Attempted | Success | Error | Success rate | Error codes |
| --- | --- | ---: | ---: | ---: | ---: | --- |
{chr(10).join(provider_rows)}

OpenRouter chỉ có một response success ở run này; không đủ mẫu để xếp hạng chất lượng.
"""


def self_test() -> None:
    rows = read_csv(DEFAULT_A)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        copies = []
        for label in ("a", "b"):
            clone = [dict(row) for row in rows]
            for row in clone:
                row.update(dict(zip(COMMON, ("2", "1", "2", "1"))))
                row["common_score_0_8"] = "6"
                if row["groundedness_0_2_or_NA"] != "NA":
                    row.update({RAG[0]: "2", RAG[1]: "1", TOTALS[1]: "3"})
                row["review_status"] = "COMPLETE"
            path = root / f"{label}.csv"
            with path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(clone[0]))
                writer.writeheader(); writer.writerows(clone)
            copies.append(path)
        with copies[1].open(encoding="utf-8-sig", newline="") as handle:
            altered = list(csv.DictReader(handle))
        altered[0].update({"factual_correctness_0_2": "1", "common_score_0_8": "5", "review_status": "NEEDS_ADJUDICATION"})
        with copies[1].open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(altered[0]))
            writer.writeheader(); writer.writerows(altered)
        a_rows, b_rows, state = validate_pair(*copies, require_complete=True)
        _, needed = agreement(a_rows, b_rows)
        assert state == "COMPLETE" and len(needed) == 1
        altered[0]["common_score_0_8"] = "8"
        with copies[1].open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(altered[0]))
            writer.writeheader(); writer.writerows(altered)
        try:
            validate_sheet(copies[1])
        except ScoreSheetError:
            pass
        else:
            raise AssertionError("Self-test expected a mismatched total to be rejected.")
    print("SELF_TEST_PASS: temporary synthetic scores only; no evaluator sheet was modified.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Offline manual-score validation and aggregation.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "compare", "summarize"):
        command = sub.add_parser(name)
        command.add_argument("--a", type=Path, default=DEFAULT_A)
        command.add_argument("--b", type=Path, default=DEFAULT_B)
    compare = sub.choices["compare"]
    compare.add_argument("--output", type=Path)
    compare.add_argument("--adjudication-template", type=Path)
    summary = sub.choices["summarize"]
    summary.add_argument("--mapping", type=Path, default=DEFAULT_MAPPING)
    summary.add_argument("--adjudication", type=Path)
    summary.add_argument("--locked-by", required=True)
    summary.add_argument("--unlock-mapping", action="store_true")
    summary.add_argument("--output", type=Path, required=True)
    sub.add_parser("self-test")
    args = parser.parse_args()
    if args.command == "self-test":
        self_test(); return
    a_rows, b_rows, state = validate_pair(args.a, args.b, require_complete=args.command != "validate")
    if args.command == "validate":
        print(f"{state}: A={len(a_rows)} rows, B={len(b_rows)} rows; no mapping read.")
        return
    report, needed = agreement(a_rows, b_rows)
    if args.command == "compare":
        if args.output:
            args.output.write_text(report, encoding="utf-8")
        if args.adjudication_template:
            write_csv(args.adjudication_template, adjudication_template(a_rows, b_rows, needed), ADJUDICATION_FIELDS)
        print(f"COMPLETE: adjudication_required={len(needed)}; mapping not read.")
        return
    if not args.unlock_mapping:
        raise ScoreSheetError("Từ chối đọc blind mapping: cần --unlock-mapping sau khi hai phiếu đã khóa.")
    if not args.locked_by.strip():
        raise ScoreSheetError("Cần --locked-by để truy vết người xác nhận khóa phiếu.")
    mapping = load_mapping(args.mapping, {row["response_code"] for row in a_rows})
    rag_by_code = {code: bool(row["evidence_excerpt_for_verification"].strip()) for code, row in {r["response_code"]: r for r in a_rows}.items()}
    final = {}
    a_by_code, b_by_code = {row["response_code"]: row for row in a_rows}, {row["response_code"]: row for row in b_rows}
    needed_codes = {row["response_code"] for row in needed}
    for code in sorted(set(a_by_code) - needed_codes):
        final[code] = score_tuple(a_by_code[code])
    if needed_codes:
        if not args.adjudication:
            raise ScoreSheetError("Có bất đồng: cần --adjudication với điểm cuối đã được xác nhận.")
        final.update(load_adjudication(args.adjudication, needed_codes, rag_by_code))
    args.output.write_text(summary_report(a_rows, b_rows, mapping, final) + f"\nLocked confirmed by: `{args.locked_by}`.\n", encoding="utf-8")
    print(f"SUMMARY_WRITTEN: final_scored={len(final)} adjudicated={len(needed_codes)} locked_by={args.locked_by}")


if __name__ == "__main__":
    try:
        main()
    except ScoreSheetError as error:
        raise SystemExit(f"VALIDATION_ERROR: {error}")
