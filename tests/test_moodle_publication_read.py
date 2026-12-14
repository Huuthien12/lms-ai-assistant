from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from deeptutor_integration.contracts import AuthorizedCourseScope, SourceDocument
from deeptutor_integration.errors import DeepTutorError
from deeptutor_integration.moodle_ingestion_ledger import LedgerV2Lifecycle
from deeptutor_integration.moodle_publication import MoodlePublicationAdapter


def setup_reader(content=b"%PDF-1.7\nsource"):
    source_hash=sha256(content).hexdigest()
    scope=AuthorizedCourseScope(101,"INT1339","int1339-python","owner","https://moodle.test")
    record=SimpleNamespace(
        lifecycle=LedgerV2Lifecycle.ACTIVE,source_namespace=scope.source_namespace,
        moodle_course_id=101,course_id="INT1339",kb_id="int1339-python",
        document_id="moodle:source",source_sha256=source_hash,
        original_filename="Chapter.pdf",moodle_resource_id=7,
    )
    snapshot=SimpleNamespace(records={"active":record})
    publications=SimpleNamespace(ledger=SimpleNamespace(snapshot=lambda:snapshot))
    source=SourceDocument(document_id=record.document_id,course_id="INT1339",
        filename="Chapter.pdf",mime_type="application/pdf",source="moodle",content=content,
        metadata={"moodle_namespace":scope.source_namespace,"moodle_course_id":101,"moodle_resource_id":7})
    boundary=SimpleNamespace(download_readable=Mock(return_value=source))
    access=SimpleNamespace(scope=Mock(return_value=scope),reauthorize=Mock(return_value=scope),
        boundary=boundary,_token="server-only")
    adapter=MoodlePublicationAdapter.__new__(MoodlePublicationAdapter)
    adapter.publications=publications
    return adapter,access,record,boundary


def test_active_material_read_returns_original_bytes_after_query_authorization():
    service,access,record,boundary=setup_reader()
    result=service.read_active_document(access,"INT1339",record.document_id)
    assert result.content==b"%PDF-1.7\nsource"
    boundary.download_readable.assert_called_once_with("server-only",101,record.document_id)
    access.reauthorize.assert_called_once()


def test_retired_or_unknown_material_is_not_downloaded():
    service,access,record,boundary=setup_reader()
    record.lifecycle=LedgerV2Lifecycle.SUPERSEDED
    with pytest.raises(DeepTutorError) as error:
        service.read_active_document(access,"INT1339",record.document_id)
    assert error.value.code=="document_not_found"
    boundary.download_readable.assert_not_called()


def test_changed_original_file_fails_closed():
    service,access,record,boundary=setup_reader()
    boundary.download_readable.return_value=SourceDocument(document_id=record.document_id,
        course_id="INT1339",filename="Chapter.pdf",mime_type="application/pdf",source="moodle",
        content=b"%PDF-1.7\ntampered",metadata={"moodle_namespace":access.scope.return_value.source_namespace,
        "moodle_course_id":101,"moodle_resource_id":7})
    with pytest.raises(DeepTutorError) as error:
        service.read_active_document(access,"INT1339",record.document_id)
    assert error.value.code=="source_version_mismatch"
