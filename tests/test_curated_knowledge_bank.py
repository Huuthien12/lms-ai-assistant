from curated_knowledge_bank import load_knowledge_bank, select_knowledge_entries


def test_bank_loads_all_curated_entries_and_functions_binding_is_current():
    bank = load_knowledge_bank()
    assert len(bank["entries"]) >= 130
    source = bank["documents"][0]
    active = [{"document_id": "doc-1", "document_version_id": "v1",
               "source_sha256": source["sha256"], "status": "ACTIVE"}]
    entries = select_knowledge_entries(bank, "INT1339", active, "doc-1")
    assert entries
    assert all(entry["authorized_source"]["document_version_id"] == "v1" for entry in entries)
    assert any(entry["topic"] == "Functions" and entry["authorized_source"]["pdf_pages"] == [2, 3]
               for entry in entries)
    assert any(entry["id"] == "DT-KB-INT1339-01-012" for entry in entries)


def test_all_six_runtime_source_hashes_resolve_only_to_current_active_publications():
    bank = load_knowledge_bank()
    active = []
    for index, source in enumerate(bank["documents"], start=1):
        active.append({"document_id": f"active-{index}", "document_version_id": f"version-{index}",
                       "source_sha256": source["sha256"], "status": "ACTIVE"})
    for course in ("INT1339", "INT2001"):
        selected = select_knowledge_entries(bank, course, active)
        assert selected
        assert all(entry["course_code"] == course for entry in selected)
    # The Functions source is current only in INT1339 and must not authorize INT2001.
    functions_sha = next(item["sha256"] for item in bank["documents"] if item["id"] == "DOC-01")
    assert select_knowledge_entries(bank, "INT2001", [{"document_id": "foreign", "source_sha256": functions_sha,
        "status": "ACTIVE"}]) == []


def test_knowledge_selection_rejects_retired_unauthorized_and_hash_mismatch():
    bank = load_knowledge_bank()
    source = bank["documents"][0]
    base = {"document_id": "doc-1", "source_sha256": source["sha256"], "status": "ACTIVE"}
    assert select_knowledge_entries(bank, "INT2001", [base]) == []
    assert select_knowledge_entries(bank, "INT1339", [{**base, "status": "SUPERSEDED"}]) == []
    assert select_knowledge_entries(bank, "INT1339", [{**base, "source_sha256": "wrong"}]) == []
