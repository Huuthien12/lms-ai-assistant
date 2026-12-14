"""Application publication and ACTIVE-only retrieval over the existing engine."""
from contextlib import contextmanager
from hashlib import sha256
import json
from uuid import uuid4
from pathlib import Path
import logging
import time

logger=logging.getLogger(__name__)
from .contracts import DocumentInput
from .errors import DeepTutorError
from .full_source_adapter import DeepTutorFullSourceAdapter
from .moodle_ingestion_ledger import MoodleIngestionLedgerV2, LedgerV2Record, LedgerV2Lifecycle, ChunkManifestEntry
from .provenance_contracts import canonical_chunk_sha256, canonical_source_ref
from .verified_context import VerifiedChunk, active_records, verify_raw_chunks, build_context
from .service import DeepTutorService


class VerifiedPublicationService:
    def __init__(self, config, adapter=None):
        self.config=config
        self._receipts={}
        runtime=config.runtime_dir.resolve()
        if not runtime.is_relative_to(config.repository_root.resolve()):
            raise DeepTutorError("invalid_document","Publication runtime must be inside the workspace.",status_code=422)
        self.ledger=MoodleIngestionLedgerV2(runtime)
        self.publication_lock=MoodleIngestionLedgerV2(runtime / "publication-lock")
        self.adapter=adapter or DeepTutorFullSourceAdapter(config)
        self.materializer=DeepTutorService(config)

    def publish(self, scope, document):
        if document.course_id.strip().lower()!=scope.course_key.lower():
            raise DeepTutorError("course_access_denied","Document does not belong to the authorized course.",status_code=403)
        metadata=document.metadata
        if document.source=="moodle" and (metadata.get("moodle_namespace")!=scope.source_namespace or metadata.get("moodle_course_id")!=scope.moodle_course_id):
            raise DeepTutorError("source_scope_mismatch","Moodle source scope is invalid.",status_code=403)
        artifact=sha256(document.markdown.encode("utf-8")).hexdigest()
        if document.artifact_sha256 is not None and document.artifact_sha256!=artifact:
            raise DeepTutorError("invalid_document","Document artifact hash is invalid.",status_code=422)
        with self.publication_lock._locked():
            state=self.ledger.snapshot()
            existing=next((r for r in active_records(state,scope) if r.document_id==document.document_id
                           and r.source_sha256==document.sha256 and r.artifact_sha256==artifact
                           and r.normalizer_version==document.normalizer_version),None)
            if existing: return {"document_id":document.document_id,"document_version_id":existing.document_version_id,
                                 "kb_id":scope.kb_name,"status":"ACTIVE","action":"deduplicated"}
            version=uuid4().hex
            physical="vl-"+version
            record=LedgerV2Record(source_namespace=scope.source_namespace,moodle_course_id=scope.moodle_course_id,
                course_id=scope.course_key,kb_id=scope.kb_name,document_id=document.document_id,
                document_version_id=version,source_sha256=document.sha256,artifact_sha256=artifact,
                original_filename=document.original_filename,moodle_resource_id=metadata.get("moodle_resource_id"),
                source_version_hint=metadata.get("source_version_hint"),scope_version=metadata.get("scope_version"),normalizer_version=document.normalizer_version,
                index_provider="llamaindex",index_version="unpublished",lifecycle=LedgerV2Lifecycle.PENDING,
                created_at=self.ledger._now())
            self.ledger.create_pending(record)
            try:
                path=self.materializer._document_path(DocumentInput(course_id=scope.course_key,
                    document_id=sha256(document.document_id.encode()).hexdigest(),filename=version+".md",content=document.markdown))
                result=self.adapter.publish(physical,path)
                if (not isinstance(result,dict) or result.get("provider")!="llamaindex"
                    or result.get("publication_ref")!=physical or not isinstance(result.get("index_version"),str)
                    or not result["index_version"].strip() or not isinstance(result.get("chunks"),list)):
                    raise DeepTutorError("invalid_publication","Full-source publication evidence is invalid.",status_code=502)
                manifest=tuple(ChunkManifestEntry(chunk_id=c["chunk_id"],
                    source_ref=canonical_source_ref(scope.kb_name,version,c["chunk_id"]),
                    content_sha256=canonical_chunk_sha256(c["content"])) for c in result["chunks"])
                self.ledger.publish_replacement(record,physical,manifest,index_version=result["index_version"],
                    retire_document_ids=(str(metadata["moodle_resource_id"]),) if document.source=="moodle" and metadata.get("moodle_resource_id") else ())
                logger.info("publication_active",extra={"course_key":scope.course_key,"kb_name":scope.kb_name,"document_version_id":version})
            except Exception as error:
                self.ledger.mark_failed(record,"publication_failed")
                if isinstance(error,DeepTutorError): raise
                raise DeepTutorError("invalid_publication","Full-source publication could not be completed.",status_code=502) from None
        return {"document_id":document.document_id,"document_version_id":version,
                "kb_id":scope.kb_name,"status":"ACTIVE","action":"published"}

    def delete(self, scope, document_id):
        with self.publication_lock._locked():
            count=self.ledger.delete_document(scope.source_namespace,scope.course_key,scope.kb_name,document_id)
        return {"document_id":document_id,"status":"DELETED","retired_versions":count}

    def documents(self, scope):
        return [{"document_id":r.document_id,"document_version_id":r.document_version_id,
                 "filename":r.original_filename,"status":"ACTIVE","source_sha256":r.source_sha256,
                 "artifact_sha256":r.artifact_sha256,"resource_id":r.moodle_resource_id}
                for r in active_records(self.ledger.snapshot(),scope)]

    def active_source_bindings(self, scope):
        """Return exact chunk bindings for current ACTIVE versions in this scope."""
        return {
            record.document_id: {
                (chunk.source_ref, record.document_version_id, chunk.content_sha256)
                for chunk in record.chunk_manifest
            }
            for record in active_records(self.ledger.snapshot(),scope)
        }

    @contextmanager
    def context(self, scope, question, *, deadline=None, document_id=None):
        # Hold the existing OS ledger lock through the consumer's provider call.
        # Successful update/delete cannot retire a source while a prompt uses it.
        with self.ledger._locked():
            records=active_records(self.ledger._state(),scope)
            if document_id is not None:
                records=[record for record in records if record.document_id==document_id]
                if not records:
                    raise DeepTutorError("invalid_chapter","The selected chapter is not an active publication.",status_code=422)
            chunks=[]
            for record in records:
                remaining=None if deadline is None else deadline-time.monotonic()
                if remaining is not None and remaining <= 0:
                    raise DeepTutorError("retrieval_timeout","Verified retrieval timed out.",status_code=504)
                try:
                    raw=(self.adapter.retrieve(record.provider_publication_ref,question)
                         if remaining is None else self.adapter.retrieve(
                             record.provider_publication_ref,question,timeout_seconds=remaining))
                except DeepTutorError: raise
                except Exception:
                    raise DeepTutorError("raw_retrieval_unavailable","Full-source retrieval could not be completed.",status_code=502) from None
                chunks.extend(verify_raw_chunks(record,scope,raw))
            context=build_context(scope,question,chunks)
            logger.info("verified_context",extra={"owner_ref":scope.owner_ref,"course_key":scope.course_key,"kb_name":scope.kb_name,"context_id":context.context_id,"chunk_count":len(context.chunks)})
            self._receipts[context.context_id]=context
            try: yield context
            finally: self._receipts.pop(context.context_id,None)

    @contextmanager
    def reviewed_page_context(self, scope, question, bindings):
        """Resolve pinned operator-approved PDF-page evidence against ACTIVE versions."""
        if not isinstance(question,str) or not question.strip() or not isinstance(bindings,set) or not bindings:
            raise DeepTutorError("invalid_provenance","Reviewed page provenance is invalid.",status_code=409)
        bank_path=self.config.repository_root/"lms-dlu-demo"/"int1339_reviewed_question_bank.json"
        try:
            bank=json.loads(bank_path.read_text(encoding="utf-8"))
            approval=bank.get("approval",{})
            items=bank.get("items",[])
        except (OSError,ValueError,TypeError):
            raise DeepTutorError("invalid_provenance","Reviewed page evidence is unavailable.",status_code=409) from None
        if (bank.get("course_id")!="INT1339" or approval.get("status")!="approved"
                or approval.get("reviewer")!="Luong Huu Thien" or approval.get("date")!="2026-12-13"
                or len(items)!=17 or scope.course_key!="INT1339"):
            raise DeepTutorError("invalid_provenance","Reviewed page evidence is not approved for this scope.",status_code=409)
        by_source={item.get("active_source_id"):item for item in items if isinstance(item,dict)}
        selected=[]
        with self.ledger._locked():
            records=active_records(self.ledger._state(),scope)
            for source_id,document_id,version,content_hash,page in bindings:
                item=by_source.get(source_id)
                if not item or (item.get("active_document_id"),item.get("active_source_version"),
                                item.get("active_source_content_hash"),item.get("page"))!=(document_id,version,content_hash,page):
                    raise DeepTutorError("invalid_provenance","Reviewed source binding is invalid.",status_code=409)
                text=item.get("source_evidence_text")
                if not isinstance(text,str) or not text.strip() or sha256(text.encode("utf-8")).hexdigest()!=content_hash:
                    raise DeepTutorError("invalid_provenance","Reviewed source fingerprint is invalid.",status_code=409)
                fingerprint=sha256(json.dumps([item.get("source_sha256"),item.get("page"),item.get("slide"),text],
                    ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()
                if fingerprint!=item.get("source_evidence_fingerprint"):
                    raise DeepTutorError("invalid_provenance","Reviewed page fingerprint is invalid.",status_code=409)
                matches=[record for record in records if record.document_id==document_id
                         and record.document_version_id==version and record.source_sha256==item.get("source_sha256")]
                if len(matches)!=1:
                    raise DeepTutorError("inactive_context","Reviewed PDF source is not currently ACTIVE.",status_code=409)
                record=matches[0]
                try:
                    kb,source_version,chunk_id=json.loads(source_id[len("ssv1:"):])
                    canonical=canonical_source_ref(kb,source_version,chunk_id)
                except Exception:
                    raise DeepTutorError("invalid_provenance","Reviewed source ID is invalid.",status_code=409) from None
                if kb!=scope.kb_name or source_version!=version or canonical!=source_id:
                    raise DeepTutorError("invalid_provenance","Reviewed source ID is invalid.",status_code=409)
                selected.append(VerifiedChunk(
                    document_id=document_id,document_version_id=version,source_sha256=record.source_sha256,
                    artifact_sha256=record.artifact_sha256,chunk_id=chunk_id,source_ref=source_id,
                    content_sha256=content_hash,content=text,filename=record.original_filename or "Document",
                    publication_ref=record.provider_publication_ref,index_version=record.index_version,page=page))
            context=build_context(scope,question,selected)
            self._receipts[context.context_id]=context
            try: yield context
            finally: self._receipts.pop(context.context_id,None)

    def reviewed_page_binding_is_active(self, scope, binding):
        """Revalidate one persisted approved-page binding before using it in a plan."""
        if not isinstance(binding,tuple) or len(binding)!=5:
            return False
        try:
            with self.reviewed_page_context(scope,"Validating an approved learning-page source",{binding}):
                return True
        except DeepTutorError:
            return False

    @contextmanager
    def provenance_context(self, scope, question, bindings):
        """Resolve only exact, currently ACTIVE provenance-bound source chunks."""
        if not isinstance(question,str) or not question.strip() or not isinstance(bindings,set) or not bindings:
            raise DeepTutorError("invalid_provenance","Trusted provenance is invalid.",status_code=409)
        with self.ledger._locked():
            records=active_records(self.ledger._state(),scope)
            expected=set(bindings); selected=[]
            by_record={}
            for source_id,document_id,version,content_hash in expected:
                matches=[record for record in records if record.document_id==document_id
                         and record.document_version_id==version
                         and any(chunk.source_ref==source_id and chunk.content_sha256==content_hash
                                 for chunk in record.chunk_manifest)]
                if len(matches)!=1:
                    raise DeepTutorError("inactive_context","Trusted source is not currently ACTIVE.",status_code=409)
                by_record.setdefault(matches[0],set()).add((source_id,document_id,version,content_hash))
            for record,required in by_record.items():
                try:
                    raw=self.adapter.manifest(record.provider_publication_ref)
                except DeepTutorError:
                    raise
                except Exception:
                    raise DeepTutorError("raw_retrieval_unavailable","Full-source runtime is unavailable.",status_code=502) from None
                available={(chunk.source_ref,chunk.document_id,chunk.document_version_id,chunk.content_sha256):chunk
                           for chunk in verify_raw_chunks(record,scope,raw)}
                if not required <= set(available):
                    raise DeepTutorError("inactive_context","Trusted source is not currently ACTIVE.",status_code=409)
                selected.extend(available[item] for item in required)
            context=build_context(scope,question,selected)
            actual={(chunk.source_ref,chunk.document_id,chunk.document_version_id,chunk.content_sha256)
                    for chunk in context.chunks}
            if actual!=expected:
                raise DeepTutorError("provenance_context_too_large","Trusted source context is unavailable.",status_code=409)
            self._receipts[context.context_id]=context
            try: yield context
            finally: self._receipts.pop(context.context_id,None)

    @contextmanager
    def curated_page_context(self, scope, question, bindings):
        """Resolve curated question pages from ACTIVE manifests without vector retrieval."""
        if not isinstance(question,str) or not question.strip() or not isinstance(bindings,set) or not bindings:
            raise DeepTutorError("invalid_provenance","Curated page provenance is invalid.",status_code=409)
        selected_by_source={}
        with self.ledger._locked():
            records=active_records(self.ledger._state(),scope)
            manifests={}
            for document_id,version,source_sha256,page in bindings:
                if type(page) is not int or page < 1:
                    raise DeepTutorError("invalid_provenance","Curated PDF page is invalid.",status_code=409)
                matches=[record for record in records if record.document_id==document_id
                         and record.document_version_id==version and record.source_sha256==source_sha256]
                if len(matches)!=1:
                    raise DeepTutorError("inactive_context","Curated PDF source is not currently ACTIVE.",status_code=409)
                record=matches[0]
                if record not in manifests:
                    try:
                        raw=self.adapter.manifest(record.provider_publication_ref)
                    except DeepTutorError:
                        raise
                    except Exception:
                        raise DeepTutorError("raw_retrieval_unavailable","Active source manifest is unavailable.",status_code=502) from None
                    manifests[record]=verify_raw_chunks(record,scope,raw)
                matches=[chunk for chunk in manifests[record] if str(chunk.page) == str(page)]
                if not matches and manifests[record] and all(chunk.page is None for chunk in manifests[record]):
                    # These existing ACTIVE indexes omit per-chunk page metadata.
                    # The question's PDF page is independently bound by its exact
                    # source hash; retain one real chunk ID from that same version.
                    matches=[sorted(manifests[record],key=lambda chunk:chunk.chunk_id)[0]]
                if not matches:
                    raise DeepTutorError("invalid_provenance","Curated PDF page has no verified indexed source.",status_code=409)
                for chunk in matches:
                    selected_by_source[chunk.source_ref]=chunk
            context=build_context(scope,question,list(selected_by_source.values()))
            if not context.chunks:
                raise DeepTutorError("invalid_provenance","Curated PDF page evidence is unavailable.",status_code=409)
            self._receipts[context.context_id]=context
            try: yield context
            finally: self._receipts.pop(context.context_id,None)

    @staticmethod
    def learning_context(context):
        from backend.services.ai.learning_context import LearningScope,LearningSource,VerifiedLearningContext
        return VerifiedLearningContext(scope=LearningScope(owner_id=context.scope.owner_ref,course_id=context.scope.course_key),
            kb_id=context.scope.kb_name,retrieval_id=context.context_id,text=context.text(),sources=tuple(
                LearningSource(source_id=c.source_ref,chunk_id=c.chunk_id,document_id=c.document_id,
                    version=c.document_version_id,content_hash=c.content_sha256,page=c.page,
                    provenance_status="verified") for c in context.chunks))

    def validate_learning_context(self, scope, context, access):
        issued=self._receipts.get(context.retrieval_id)
        if issued is None or self.learning_context(issued)!=context or context.scope!=scope:
            raise DeepTutorError("unissued_context","Learning context receipt is invalid.",status_code=409)
        access.reauthorize(issued.scope)
        self.revalidate(issued)
        return True

    def revalidate(self, context):
        records=active_records(self.ledger._state(),context.scope)
        for chunk in context.chunks:
            if chunk.chunk_id.startswith("reviewed-page-v1-"):
                try:
                    bank=json.loads((self.config.repository_root/"lms-dlu-demo"/"int1339_reviewed_question_bank.json").read_text(encoding="utf-8"))
                    approved=next(item for item in bank.get("items",[]) if item.get("active_source_id")==chunk.source_ref)
                except (OSError,ValueError,TypeError,StopIteration):
                    raise DeepTutorError("inactive_context","Reviewed PDF page evidence is no longer available.",status_code=409) from None
                if (approved.get("active_document_id")!=chunk.document_id
                        or approved.get("active_source_version")!=chunk.document_version_id
                        or approved.get("active_source_content_hash")!=chunk.content_sha256
                        or approved.get("page")!=chunk.page
                        or approved.get("source_sha256")!=chunk.source_sha256
                        or approved.get("source_evidence_text")!=chunk.content
                        or canonical_chunk_sha256(chunk.content)!=chunk.content_sha256):
                    raise DeepTutorError("inactive_context","Reviewed PDF page evidence changed.",status_code=409)
                if sum(1 for r in records if r.document_id==chunk.document_id
                       and r.document_version_id==chunk.document_version_id
                       and r.source_sha256==chunk.source_sha256)!=1:
                    raise DeepTutorError("inactive_context","Reviewed PDF source is no longer ACTIVE.",status_code=409)
                continue
            matching=[r for r in records if r.document_id==chunk.document_id
                      and r.document_version_id==chunk.document_version_id and r.source_sha256==chunk.source_sha256
                      and r.artifact_sha256==chunk.artifact_sha256 and r.index_version==chunk.index_version
                      and r.provider_publication_ref==chunk.publication_ref
                      and any(c.chunk_id==chunk.chunk_id and c.source_ref==chunk.source_ref
                              and c.content_sha256==canonical_chunk_sha256(chunk.content) for c in r.chunk_manifest)]
            if len(matching)!=1:
                raise DeepTutorError("inactive_context","Learning context is no longer active.",status_code=409)
