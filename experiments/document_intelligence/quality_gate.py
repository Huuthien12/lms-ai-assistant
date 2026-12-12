"""Conservative, provenance-preserving gate for Phase 1 candidate evidence.

OCR is retained for review. It is not promoted to assessment evidence solely on
confidence; its text must independently meet completeness and structure checks.
"""
from __future__ import annotations

import ast
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
DOCS = {
    "5.pdf": ("5.units.json", "Chuong 1.pdf", "ca8c653f984996165c0e2991e68877b9a3ece8f2dc7054ca8f1e01a28597546f"),
    "Chuong 2.pdf": ("Chuong 2.units.json", "Chuong 2.pdf", "3242e55e071e9291e0a76a3650c699e65f3ce0f8dbbb9bdb19433c75a9703e8e"),
    "Chuong 3.pdf": ("Chuong 3.units.json", "Chuong 3.pdf", "b8e6bee59f8a078ee221b8a992c223e961841c894e3386219c94198ce1dd96ce"),
}
PLACEHOLDERS = {"<!-- image -->", "image", "figure", "table", "|", "•", "▪", "■"}
INCOMPLETE_END = re.compile(r"(?:\b(?:là|và|hoặc|của|trong|với|để|nếu|thì|the|a|an|of|and|or|to|with))\s*[,:;.-]*$", re.I)
CODE = re.compile(r"^(?:\s{2,}|(?:def |class |if |elif |else:|for |while |try:|except|return\b|print\(|import |from |\w+\s*=)|[\w.]+\([^)]*\))")
NON_ASSESSMENT_SECTION = re.compile(r"^(?:mục tiêu|bài(?: tập| thực hành|\s+\d)|ví dụ\s*:?|trong ví dụ|hướng dẫn\s*:?)\b", re.I)

def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).casefold()
    return " ".join(re.findall(r"[\w]+", s, flags=re.UNICODE))

def complete(s: str) -> bool:
    words = re.findall(r"[^\W\d_][\w'-]*", s, flags=re.UNICODE)
    if len(words) < 5 or len(s) < 24 or INCOMPLETE_END.search(s):
        return False
    return bool(re.search(r"[.!?。]|[:：]\s*\S|\b(?:is|are|means|refers|returns|là|gồm|bao gồm|được gọi)\b", s, re.I))

def classify(text: str, element_type: str) -> str:
    if element_type == "CodeItem" or CODE.match(text): return "code"
    if element_type == "SectionHeaderItem": return "topic_heading"
    if re.search(r"(?:định nghĩa|là|means|defined as|refers to|khái niệm)", text, re.I): return "definition"
    if re.search(r"(?:ví dụ|example|output|kết quả)", text, re.I): return "example_or_output"
    return "explanation"

def main() -> None:
    native, rejected, review = [], [], []
    for document, (filename, publication, digest) in DOCS.items():
        items = json.loads((OUT / filename).read_text(encoding="utf-8"))
        heading = "Unclassified topic"
        for item in items:
            text = str(item.get("text") or "").strip()
            page = item.get("page")
            if not text or text.casefold() in PLACEHOLDERS or re.fullmatch(r"\d{1,3}(?:/\d{4})?", text):
                rejected.append({"document": document, "publication_name": publication, "publication_id": None, "sha256": digest, "page": page, "text": text, "reason": "empty_or_decorative"})
                continue
            typ = item.get("type", "text")
            if typ == "SectionHeaderItem": heading = text
            record = {"document": document, "publication_name": publication, "publication_id": None, "sha256": digest,
                      "page": page, "topic": heading, "content_type": classify(text, typ),
                      "extraction": "docling_native", "text": text, "assessment_eligible": False}
            if record["content_type"] == "code":
                try: ast.parse(text)
                except (SyntaxError, ValueError, TypeError):
                    record["quality_flags"] = ["code_fragment_or_indentation_unverified"]
                    review.append(record); continue
                record["quality_flags"] = ["syntax_valid_only_semantics_unverified"]
                review.append(record); continue
            if not complete(text):
                record["quality_flags"] = ["possibly_fragmentary_or_heading"]
                if record["content_type"] == "topic_heading": rejected.append(record)
                else: review.append(record)
                continue
            record["assessment_eligible"] = (
                record["content_type"] in {"definition", "explanation"}
                and not NON_ASSESSMENT_SECTION.search(heading.strip())
            )
            native.append(record)

    # OCR is explicitly a review corpus: deduplicate against native text and
    # retain page/topic/model confidence without treating confidence as truth.
    native_keys = {norm(x["text"]) for x in native}
    ocr = json.loads((OUT / "selective_ocr.units.json").read_text(encoding="utf-8"))["units"]
    seen_ocr = set()
    for item in ocr:
        text = str(item.get("text", "")).strip(); key = norm(text)
        if not key or key in native_keys or key in seen_ocr:
            continue
        seen_ocr.add(key)
        flags = ["ocr_requires_source_review"]
        if not complete(text): flags.append("fragment_or_nonprose")
        if CODE.match(text): flags.append("code_fragment_indentation_unverified")
        publication = DOCS[item["source_document"]][1]
        review.append({"document": item["source_document"], "publication_name": publication, "publication_id": None,
                       "sha256": item["source_sha256"], "page": item["pdf_page"],
                       "topic": item["topic"], "content_type": "ocr_line",
                       "extraction": item["extraction_method"], "confidence": item["confidence"],
                       "text": text, "assessment_eligible": False, "quality_flags": flags})
    # Source-reviewed units are a first-class, generalizable quality-gate input:
    # promote only records carrying human review status and valid provenance.
    reviewed = json.loads((OUT / "source_reviewed_units.json").read_text(encoding="utf-8"))["units"]
    for item in reviewed:
        if item.get("review_status") != "human_verified" or item.get("sha256") != DOCS[item["document"]][2]:
            raise ValueError(f"Review/provenance check failed: {item.get('document')} page {item.get('page')}")
        if not isinstance(item.get("page"), int) or not item.get("topic") or not complete(item["text"]):
            raise ValueError(f"Incomplete reviewed unit: {item.get('document')} page {item.get('page')}")
        if norm(item["text"]) in {norm(x["text"]) for x in native}:
            continue
        native.append({"document":item["document"], "publication_name":item["publication_name"],
                       "publication_id":None, "sha256":item["sha256"], "page":item["page"],
                       "slide":item["slide"], "topic":item["topic"],
                       "content_type":item["content_type"], "extraction":"visual_source_review",
                       "review_status":"human_verified", "text":item["text"],
                       "assessment_eligible":True, "quality_flags":[]})
    (OUT / "quality_gate.json").write_text(json.dumps({"version": 1, "accepted_native": native,
        "review_required": review, "rejected": rejected}, ensure_ascii=False, indent=2), encoding="utf-8")

    # Topic-local, bounded semantic chunks retain all source identifiers/pages.
    chunks = []
    grouped = defaultdict(list)
    for unit in native:
        if unit["assessment_eligible"]: grouped[(unit["document"], unit["topic"])].append(unit)
    for (doc, topic), units in grouped.items():
        batch = []; length = 0
        for unit in units:
            if batch and length + len(unit["text"]) > 1200:
                chunks.append(make_chunk(doc, topic, batch)); batch=[]; length=0
            batch.append(unit); length += len(unit["text"])
        if batch: chunks.append(make_chunk(doc, topic, batch))
    (OUT / "candidate_chunks.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"accepted_native":len(native), "review_required":len(review),
                      "rejected":len(rejected), "candidate_chunks":len(chunks)}, indent=2))

def make_chunk(doc: str, topic: str, units: list[dict]) -> dict:
    return {"document":doc, "publication_name":DOCS[doc][1], "publication_id":None, "sha256":units[0]["sha256"],
            "topic":topic, "pages":sorted({u["page"] for u in units if isinstance(u["page"], int)}),
            "unit_count":len(units), "text":"\n\n".join(u["text"] for u in units),
            "assessment_eligible":True}

if __name__ == "__main__": main()
