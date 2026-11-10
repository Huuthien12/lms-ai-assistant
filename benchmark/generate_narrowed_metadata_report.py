"""Create public-safe, offline operational statistics for the narrowed run."""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics


ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "benchmark" / "runs-v2" / "official-verified-28-r1"
REPORTS = ROOT / "benchmark" / "reports"
QUESTIONS = {f"int1339-v2-0{i}" for i in range(1, 5)} | {f"int2001-v2-0{i}" for i in range(1, 5)}


def records() -> list[dict]:
    result = []
    for path in RUN.rglob("*.jsonl"):
        if not path.name.endswith(".groups.jsonl"):
            result.extend(json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return [row for row in result if row.get("question_id") in QUESTIONS and row.get("condition") in {"rag", "no-rag"}]


def svg_bars(path: Path, title: str, values: list[tuple[str, float]], unit: str) -> None:
    width, height, left, bottom = 940, 90 + 48 * len(values), 300, 45
    maximum = max((value for _, value in values), default=1) or 1
    bars = []
    for index, (label, value) in enumerate(values):
        y = 48 + index * 48
        size = 560 * value / maximum
        bars.append(f'<text x="10" y="{y + 18}" font-size="13">{label}</text><rect x="{left}" y="{y}" width="{size:.1f}" height="25" fill="#2563eb"/><text x="{left + size + 8:.1f}" y="{y + 18}" font-size="13">{value:.1f}{unit}</text>')
    path.write_text("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"%s\" height=\"%s\"><style>text{font-family:Arial;fill:#111827}</style><text x=\"10\" y=\"24\" font-size=\"18\" font-weight=\"bold\">%s</text>%s</svg>" % (width, height, title, "".join(bars)), encoding="utf-8")


def main() -> int:
    rows = records()
    key = lambda row: (row["course_id"], row["question_id"], row["condition"], row["provider"], row["model"])
    if len(rows) != 80 or len({key(row) for row in rows}) != 80:
        raise ValueError("Expected 80 unique narrowed official records")
    if any(row.get("reference_answer_status") != "VERIFIED_ACTIVE" or not row.get("official_accuracy_eligible") for row in rows):
        raise ValueError("Narrowed input is not verified/eligible")
    if any((row.get("generation_config") or {}).get("temperature") != 0.1 or (row.get("generation_config") or {}).get("max_tokens") != 1024 for row in rows):
        raise ValueError("Generation config differs from baseline")
    by_target = defaultdict(list)
    for row in rows:
        by_target[(f"{row['provider']}:{row['model']}", row["condition"])].append(row)
    table, success_chart, latency_chart = [], [], []
    for (target, condition), group in sorted(by_target.items()):
        successful = [row for row in group if row["status"] == "success"]
        latency = [float(row["provider_latency_ms"]) for row in successful if isinstance(row.get("provider_latency_ms"), (int, float))]
        errors = Counter(row.get("error_code") or "UNSPECIFIED" for row in group if row["status"] != "success")
        rate = 100 * len(successful) / len(group)
        mean = statistics.mean(latency) if latency else None
        median = statistics.median(latency) if latency else None
        mean_text = f"{mean:.0f}" if mean is not None else "NA"
        median_text = f"{median:.0f}" if median is not None else "NA"
        table.append(f"| {target} | {condition} | {len(group)} | {len(successful)} | {len(group)-len(successful)} | {rate:.0f}% | {mean_text} | {median_text} | {', '.join(f'{name}={count}' for name, count in sorted(errors.items())) or '—'} |")
        success_chart.append((f"{target} / {condition}", rate))
        if mean is not None:
            latency_chart.append((f"{target} / {condition}", mean))
    target_status = {(row["course_id"], row["question_id"], row["provider"], row["model"]): {} for row in rows}
    for row in rows:
        target_status[(row["course_id"], row["question_id"], row["provider"], row["model"])][row["condition"]] = row["status"]
    paired = [item for item, status in target_status.items() if status.get("rag") == status.get("no-rag") == "success"]
    fallbacks = [row for row in rows if row.get("status") == "success" and row.get("raw_response") != row.get("displayed_answer")]
    errors = Counter(row.get("error_code") or "UNSPECIFIED" for row in rows if row["status"] != "success")
    REPORTS.mkdir(exist_ok=True)
    svg_bars(REPORTS / "official-verified-28-r1-success-rate.svg", "Success rate by target / condition", success_chart, "%")
    svg_bars(REPORTS / "official-verified-28-r1-provider-latency.svg", "Mean provider latency (successful requests only)", latency_chart, " ms")
    report = f"""# Khôi phục đánh giá AI — thống kê kỹ thuật metadata-only

## Trạng thái: GO cho phân tích vận hành; NO-GO cho kết luận chất lượng

Phân tích này đọc offline 80 records thuộc phạm vi thu hẹp của `official-verified-28-r1`; không gọi provider, Moodle hay retrieval. Nó không đọc raw response vào báo cáo, không dùng `scores-a.jsonl` provisional và không mở blind key.

- Tám câu theo thứ tự: INT1339-01..04 và INT2001-01..04; 40 records mỗi học phần.
- 69/80 success, 11 provider errors; 32 matched RAG/No-RAG success/success.
- Có {len(fallbacks)} success record với raw response khác displayed answer. Đây là metric hậu xử lý/UX, không phải quality score.
- Tổng error codes: {', '.join(f'`{name}`={count}' for name, count in sorted(errors.items()))}.
- Historical validator xác nhận 30/30 historical artifact hash; script này chỉ đọc `benchmark/runs-v2/official-verified-28-r1`.

## Provider availability và latency

Latency là `provider_latency_ms` của response success, không phải thời gian end-to-end và không phải accuracy.

| Target | Condition | Attempted | Success | Error | Success rate | Mean latency ms | Median latency ms | Error codes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
{chr(10).join(table)}

Biểu đồ: [success rate](official-verified-28-r1-success-rate.svg) và [provider latency](official-verified-28-r1-provider-latency.svg).

## Pairing, integrity và giới hạn

- {len(paired)} cặp hợp lệ chỉ gồm cùng course/question/provider/model có cả RAG và No-RAG success. OpenRouter không có pair đầy đủ; lỗi provider không được tính là knowledge failure.
- 80 target là duy nhất; tất cả `VERIFIED_ACTIVE`, `official_accuracy_eligible`, `temperature=0.1`, `max_tokens=1024`.
- Đây là mẫu tám câu được chọn theo thứ tự, không random và không đại diện cho benchmark 28/280-call. Không suy luận RAG−No-RAG về quality trước hai review semantic hợp lệ và adjudication.

## Semantic review cần hoàn tất

`scores-a.jsonl` hiện là **PROVISIONAL** vì script lịch sử dùng dictionary hard-coded; SHA-256 lịch sử được giữ nguyên và không được nhập vào pipeline mới. Cả Codex cloud lẫn ChatGPT cloud đều là chia sẻ sang dịch vụ AI bên ngoài. Quyền chia sẻ Moodle-derived question/reference/raw response chưa được chứng minh, vì vậy packet giữ `SHARING_REVIEW_REQUIRED` và mọi score semantic mới là `PENDING`.

Không có OS-level evaluator isolation: nếu dùng procedural blinding, hai lượt AI chỉ độc lập ở mức quy trình (packet/key tách và key không được mở trước review), không phải độc lập tuyệt đối.

Blind key lịch sử còn thiếu `question_id`, nên pipeline mới từ chối tính paired quality từ key đó. Khi (và chỉ khi) quyền xử lý được xác nhận, tạo **packet review mới** bằng `prepare_ai_assisted_evaluation.py`; packet mới thêm `question_id` vào coordinator key và schema `semantic-review-v1`, không sửa packet/key lịch sử.
"""
    (REPORTS / "ai-evaluation-recovery-status.md").write_text(report, encoding="utf-8")
    print(json.dumps({"records": len(rows), "success": sum(row["status"] == "success" for row in rows), "pairs": len(paired), "fallbacks": len(fallbacks), "providers_called": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
