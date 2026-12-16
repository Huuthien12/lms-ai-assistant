"""Verified application context into Quan's existing chat service."""
from dataclasses import asdict
import json
import logging
import time
from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from backend.services.ai.grounded_chat import GroundedChatRequest, GroundedChatResponse, RetrievedContextItem
from deeptutor_integration.errors import DeepTutorError
from deeptutor_integration.verified_context import active_records
from curated_knowledge_bank import load_knowledge_bank, select_knowledge_entries
from knowledge_first_tutor import (protected_assessment, followup_entry, unsupported_detail, is_assessment_answer_request, match_knowledge_entry,
                                   readable_evidence, select_direct_excerpts)

logger = logging.getLogger(__name__)


def _routing(path, reason, started, *, model_calls, vector_search_calls, source_count):
    return {"path":path,"reason":reason,"total_latency_ms":round((time.monotonic()-started)*1000,2),
            "model_calls":model_calls,"vector_search_calls":vector_search_calls,"source_count":source_count}


def _knowledge_response(entry, course_id, kb_name, started, question):
    source=entry["authorized_source"]
    answer=entry["explanation"].strip()
    if ("example" in entry.get("supported_intents",[]) and entry.get("example")
            and (entry.get("include_example") or "example" in _requested_intents(question))):
        answer += "\n\nVí dụ\n\n" + entry["example"]["text"].strip()
    if unsupported_detail(question):
        answer += "\n\nTôi chỉ xác minh được phần khái niệm trên. Chi tiết bổ sung bạn hỏi chưa có đủ căn cứ trong phạm vi đã chọn."
    sources=[{"document_id":source["document_id"],"document_version_id":source.get("document_version_id"),
              "source_sha256":entry["source"]["sha256"],"title":source.get("title") or "Học liệu chính thức",
              "page":page,"verification_status":"VERIFIED_ACTIVE"}
             for page in source["pdf_pages"]]
    return {"status":"success","answer":answer,"course_id":course_id,"kb_name":kb_name,
            "sources":sources,"context_id":None,"knowledge_id":entry["id"],
            "ai":{"provider":"deterministic","model":"none","fallback_used":False,"provider_calls":0},
            "routing":_routing("A","knowledge_entry_match",started,model_calls=0,vector_search_calls=0,
                               source_count=len(sources))}


def _requested_intents(question):
    from knowledge_first_tutor import requested_intents
    return requested_intents(question)


def _active_documents_locked(publications, scope):
    return [{"document_id": record.document_id,
             "document_version_id": record.document_version_id,
             "filename": record.original_filename,
             "status": "ACTIVE",
             "source_sha256": record.source_sha256,
             "artifact_sha256": record.artifact_sha256,
             "resource_id": record.moodle_resource_id}
            for record in active_records(publications.ledger._state(), scope)]


def _scope_limit(scope, started):
    return {"status":"success","course_id":scope.course_key,"kb_name":scope.kb_name,
            "answer":"Tôi chưa xác minh được nội dung này trong phạm vi học liệu đã chọn. "
                     "Bạn có thể đổi tài liệu hoặc hỏi về một khái niệm trong bài.",
            "sources":[],"context_id":None,
            "ai":{"provider":"safe-fallback","model":"none","provider_calls":0,"fallback_used":True},
            "routing":_routing("no_evidence","outside_selected_evidence",started,
                               model_calls=0,vector_search_calls=0,source_count=0)}


def _refused_assessment_answer(course_id, kb_name, started):
    return {"status":"success","answer":"Tôi không thể cung cấp đáp án cho câu hỏi Quiz chưa nộp. "
            "Hãy hoàn thành Quiz trước, hoặc hỏi về khái niệm liên quan để được giải thích.",
            "course_id":course_id,"kb_name":kb_name,"sources":[],"context_id":None,
            "ai":{"provider":"deterministic","model":"none","fallback_used":False,"provider_calls":0},
            "routing":_routing("A","assessment_answer_privacy",started,model_calls=0,
                               vector_search_calls=0,source_count=0)}


async def verified_chat(publications, access, question, course_id, kb_name, chat, document_id=None,
                        *, knowledge_first=False, previous=None):
    started=time.monotonic()
    if not callable(getattr(access,"scope",None)):
        raise HTTPException(503,detail={"code":"authorization_not_configured","message":"Authorization is not configured."})
    scope=await run_in_threadpool(access.scope,course_id,kb_name)
    active_documents=[]
    if knowledge_first:
        if is_assessment_answer_request(question):
            await run_in_threadpool(access.reauthorize,scope)
            if protected_assessment(question):
                return _refused_assessment_answer(scope.course_key,scope.kb_name,started)
            return _scope_limit(scope,started)
        active_documents=await run_in_threadpool(publications.documents,scope)
        try:
            bank=load_knowledge_bank()
            entries=select_knowledge_entries(bank,scope.course_key,active_documents,document_id)
            match=match_knowledge_entry(question,entries) or followup_entry(previous or {},entries,question)
            if not match and (unsupported_detail(question) or
                    (document_id and match_knowledge_entry(question,select_knowledge_entries(
                        bank,scope.course_key,active_documents)))):
                await run_in_threadpool(access.reauthorize,scope)
                return _scope_limit(scope,started)
            if match:
                # Reauthorize and re-resolve ACTIVE state immediately before rendering.
                await run_in_threadpool(access.reauthorize,scope)
                guard=getattr(getattr(publications,"ledger",None),"_locked",None)
                if callable(guard):
                    with guard():
                        current=_active_documents_locked(publications,scope)
                        current_entries=select_knowledge_entries(bank,scope.course_key,current,document_id)
                        current_entry=next((item for item in current_entries if item["id"]==match["id"]
                            and item["authorized_source"].get("document_version_id")==
                                match["authorized_source"].get("document_version_id")),None)
                        if current_entry:
                            payload=_knowledge_response(current_entry,scope.course_key,scope.kb_name,started,question)
                        else:
                            payload=None
                else:
                    current=await run_in_threadpool(publications.documents,scope)
                    current_entries=select_knowledge_entries(bank,scope.course_key,current,document_id)
                    current_entry=next((item for item in current_entries if item["id"]==match["id"]
                        and item["authorized_source"].get("document_version_id")==
                            match["authorized_source"].get("document_version_id")),None)
                    payload=(_knowledge_response(current_entry,scope.course_key,scope.kb_name,started,question)
                             if current_entry else None)
                if payload:
                    logger.info("knowledge_first_tutor course=%s path=A total_ms=%.1f model_calls=0 vector_search_calls=0",
                                scope.course_key,payload["routing"]["total_latency_ms"])
                    return payload
                active_documents=current
        except (OSError,ValueError,TypeError,KeyError):
            # An invalid or unavailable curated bank must never broaden source access.
            pass
    lease=(publications.context(scope,question) if document_id is None
           else publications.context(scope,question,document_id=document_id))
    try:
        context=await run_in_threadpool(lease.__enter__)
    except DeepTutorError as error:
        raise HTTPException(error.status_code,detail=error.as_dict()) from None
    retrieval_ms=(time.monotonic()-started)*1000
    try:
        await run_in_threadpool(access.reauthorize,scope)
        publications.revalidate(context)
        if knowledge_first:
            direct=select_direct_excerpts(question,context.chunks)
            if direct:
                await run_in_threadpool(access.reauthorize,scope)
                citations={chunk.source_ref:chunk.citation() for chunk in direct}
                payload={"status":"success","answer":"Đoạn liên quan trong tài liệu:\n\n"+
                         "\n\n".join(chunk.content.strip() for chunk in direct),
                         "course_id":scope.course_key,"kb_name":scope.kb_name,
                         "sources":[citations[chunk.source_ref] for chunk in direct],
                         "context_id":context.context_id,
                         "ai":{"provider":"deterministic","model":"none","fallback_used":False,
                               "provider_calls":0},
                         "routing":_routing("B","direct_document_evidence",started,model_calls=0,
                             vector_search_calls=sum(1 for doc in active_documents
                                 if document_id is None or doc.get("document_id")==document_id),source_count=len(direct))}
                json.dumps(payload,allow_nan=False)
                logger.info("knowledge_first_tutor course=%s path=B total_ms=%.1f model_calls=0 vector_search_calls=%s",
                            scope.course_key,payload["routing"]["total_latency_ms"],
                            payload["routing"]["vector_search_calls"])
                return payload
        chunks=[c for c in context.chunks if not knowledge_first or readable_evidence(c.content)]
        if knowledge_first and context.chunks and not chunks:
            return {"status":"success","course_id":scope.course_key,"kb_name":scope.kb_name,
                    "answer":"Đoạn trích chưa đủ rõ để giải thích chính xác. Bạn có thể mở học liệu gốc hoặc hỏi về một khái niệm cụ thể.",
                    "sources":[],"context_id":None,"ai":{"provider":"safe-fallback","model":"none","provider_calls":0,"fallback_used":True},
                    "routing":_routing("no_evidence","unreliable_extraction",started,model_calls=0,
                                       vector_search_calls=len(active_documents) if document_id is None else 1,source_count=0)}
        response=await chat.chat(GroundedChatRequest(query=question,course_id=scope.course_key,kb_name=scope.kb_name,
            contexts=[RetrievedContextItem(text=c.content,source_id=c.source_ref,title=c.filename,score=c.score,
                        metadata={"page":c.page,"chunk_id":c.chunk_id,
                                  "document_version_id":c.document_version_id}) for c in chunks]))
        if (not isinstance(response,GroundedChatResponse) or response.status not in ("success","error")
            or not isinstance(response.answer,str) or response.course_id!=scope.course_key or response.kb_name!=scope.kb_name
            or not isinstance(response.ai,dict) or not isinstance(response.ai.get("provider"),str)
            or not isinstance(response.ai.get("model"),str) or type(response.ai.get("fallback_used")) is not bool):
            raise ValueError("invalid chat response")
        if response.status!="success": raise DeepTutorError("ai_provider_failure","AI provider could not generate a response.",status_code=502)
        await run_in_threadpool(access.reauthorize,scope)
        payload=asdict(response)
        # Use application-owned provenance only, in the same order as prompt sources.
        citations={c.source_ref:c.citation() for c in chunks}
        payload["sources"]=[citations[s["source_id"]] for s in response.sources]
        payload["context_id"]=context.context_id
        if knowledge_first:
            model_calls=response.ai.get("provider_calls")
            if type(model_calls) is not int or model_calls < 0:
                model_calls=0 if response.ai.get("provider")=="safe-fallback" else 1
            payload["routing"]=_routing("C" if context.chunks else "no_evidence",
                "synthesis_needed" if context.chunks else "no_verified_evidence",started,
                model_calls=model_calls,vector_search_calls=sum(1 for doc in active_documents
                    if document_id is None or doc.get("document_id")==document_id),
                source_count=len(payload["sources"]))
        json.dumps(payload,allow_nan=False)
        if knowledge_first:
            logger.info("knowledge_first_tutor course=%s path=%s total_ms=%.1f model_calls=%s vector_search_calls=%s",
                        scope.course_key,payload["routing"]["path"],payload["routing"]["total_latency_ms"],
                        payload["routing"]["model_calls"],payload["routing"]["vector_search_calls"])
        logger.info("verified_chat_timing course=%s retrieval_ms=%.1f total_ms=%.1f provider=%s fallback=%s",
                    scope.course_key, retrieval_ms, (time.monotonic()-started)*1000,
                    response.ai["provider"], response.ai["fallback_used"])
        return payload
    except DeepTutorError as error:
        raise HTTPException(error.status_code,detail=error.as_dict()) from None
    except HTTPException: raise
    except Exception:
        logger.exception("verified_chat_processing_failed")
        raise HTTPException(502,detail={"code":"ai_provider_failure","message":"AI provider could not generate a response."}) from None
    finally:
        await run_in_threadpool(lease.__exit__,None,None,None)
