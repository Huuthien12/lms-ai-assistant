"""Build blind, offline manual-review packets for official-verified-28-r1."""

from __future__ import annotations

import csv
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
RUN_ID = "official-verified-28-r1"
RUN_ROOT = ROOT / "benchmark" / "runs-v2" / RUN_ID
QUESTIONS_PATH = ROOT / "benchmark" / "questions-30-v2.jsonl"
REPORTS = ROOT / "benchmark" / "reports"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def source_text(question: dict) -> tuple[str, str]:
    sources = question.get("reference_sources") or []
    excerpts = []
    anchors = []
    for source in sources:
        document = source.get("document_name") or source.get("filename") or source.get("document_id", "Tài liệu")
        excerpt = source.get("evidence_excerpt") or source.get("excerpt") or ""
        anchor = source.get("evidence_anchor") or source.get("anchor") or ""
        if excerpt:
            excerpts.append(f"{document}: {excerpt}")
        if anchor:
            anchors.append(f"{document}: {anchor}")
    return "\n\n".join(excerpts), " | ".join(anchors)


def row_key(row: dict) -> tuple[str, str, str, str, str]:
    return tuple(str(row.get(name, "")) for name in ("course_id", "question_id", "condition", "provider", "model"))


def load_records() -> tuple[list[dict], dict[str, dict], list[dict]]:
    questions = {item["question_id"]: item for item in read_jsonl(QUESTIONS_PATH)}
    records: list[dict] = []
    group_events: list[dict] = []
    for path in sorted(RUN_ROOT.rglob("*.jsonl")):
        if path.name.endswith(".groups.jsonl"):
            group_events.extend(read_jsonl(path))
            continue
        for line_number, item in enumerate(read_jsonl(path), start=1):
            item["_artifact"] = path.relative_to(ROOT).as_posix()
            item["_line"] = line_number
            records.append(item)
    return records, questions, group_events


def assert_input(records: list[dict], questions: dict[str, dict], events: list[dict]) -> None:
    if len(records) != 40 or Counter(row.get("status") for row in records) != {"success": 33, "error": 7}:
        raise ValueError("Official-run record/status counts do not match the approved input.")
    if len({row_key(row) for row in records}) != len(records):
        raise ValueError("Duplicate target/question/condition/provider/model record found.")
    if any(row.get("reference_answer_status") != "VERIFIED_ACTIVE" for row in records):
        raise ValueError("Run contains a question not marked VERIFIED_ACTIVE.")
    if any((row.get("generation_config") or {}).get("temperature") != 0.1
           or (row.get("generation_config") or {}).get("max_tokens") != 1024 for row in records):
        raise ValueError("Run does not use the approved generation baseline.")
    if any(row["question_id"] not in questions for row in records):
        raise ValueError("A run record does not resolve to the locked dataset.")
    if any(questions[row["question_id"]].get("reference_answer_status") != "VERIFIED_ACTIVE"
           or questions[row["question_id"]].get("course_id") != row.get("course_id") for row in records):
        raise ValueError("Run provenance does not match the verified dataset course/status.")
    rag_final = [event for event in events if event.get("condition") == "rag"]
    if len(rag_final) != 4 or any(event.get("status") != "valid"
                                  or event.get("target_count") != 5
                                  or event.get("provider_calls") != 5 for event in rag_final):
        raise ValueError("The four RAG comparison-group events are not valid 5-target snapshots.")


def blind_order(records: list[dict]) -> list[dict]:
    def sort_key(row: dict) -> str:
        material = "|".join(row_key(row)).encode("utf-8")
        return hashlib.sha256(b"official-verified-28-r1-blind-v1|" + material).hexdigest()

    return sorted(records, key=sort_key)


def build_packets(records: list[dict], questions: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    packets: list[dict] = []
    mapping: list[dict] = []
    for number, record in enumerate(blind_order([row for row in records if row.get("status") == "success"]), start=1):
        code = f"RSP-{number:03d}"
        question = questions[record["question_id"]]
        evidence, anchors = source_text(question)
        is_rag = record.get("condition") == "rag"
        raw = record.get("raw_response") or ""
        packets.append({
            "response_code": code,
            "course_id": record["course_id"],
            "question": question["question"],
            "response_verbatim": raw,
            "reference_answer": question["reference_answer"],
            "evidence_excerpt_for_verification": evidence if is_rag else "",
            "evidence_anchor_for_verification": anchors if is_rag else "",
            "factual_correctness_0_2": "",
            "relevance_0_2": "",
            "clarity_0_2": "",
            "completeness_0_2": "",
            "common_score_0_8": "",
            "groundedness_0_2_or_NA": "" if is_rag else "NA",
            "citation_correctness_0_2_or_NA": "" if is_rag else "NA",
            "rag_evidence_score_0_4_or_NA": "" if is_rag else "NA",
            "review_status": "PENDING",
            "specific_knowledge_errors": "",
            "reviewer_notes": "",
        })
        mapping.append({
            "response_code": code,
            "run_id": record["run_id"],
            "course_id": record["course_id"],
            "question_id": record["question_id"],
            "condition": record["condition"],
            "provider": record["provider"],
            "model": record["model"],
            "status": record["status"],
            "response_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            "artifact": record["_artifact"],
            "jsonl_line": record["_line"],
        })
    return packets, mapping


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def number(value: object) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def technical_report(records: list[dict], events: list[dict]) -> str:
    by_target_condition: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for record in records:
        by_target_condition[(f"{record['provider']}:{record['model']}", record["condition"])].append(record)
    table = []
    for (target, condition), rows in sorted(by_target_condition.items()):
        successful = [row for row in rows if row["status"] == "success"]
        latencies = [number(row.get("provider_latency_ms")) for row in successful]
        latencies = [value for value in latencies if value is not None]
        mean_latency = f"{statistics.mean(latencies):.0f}" if latencies else "NA"
        median_latency = f"{statistics.median(latencies):.0f}" if latencies else "NA"
        errors = Counter(row.get("error_code") or "UNSPECIFIED" for row in rows if row["status"] != "success")
        table.append(f"| {target} | {condition} | {len(rows)} | {len(successful)} | {len(rows)-len(successful)} | {len(successful)/len(rows):.0%} | {mean_latency} | {median_latency} | {', '.join(f'{key}={value}' for key, value in sorted(errors.items())) or '—'} |")

    by_error = Counter(row.get("error_code") or "UNSPECIFIED" for row in records if row["status"] != "success")
    paired: list[tuple[str, str, str]] = []
    targets = {(row["provider"], row["model"]) for row in records}
    for course in sorted({row["course_id"] for row in records}):
        for question in sorted({row["question_id"] for row in records if row["course_id"] == course}):
            for provider, model in sorted(targets):
                statuses = {row["condition"]: row["status"] for row in records
                            if row["course_id"] == course and row["question_id"] == question
                            and row["provider"] == provider and row["model"] == model}
                if statuses.get("rag") == statuses.get("no-rag") == "success":
                    paired.append((course, question, f"{provider}:{model}"))
    openrouter_single = [row for row in records if row["provider"] == "openrouter" and row["status"] == "success"]
    rag_events = [event for event in events if event.get("condition") == "rag"]
    event_rows = "\n".join(
        f"| {event['course_id']} | {event['question_id']} | {event['status']} | {event['target_count']} | {event['provider_calls']} |"
        for event in sorted(rag_events, key=lambda item: (item["course_id"], item["question_id"]))
    )
    pair_rows = "\n".join(f"| {course} | {question} | {target} |" for course, question, target in paired)
    openrouter_text = "\n".join(
        f"- `{row['course_id']}/{row['question_id']}/{row['condition']}` — `openrouter:{row['model']}`"
        for row in openrouter_single
    ) or "- Không có"
    return f"""# Thống kê kỹ thuật — {RUN_ID}

## Phạm vi và xác nhận dữ liệu

- Đọc offline từ `{RUN_ROOT.relative_to(ROOT).as_posix()}`; không có request provider/Moodle nào được thực hiện.
- Tổng: **{len(records)}** provider records; **{sum(row['status'] == 'success' for row in records)} success**, **{sum(row['status'] != 'success' for row in records)} error**.
- No-RAG: **{sum(row['condition'] == 'no-rag' and row['status'] == 'success' for row in records)} success**, **{sum(row['condition'] == 'no-rag' and row['status'] != 'success' for row in records)} error**. RAG: **{sum(row['condition'] == 'rag' and row['status'] == 'success' for row in records)} success**, **{sum(row['condition'] == 'rag' and row['status'] != 'success' for row in records)} error**.
- Không có duplicate theo `(course_id, question_id, condition, provider, model)`; toàn bộ record là `VERIFIED_ACTIVE`.
- Toàn bộ record có `temperature=0.1` và `max_tokens=1024`.

## Tỷ lệ thành công, lỗi và latency provider

Latency là `provider_latency_ms` của **response success**, không phải thời gian RAG end-to-end. Success rate có mẫu số là mọi record đã lập lịch ở ô đó; nó không phải accuracy.

| Target | Condition | Attempted | Success | Error | Success rate | Mean provider latency (ms) | Median provider latency (ms) | Error codes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
{chr(10).join(table)}

Tổng lỗi: {', '.join(f'`{key}`={value}' for key, value in sorted(by_error.items())) or 'không có'}.

## RAG comparison groups

Event cuối cùng của bốn group RAG đều `valid`, với `target_count=5` và `provider_calls=5`:

| Course | Question | Status | Target count | Provider calls |
| --- | --- | --- | ---: | ---: |
{event_rows}

## Cặp RAG/No-RAG đầy đủ

Có **{len(paired)}** cặp success/success đầy đủ; các cặp này mới đủ điều kiện cho so sánh trong-cùng-model/cùng-câu. OpenRouter có một success nhưng không tạo được cặp đầy đủ:

{openrouter_text}

| Course | Question | Target |
| --- | --- | --- |
{pair_rows}

## Diễn giải an toàn

- `success` chỉ xác nhận provider trả response được harness chấp nhận; **không tương đương factual accuracy hoặc chất lượng học thuật**.
- 33 response success được chuyển sang hai phiếu chấm mù độc lập. Điểm 0–8 chỉ được hình thành sau khi người chấm điền rubric.
- Chỉ so sánh RAG/No-RAG ở bảng kết quả học thuật cho {len(paired)} cặp đầy đủ; giữ riêng success rate, lỗi, latency và điểm chất lượng.
"""


def evaluator_instructions() -> str:
    return """# Hướng dẫn chấm mù — official-verified-28-r1

Mỗi người chấm chỉ nhận **một** phiếu CSV (`evaluator-a` hoặc `evaluator-b`) và không nhận file `blind-mapping-private`. Không trao đổi điểm trước khi cả hai hoàn tất.

## Cách chấm

- Chấm độc lập từng `response_code` theo `question`, `response_verbatim`, `reference_answer` và (nếu có) `evidence_excerpt_for_verification`.
- Điền `factual_correctness_0_2`, `relevance_0_2`, `clarity_0_2`, `completeness_0_2`; sau đó cộng vào `common_score_0_8`.
- Khi phiếu có evidence, chấm thêm `groundedness_0_2` và `citation_correctness_0_2`, rồi cộng vào `rag_evidence_score_0_4`. Khi ô hiển thị `NA`, giữ nguyên `NA`, không điền 0.
- Ghi lỗi kiến thức quan sát được vào `specific_knowledge_errors`, và lý do/điểm chưa chắc chắn vào `reviewer_notes`. Đặt `review_status` là `COMPLETE` hoặc `NEEDS_ADJUDICATION`.
- Không suy ra hay ghi model/provider/condition trong phiếu. Evidence xuất hiện chỉ để kiểm chứng các response có căn cứ nguồn; không dùng việc có/không có evidence làm điểm phạt cho tiêu chí chung.

## Sau khi chấm

Khoá hai phiếu, đối chiếu theo `response_code`, rồi mới mở `blind-mapping-private`. Với mỗi tiêu chí, tính mức đồng thuận (tỷ lệ trùng điểm và/hoặc weighted kappa). Chênh lệch từ 1 điểm trở lên hoặc ghi chú mâu thuẫn được đưa vào adjudication bởi người thứ ba/giảng viên; lưu cả hai điểm gốc, quyết định cuối và lý do. Nếu chỉ có một người chấm thực tế, báo cáo đây là hạn chế phương pháp; không tạo điểm của người chấm thứ hai.
"""


def main() -> None:
    records, questions, events = load_records()
    assert_input(records, questions, events)
    packets, mapping = build_packets(records, questions)
    REPORTS.mkdir(parents=True, exist_ok=True)
    write_csv(REPORTS / f"{RUN_ID}-evaluator-a.csv", packets)
    write_csv(REPORTS / f"{RUN_ID}-evaluator-b.csv", packets)
    write_csv(REPORTS / f"{RUN_ID}-blind-mapping-private.csv", mapping)
    (REPORTS / f"{RUN_ID}-technical-summary.md").write_text(technical_report(records, events), encoding="utf-8")
    (REPORTS / f"{RUN_ID}-evaluator-instructions.md").write_text(evaluator_instructions(), encoding="utf-8")
    print(f"created packets={len(packets)} mapping={len(mapping)} records={len(records)}")


if __name__ == "__main__":
    main()
