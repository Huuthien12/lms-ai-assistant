from curated_knowledge_bank import load_knowledge_bank, select_knowledge_entries


def test_bank_loads_all_curated_entries_and_functions_binding_is_current():
    bank = load_knowledge_bank()
    assert len(bank["entries"]) == 70
    source = bank["documents"][0]
    active = [{"document_id": "doc-1", "document_version_id": "v1",
               "source_sha256": source["sha256"], "status": "ACTIVE"}]
    entries = select_knowledge_entries(bank, "INT1339", active, "doc-1")
    assert entries
    assert all(entry["authorized_source"]["document_version_id"] == "v1" for entry in entries)
    assert any(entry["topic"] == "Functions" and entry["authorized_source"]["pdf_pages"] == [2, 3]
               for entry in entries)


def test_knowledge_selection_rejects_retired_unauthorized_and_hash_mismatch():
    bank = load_knowledge_bank()
    source = bank["documents"][0]
    base = {"document_id": "doc-1", "source_sha256": source["sha256"], "status": "ACTIVE"}
    assert select_knowledge_entries(bank, "INT2001", [base]) == []
    assert select_knowledge_entries(bank, "INT1339", [{**base, "status": "SUPERSEDED"}]) == []
    assert select_knowledge_entries(bank, "INT1339", [{**base, "source_sha256": "wrong"}]) == []
