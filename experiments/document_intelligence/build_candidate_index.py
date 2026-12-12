"""Build and smoke-test an isolated FAISS index from quality-gated chunks."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import faiss
import numpy as np
import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
INDEX_DIR = ROOT / "candidate_index"
MODEL = "nomic-embed-text:latest"
OLLAMA = "http://127.0.0.1:11434/api/embed"

def embed(texts: list[str]) -> np.ndarray:
    response = requests.post(OLLAMA, json={"model": MODEL, "input": texts}, timeout=180)
    response.raise_for_status()
    vectors = np.asarray(response.json()["embeddings"], dtype="float32")
    if vectors.ndim != 2 or vectors.shape[0] != len(texts):
        raise ValueError("Unexpected embedding response shape")
    if vectors.shape[1] != 768:
        raise ValueError(f"Expected 768 dimensions, got {vectors.shape[1]}")
    faiss.normalize_L2(vectors)
    return vectors

def main() -> None:
    chunks = json.loads((OUT / "candidate_chunks.json").read_text(encoding="utf-8"))
    if not chunks:
        raise ValueError("No quality-gated chunks")
    for chunk in chunks:
        if not chunk.get("assessment_eligible") or not chunk.get("sha256") or not chunk.get("pages"):
            raise ValueError("Candidate chunk missing quality/provenance metadata")
    texts = [f"{c['topic']}\n{c['text']}" for c in chunks]
    vectors = embed(texts)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_DIR / "knowledge.faiss"))
    (INDEX_DIR / "metadata.json").write_text(json.dumps({
        "embedding_model": MODEL, "dimension": vectors.shape[1],
        "similarity": "cosine_via_normalized_inner_product", "count": len(chunks),
        "chunk_source_sha256": hashlib.sha256((OUT / "candidate_chunks.json").read_bytes()).hexdigest(),
        "chunks": chunks,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    checks = [
        ("hàm đệ quy factorial", "5.pdf", ("đệ quy", "factorial", "recursive")),
        ("Python String List Tuple Dictionary Set", "Chuong 2.pdf", ("string", "list", "tuple", "dictionaries", "sets")),
        ("vòng lặp while break continue", "Chuong 3.pdf", ("while", "break", "continue")),
    ]
    results = []
    for query, source, expected in checks:
        q = embed([query])
        scores, ids = index.search(q, min(5, len(chunks)))
        hits = []
        for score, idx in zip(scores[0], ids[0]):
            if idx < 0: continue
            c = chunks[int(idx)]
            hits.append({"score": float(score), "document": c["document"], "topic": c["topic"],
                         "pages": c["pages"], "text": c["text"][:350]})
        source_ok = any(h["document"] == source for h in hits)
        topic_text = " ".join((h["topic"] + " " + h["text"]).casefold() for h in hits if h["document"] == source)
        topic_terms_ok = sum(term in topic_text for term in expected) >= 1
        results.append({"query": query, "expected_document": source, "source_in_top5": source_ok,
                        "topic_term_match": topic_terms_ok, "hits": hits})
    (INDEX_DIR / "retrieval_smoke.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"model": MODEL, "dimension": vectors.shape[1], "chunks": len(chunks),
                      "retrieval_checks": [{k:v for k,v in r.items() if k != "hits"} for r in results]}, indent=2))

if __name__ == "__main__": main()
