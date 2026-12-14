"""Read-only test of the Agent demo's isolated runtime and current index files."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    sys.path.insert(0, str(root / "lms-dlu-demo"))
    sys.path.insert(0, str(root / "DeepTutor"))
    import fastapi  # noqa: F401
    import uvicorn  # noqa: F401
    import pyodbc  # noqa: F401
    from deeptutor_integration.config import DeepTutorConfig

    config = DeepTutorConfig.from_env(root)
    deep = Path(os.environ["DEEPTUTOR_DIR"]).resolve()
    runtime = Path(os.environ["DEEPTUTOR_RUNTIME_DIR"]).resolve()
    retrieval = Path(os.environ["DEEPTUTOR_HOME"]).resolve()
    uploads = Path(os.environ["LMS_UPLOAD_DIR"]).resolve()
    expected = {
        "deep": root / "DeepTutor",
        "runtime": root / "tmp" / "ui-backend-test-20261205" / "runtime",
        "retrieval": root / "tmp" / "ui-backend-test-20261205" / "retrieval",
        "uploads": root / "tmp" / "ui-backend-test-20261205" / "uploads",
    }
    paths_ok = (
        deep == expected["deep"]
        and runtime == expected["runtime"]
        and retrieval == expected["retrieval"]
        and uploads == expected["uploads"]
        and all(path == root or root in path.parents for path in (deep, runtime, retrieval, uploads))
        and config.deeptutor_dir.resolve() == deep
        and config.runtime_dir.resolve() == runtime
        and Path(config.python_executable).is_file()
        and uploads.is_dir()
    )

    ledger = runtime / "moodle-ingestion-ledger-v2.json"
    data = json.loads(ledger.read_text(encoding="utf-8"))
    records = data.get("records", {})
    records = records.values() if isinstance(records, dict) else records
    active = [
        record
        for record in records
        if record.get("course_id") == "INT1339" and record.get("lifecycle") == "ACTIVE"
    ]
    names: set[str] = set()
    indexes_ok = True
    for record in active:
        version = record.get("index_version") or "version-1"
        index_dir = (
            retrieval
            / "data"
            / "knowledge_bases"
            / str(record.get("provider_publication_ref"))
            / str(version)
        )
        files = ("docstore.json", "index_store.json", "default__vector_store.json", "meta.json")
        if all((index_dir / name).is_file() for name in files):
            names.add(record.get("original_filename"))
        else:
            indexes_ok = False
    expected_sources = {"Chuong 1.pdf", "Chuong 2.pdf", "Chuong 3.pdf"}
    result = {
        "isolated_paths": paths_ok,
        "active_indexes": indexes_ok,
        "active_sources": sorted(name for name in names if name),
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0 if paths_ok and indexes_ok and names >= expected_sources else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)[:400]}))
        sys.exit(2)
