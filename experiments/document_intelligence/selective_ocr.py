"""Reproduce targeted OCR supplement for verified course PDF pages."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = Path(r"D:\DeepTuTor-verified\experiments\source_pdfs")
OUT = ROOT / "outputs"
for key, name in {
    "HF_HOME": "hf", "HF_HUB_CACHE": "hf_hub", "TORCH_HOME": "torch",
    "PIP_CACHE_DIR": "pip-cache", "XDG_CACHE_HOME": "xdg",
    "DOCLING_ARTIFACTS_PATH": "docling-artifacts", "TEMP": "temp", "TMP": "temp",
}.items():
    path = ROOT / name
    path.mkdir(parents=True, exist_ok=True)
    os.environ[key] = str(path)

import cv2
import numpy as np
import pymupdf
from rapidocr import RapidOCR

PAGES = {
    "Chuong 2.pdf": [3, 11, 13, 14, 15, 16],
    "5.pdf": [9],
    "Chuong 3.pdf": [7, 11, 12],
}
OCR = RapidOCR(params={
    "Global.model_root_dir": str(ROOT / "docling-artifacts" / "RapidOcr"),
    "Rec.lang_type": "vi",
})
records = {}
for filename, pages in PAGES.items():
    path = SOURCES / filename
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    doc = pymupdf.open(path)
    records[filename] = []
    for page_no in pages:
        pix = doc[page_no - 1].get_pixmap(dpi=220, alpha=False)
        image = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        result = OCR(image)
        records[filename].append({
            "page": page_no, "source_sha256": digest,
            "texts": result.txts or [], "scores": result.scores or [],
        })
        print(f"{filename} page {page_no}: {len(result.txts or [])} lines", flush=True)
    doc.close()
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "selective_ocr.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
)
