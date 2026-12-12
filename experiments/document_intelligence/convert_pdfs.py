"""Reproducible local Docling conversion for the three verified course PDFs."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "docling-artifacts"
OUTPUTS = ROOT / "outputs"
SOURCES = Path(r"D:\DeepTuTor-verified\experiments\source_pdfs")
FILES = ("5.pdf", "Chuong 2.pdf", "Chuong 3.pdf")

for variable, directory in {
    "HF_HOME": ROOT / "hf", "HF_HUB_CACHE": ROOT / "hf_hub",
    "TORCH_HOME": ROOT / "torch", "PIP_CACHE_DIR": ROOT / "pip-cache",
    "XDG_CACHE_HOME": ROOT / "xdg", "DOCLING_ARTIFACTS_PATH": ARTIFACTS,
    "TEMP": ROOT / "temp", "TMP": ROOT / "temp",
}.items():
    directory.mkdir(parents=True, exist_ok=True)
    os.environ[variable] = str(directory)

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

OUTPUTS.mkdir(parents=True, exist_ok=True)
options = PdfPipelineOptions(
    artifacts_path=ARTIFACTS, do_ocr=True, do_table_structure=True,
    ocr_options=RapidOcrOptions(lang=["vi"], backend="onnxruntime", model_size="small"),
)
converter = DocumentConverter(format_options={
    InputFormat.PDF: PdfFormatOption(pipeline_options=options),
})
summary = []
for filename in FILES:
    source = SOURCES / filename
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    started = time.monotonic()
    result = converter.convert(source)
    document = result.document
    markdown = document.export_to_markdown()
    (OUTPUTS / f"{source.stem}.md").write_text(markdown, encoding="utf-8")
    units = []
    for item, _level in document.iterate_items():
        text = getattr(item, "text", None)
        if not text or not text.strip():
            continue
        provenance = getattr(item, "prov", None) or []
        units.append({
            "document": filename, "document_sha256": digest,
            "page": provenance[0].page_no if provenance else None,
            "type": type(item).__name__, "text": text,
        })
    (OUTPUTS / f"{source.stem}.units.json").write_text(
        json.dumps(units, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary.append({"file": filename, "sha256": digest, "markdown_chars": len(markdown),
                    "knowledge_units": len(units),
                    "seconds": round(time.monotonic() - started, 2)})
    print(summary[-1], flush=True)
(OUTPUTS / "conversion_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
)
