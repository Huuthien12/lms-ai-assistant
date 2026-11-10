#!/usr/bin/env python3
"""Tổng hợp benchmark DeepTutor từ 5 file JSONL. Chỉ dùng thư viện chuẩn Python."""
import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

FILES = {
    'Qwen2.5 3B (Ollama)': 'results-10-qwen.jsonl',
    'Llama3.2 3B (Ollama)': 'results-10-llama.jsonl',
    'Gemini 3.5 Flash Lite': 'results-10-gemini.jsonl',
    'Groq Qwen3.8 27B': 'results-10-groq.jsonl',
    'Liquid LFM 2.6B': 'results-10-liquid.jsonl',
}

def number(value):
    if isinstance(value, bool):
        return None
    try:
        return float(value) if value is not None else None
    except (ValueError, TypeError):
        return None

def mean(values):
    return round(statistics.mean(values), 2) if values else ''

def median(values):
    return round(statistics.median(values), 2) if values else ''

def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)

def main():
    parser = argparse.ArgumentParser(description='Tổng hợp 5 mô hình benchmark DeepTutor')
    parser.add_argument('--input-dir', type=Path, default=Path('benchmark'))
    parser.add_argument('--output-dir', type=Path, default=Path('benchmark/reports'))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary, details = [], []

    for label, filename in FILES.items():
        path = args.input_dir / filename
        if not path.is_file():
            parser.error(f'Không tìm thấy: {path}')
        records = []
        with path.open(encoding='utf-8-sig') as file:
            for line_no, line in enumerate(file, 1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    parser.error(f'JSON lỗi ở {path}:{line_no}: {exc}')
                records.append(record)

        if not records:
            parser.error(f'File rỗng: {path}')
        ids = [r.get('question_id') for r in records]
        if len(ids) != len(set(ids)):
            print(f'CẢNH BÁO: {filename} có question_id trùng; không tự loại bỏ.')

        successful = [r for r in records if r.get('status') == 'success']
        passed = [r for r in records if r.get('quality_status') == 'passed']
        # latency trong benchmark CLI tính bằng mili giây.
        latency_ms = [v for r in successful if (v := number(r.get('latency'))) is not None]
        token_totals = []
        prompt_tokens = []
        completion_tokens = []
        for r in successful:
            usage = r.get('token_usage') or {}
            if not isinstance(usage, dict):
                continue
            for key, target in [('total_tokens', token_totals), ('prompt_tokens', prompt_tokens), ('completion_tokens', completion_tokens)]:
                value = number(usage.get(key))
                if value is not None:
                    target.append(value)

        errors = Counter(str(r.get('error_code') or 'UNKNOWN') for r in records if r.get('status') != 'success')
        n = len(records)
        row = {
            'model': label,
            'total': n,
            'success': len(successful),
            'success_rate_pct': round(100 * len(successful) / n, 2),
            'quality_passed': len(passed),
            'quality_rate_all_pct': round(100 * len(passed) / n, 2),
            'quality_rate_success_pct': round(100 * sum(r.get('quality_status') == 'passed' for r in successful) / len(successful), 2) if successful else '',
            'avg_latency_success_ms': mean(latency_ms),
            'median_latency_success_ms': median(latency_ms),
            'latency_samples': len(latency_ms),
            'avg_total_tokens_success': mean(token_totals),
            'avg_prompt_tokens_success': mean(prompt_tokens),
            'avg_completion_tokens_success': mean(completion_tokens),
            'token_usage_samples': len(token_totals),
            'errors': '; '.join(f'{key}: {count}' for key, count in sorted(errors.items())),
        }
        summary.append(row)

        for r in records:
            usage = r.get('token_usage') or {}
            usage = usage if isinstance(usage, dict) else {}
            details.append({
                'model_label': label,
                'question_id': r.get('question_id', ''),
                'provider': r.get('provider', ''),
                'model': r.get('model', ''),
                'status': r.get('status', ''),
                'quality_status': r.get('quality_status', ''),
                'error_code': r.get('error_code', ''),
                'latency_ms': r.get('latency', ''),
                'prompt_tokens': usage.get('prompt_tokens', ''),
                'completion_tokens': usage.get('completion_tokens', ''),
                'total_tokens': usage.get('total_tokens', ''),
            })

    summary_path = args.output_dir / 'benchmark-summary.csv'
    details_path = args.output_dir / 'benchmark-details.csv'
    write_csv(summary_path, summary, list(summary[0]))
    write_csv(details_path, details, list(details[0]))
    print(f'Đã đọc {len(details)} bản ghi từ {len(FILES)} mô hình.')
    print(f'Tổng hợp: {summary_path}')
    print(f'Chi tiết: {details_path}')
    print('\nMODEL | SUCCESS | QUALITY PASSED | AVG LATENCY (ms) | MEDIAN (ms) | ERRORS')
    for r in summary:
        print(f"{r['model']} | {r['success']}/{r['total']} | {r['quality_passed']}/{r['total']} | {r['avg_latency_success_ms']} | {r['median_latency_success_ms']} | {r['errors'] or '-'}")
    print('\nLưu ý: latency chỉ tính cho status=success; quality_rate_all_pct tính trên toàn bộ câu hỏi.')

if __name__ == '__main__':
    main()
