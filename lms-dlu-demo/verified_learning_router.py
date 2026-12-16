"""One verified application flow into Quan's existing learning domains."""
from contextlib import asynccontextmanager
from dataclasses import asdict
import asyncio
import os
import re
import time
from typing import Literal
from uuid import uuid4
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import Response
from fastapi.routing import APIRoute
from fastapi.exceptions import RequestValidationError
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, field_validator
from backend.services.ai.quiz_service import QuizService, record_generation_stage, record_quiz_stage
from backend.services.ai.flashcard_service import FlashcardService
from backend.services.ai.explanation_service import ExplanationService
from backend.services.ai.grading_service import GradingService
from deeptutor_integration.auth_contracts import CourseAction
from deeptutor_integration.document_normalizer import DocumentNormalizer
from deeptutor_integration.errors import DeepTutorError
from deeptutor_integration.verified_publication import VerifiedPublicationService
from quiz_lifecycle import StartAttemptRequest, SubmittedAnswer
from learning_evidence import FlashcardRegistration, FlashcardReviewRequest
from verified_learning_repository import context_payload, restore_context
from verified_chat import verified_chat
from backend.services.ai.learning_context import LearningScope, VerifiedLearningContext
from personalized_learning import PersonalizedLearningService, order_study_tasks
from learning_generation import LearningGenerationService
from agent_evidence_policy import REVIEWED_ITEMS, approved_items_for_scope, approved_items_for_topic, course_catalog, resolve_topic
from curated_question_bank import load_curated_question_bank, select_curated_questions
from curated_flashcard_bank import (eligible_curated_flashcards, load_curated_flashcard_bank,
                                    scoped_flashcard_id, select_curated_flashcards)
from deeptutor_integration.moodle_publication import MoodlePublicationAdapter
from deeptutor_integration.auth_contracts import AuthContractError


class SafeLearningRoute(APIRoute):
    def get_route_handler(self):
        handler=super().get_route_handler()
        async def safe(request):
            kind=None
            if request.method == "POST":
                kind=("quiz" if request.url.path.endswith("/quizzes") else
                      "flashcard" if request.url.path.endswith(("/flashcards","/flashcard-decks")) else None)
            if kind:
                request.state.learning_kind=kind
                request.state.learning_correlation_id=uuid4().hex
                request.state.learning_started_at=time.monotonic()
            try: return await handler(request)
            except HTTPException: raise
            except AuthContractError as error: raise HTTPException(error.status_code,detail=error.public_payload()) from None
            except RequestValidationError:
                raise HTTPException(422,detail={"code":"invalid_request","message":"Learning request is invalid."}) from None
            except DeepTutorError as error: raise HTTPException(error.status_code,detail=error.as_dict()) from None
            except ValueError as error:
                code=str(error).split(":",1)[0]
                diagnostics=getattr(error,"diagnostics",{})
                if code=="INVALID_QUIZ_SCHEMA" and isinstance(diagnostics,dict):
                    reason=diagnostics.get("grounding_failure_reason")
                    if reason=="answer_span_mismatch": code="QUIZ_ANSWER_SPAN_MISMATCH"
                    elif reason: code="QUIZ_GROUNDING_FAILED"
                known={"artifact_not_found":404,"attempt_not_found":404,"quiz_not_found":404,
                       "already_submitted":409,"invalid_question":422,"invalid_option":422,"course_mismatch":403,
                       "idempotency_conflict":409,"learning_scope_forbidden":403,"flashcard_conflict":409,"flashcard_context_unavailable":409,
                       "learning_context_verifier_not_configured":503,"learning_context_rejected":409,"INVALID_LEARNING_CONTEXT":422,"persistence_failure":503,"mastery_not_found":404,
                       "INSUFFICIENT_GROUNDED_CONTEXT":409,"QUIZ_GENERATION_FAILED":502,
                       "reviewed_question_unavailable":409,"curated_source_unavailable":409,
                       "curated_question_unavailable":409,
                       "FLASHCARD_GENERATION_FAILED":502,"INVALID_QUIZ_SCHEMA":502,"INVALID_FLASHCARD_SCHEMA":502,
                       "QUIZ_GROUNDING_FAILED":422,"QUIZ_ANSWER_SPAN_MISMATCH":422,
                       "LEARNING_GENERATION_TIMEOUT":504,"LEARNING_PROVIDER_UNCONFIGURED":503,
                        "LEARNING_PROVIDER_UNAVAILABLE":503,"LEARNING_PROVIDER_REQUEST_TOO_LARGE":413,
                       "LEARNING_RATE_LIMITED":429,"invalid_chapter":422,"NO_NEW_FLASHCARDS":409}
                known.update({"attempt_not_submitted":409,"trusted_topic_mapping_unavailable":409,
                              "review_batch_lease_lost":409,"review_batch_not_found":404,
                              "invalid_flashcard":422,"invalid_plan_activity":422,
                              "plan_update_conflict":409})
                if kind:
                    record_generation_stage(kind,request.state.learning_correlation_id,
                        "failure_classification","failed",(time.monotonic()-request.state.learning_started_at)*1000,
                        error_code=code if code in known else "unclassified_value_error")
                status=known.get(code,503)
                if code not in known: code="learning_dependency_unavailable"
                detail={"code":code,"message":"Learning request could not be completed."}
                if code in {"QUIZ_GROUNDING_FAILED","QUIZ_ANSWER_SPAN_MISMATCH"}:
                    for key in ("requested_count","validated_count"):
                        value=diagnostics.get(key) if isinstance(diagnostics,dict) else None
                        if type(value) is int and value >= 0:
                            detail[key]=value
                if code in {"INVALID_QUIZ_SCHEMA","INVALID_FLASHCARD_SCHEMA"}:
                    requested=(diagnostics.get("requested_count") if isinstance(diagnostics,dict) else None)
                    validated=(diagnostics.get("validated_count") if isinstance(diagnostics,dict) else None)
                    generated=(diagnostics.get("generated_count") if isinstance(diagnostics,dict) else None)
                    requested=requested if type(requested) is int else getattr(error,"expected_count",None)
                    generated=generated if type(generated) is int else getattr(error,"actual_count",None)
                    validated=validated if type(validated) is int else 0
                    for key,value in (("requested_count",requested),("generated_count",generated),
                                      ("validated_count",validated)):
                        if type(value) is int and value >= 0:
                            detail[key]=value
                raise HTTPException(status,detail=detail) from None
            except Exception as error:
                if kind:
                    record_generation_stage(kind,request.state.learning_correlation_id,
                        "failure_classification","failed",(time.monotonic()-request.state.learning_started_at)*1000,
                        error_code=type(error).__name__)
                raise HTTPException(503,detail={"code":"learning_dependency_unavailable","message":"Learning dependency is unavailable."}) from None
            finally:
                if kind:
                    correlation_id=request.state.learning_correlation_id
                    started=request.state.learning_started_at
                    if not getattr(request.state,"learning_authorization_recorded",False):
                        record_generation_stage(kind,correlation_id,
                            "authorization_pre_generation" if kind=="quiz" else "authorization",
                            "failed",(time.monotonic()-started)*1000)
                    if not getattr(request.state,"learning_response_recorded",False):
                        record_generation_stage(kind,correlation_id,"response","failed",(time.monotonic()-started)*1000)
        return safe


class ChatInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    question: str=Field(min_length=1,max_length=8000)
    kb_name: str | None=None
    document_id: str | None=Field(default=None,min_length=1,max_length=200)
    @field_validator("question","kb_name","document_id")
    @classmethod
    def nonblank(cls,value):
        if value is not None:
            value=value.strip()
            if not value: raise ValueError("Value must not be blank.")
        return value


class GenerationInput(ChatInput):
    knowledge_id: str | None=Field(default=None,min_length=1,max_length=80)
    question: str=Field(default="Tạo nội dung ôn tập từ các kiến thức trọng tâm trong học liệu ACTIVE.",min_length=1,max_length=8000)
    topic: str | None=Field(default=None,min_length=1,max_length=256)
    count: int=Field(default=3,ge=1,le=20,strict=True)
    difficulty: Literal["easy","medium","hard","mixed"]="medium"
    scope_mode: Literal["course","chapter"]="course"
    chapter_id: str | None=Field(default=None,min_length=1,max_length=200)
    @field_validator("topic")
    @classmethod
    def topic_nonblank(cls,value):
        if value is None: return value
        value=value.strip()
        if not value: raise ValueError("Topic must not be blank.")
        return value

    @field_validator("chapter_id")
    @classmethod
    def chapter_nonblank(cls,value):
        return value.strip() if value is not None else value

    @property
    def selected_document_id(self):
        if self.scope_mode=="chapter":
            if not self.chapter_id: raise ValueError("invalid_chapter")
            return self.chapter_id
        if self.chapter_id is not None: raise ValueError("invalid_chapter")
        return None


class FlashcardDeckInput(BaseModel):
    knowledge_id: str | None=Field(default=None,min_length=1,max_length=80)
    model_config=ConfigDict(extra="forbid")
    count: int=Field(default=5,ge=1,le=20,strict=True)
    difficulty: Literal["easy","medium","hard","mixed"]="mixed"
    topic: str | None=Field(default=None,min_length=1,max_length=256)
    document_id: str | None=Field(default=None,min_length=1,max_length=200)
    @field_validator("topic","document_id")
    @classmethod
    def deck_filter_nonblank(cls,value):
        if value is not None:
            value=value.strip()
            if not value: raise ValueError("Filter must not be blank.")
        return value

class SubmissionInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    answers: list[SubmittedAnswer]=Field(default_factory=list)


class ReviewInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    rating: Literal["AGAIN","HARD","GOOD","EASY"]
    review_id: str=Field(min_length=1,max_length=64)


@asynccontextmanager
async def learning_context(publications,scope,question,*,deadline=None,document_id=None,reviewed_bindings=None):
    kwargs={"deadline":deadline}
    if document_id is not None: kwargs["document_id"]=document_id
    if reviewed_bindings:
        if document_id is not None and any(item[1]!=document_id for item in reviewed_bindings):
            raise DeepTutorError("reviewed_question_unavailable","No reviewed question is bound to the selected publication.",status_code=409)
        lease=publications.reviewed_page_context(scope,question,reviewed_bindings)
    else:
        lease=publications.context(scope,question,**kwargs)
    context=await run_in_threadpool(lease.__enter__)
    try:
        if not context.chunks: raise DeepTutorError("no_verified_context","No verified active context is available.",status_code=409)
        publications.revalidate(context)
        yield context
    finally: await run_in_threadpool(lease.__exit__,None,None,None)


def public_quiz(quiz,context,display_scope=None):
    public=QuizService.to_public_result({"questions":quiz["questions"]})
    for original,item in zip(quiz["questions"],public["questions"]): item["question_id"]=original["question_id"]
    result={"quiz_id":quiz["quiz_id"],"course_id":quiz["course_id"],"topic":quiz["topic"],
            **public,"context_id":context.context_id,"sources":VerifiedPublicationService.learning_context(context).source_metadata()}
    if isinstance(display_scope,dict) and display_scope.get("scope_mode") in {"chapter","course"}:
        result["scope_mode"]=display_scope["scope_mode"]
        if isinstance(display_scope.get("chapter_id"),str): result["chapter_id"]=display_scope["chapter_id"]
        if display_scope.get("assessment_mode") in {"reviewed", "practice"}:
            result["assessment_mode"]=display_scope["assessment_mode"]
        if display_scope.get("source_mode") == "curated_bank":
            result["source_mode"]="curated_bank"
    return result


def question_citations(question,citations):
    """Select only citations whose stable source ID was retained with this question."""
    question_metadata=question.get("source_metadata",[]) if isinstance(question,dict) else []
    if isinstance(question_metadata,dict): question_metadata=[question_metadata]
    source_ids={source.get("source_id") for source in question_metadata
                if isinstance(source,dict) and isinstance(source.get("source_id"),str)}
    return [source for source in citations
            if isinstance(source,dict) and source.get("source_id") in source_ids]


def display_document_title(value, fallback):
    title=value.strip() if isinstance(value,str) else ""
    if not title or title.casefold().startswith(("moodle:","resource:")) or title.isdigit(): return fallback
    return title


def generation_topic(request, publications, scope):
    """Use an optional legacy topic or a title derived from current ACTIVE publications."""
    if isinstance(request.topic,str) and request.topic.strip():
        return request.topic.strip()
    selected=request.selected_document_id
    documents=publications.documents(scope)
    if selected is not None:
        document=next((item for item in documents if item.get("document_id")==selected),None)
        filename=document.get("filename") if isinstance(document,dict) else None
        if isinstance(filename,str) and filename.strip():
            return os.path.splitext(filename.strip())[0][:256] or "Học liệu đã chọn"
        raise HTTPException(422,detail={"code":"invalid_chapter","message":"The selected active document is unavailable."})
    return "Kiến thức tổng hợp"


def learning_retrieval_query(course_id, topic, question):
    """Retrieve with the canonical topic label so aliases match Vietnamese sources."""
    if not isinstance(topic, str) or not topic.strip():
        return question
    resolved = resolve_topic(course_id, topic)
    entry = course_catalog(course_id).get(resolved[0]) if resolved else None
    if not entry:
        return f"{topic.strip()}\n{question}"
    title, _, aliases = entry
    terms = " ".join((title, *aliases))
    return f"{terms}\n{question}"


def quiz_retrieval_query(scope, request):
    """Build a grounded query from the authorized Moodle scope's canonical key."""
    return learning_retrieval_query(scope.course_key, request.topic, request.question)


def chapter_labels(documents):
    """Label only current verified documents; identifiers remain server-side."""
    labels={}; used=set()
    ordered=sorted(documents,key=lambda item:(0,int(item["document_id"])) if str(item.get("document_id","")).isdigit() else (1,str(item.get("document_id",""))))
    for index,document in enumerate(ordered,1):
        match=re.search(r"(?:chương|chuong)\s*(\d+)",str(document.get("filename", "")),re.I)
        label="Chương "+match.group(1) if match else f"Chương {index}"
        fallback=index
        while label in used:
            fallback+=1; label=f"Chương {fallback}"
        labels[document["document_id"]]=label; used.add(label)
    return labels


@asynccontextmanager
async def trusted_question_context(publications,access,scope,questions):
    """Issue one receipt covering only exact, persisted wrong-question bindings."""
    if isinstance(questions,dict): questions=[questions]
    if not isinstance(questions,list) or not questions:
        raise ValueError("trusted_topic_mapping_unavailable")
    required=set(); required_pages=set(); texts=[]
    for question in questions:
        provenance=question.get("trusted_provenance") if isinstance(question,dict) else None
        bindings=provenance.get("bindings") if isinstance(provenance,dict) and provenance.get("version")==1 else None
        if not isinstance(bindings,list) or not bindings:
            raise ValueError("trusted_topic_mapping_unavailable")
        bindings_set={(item.get("source_id"),item.get("chapter_id"),item.get("version"),item.get("content_hash"),item.get("page"))
                      for item in bindings if isinstance(item,dict)}
        question_text=question.get("question") if isinstance(question,dict) else None
        if (len(bindings_set)!=len(bindings)
                or any(not all(item[:4]) or (item[4] is not None and (type(item[4]) is not int or item[4]<1))
                       for item in bindings_set)
                or not isinstance(question_text,str) or not question_text.strip()):
            raise ValueError("trusted_topic_mapping_unavailable")
        if any(item[4] is not None for item in bindings_set):
            required_pages.update(bindings_set)
        else:
            required.update({item[:4] for item in bindings_set})
        texts.append(question_text)
    if required and required_pages:
        raise ValueError("trusted_topic_mapping_unavailable")
    all_bindings=required|{item[:4] for item in required_pages}
    chapters={item[1] for item in all_bindings}
    if len(chapters)!=1:
        raise ValueError("trusted_topic_mapping_unavailable")
    await run_in_threadpool(access.reauthorize,scope)
    lease=(publications.reviewed_page_context(scope,"\n".join(texts),required_pages) if required_pages
           else publications.provenance_context(scope,"\n".join(texts),required))
    try:
        context=await run_in_threadpool(lease.__enter__)
    except DeepTutorError as error:
        if error.status_code==409:
            raise ValueError("trusted_topic_mapping_unavailable") from None
        raise
    try:
        actual={(source.source_id,source.document_id,source.version,source.content_hash,source.page)
                for source in publications.learning_context(context).sources}
        expected=required_pages|{(*item,None) for item in required}
        if not expected <= actual:
            raise ValueError("trusted_topic_mapping_unavailable")
        yield context
    finally:
        await run_in_threadpool(lease.__exit__,None,None,None)


def create_verified_learning_router(authorizer,publications,repository,orchestrator,chat_service,recommendations,
                                    *,request_timeout_seconds=None,retrieval_timeout_seconds=None,
                                    persistence_reserve_seconds=None,plan_provider=None):
    router=APIRouter(prefix="/learning",tags=["verified-learning"],route_class=SafeLearningRoute)
    quizzes=QuizService(orchestrator); cards=FlashcardService(orchestrator); explanations=ExplanationService(orchestrator)
    grader=GradingService(); moodle=MoodlePublicationAdapter(publications)
    personalized=PersonalizedLearningService(repository.connect,repository,publications)
    request_timeout=float(request_timeout_seconds or os.getenv("LEARNING_REQUEST_TIMEOUT_SECONDS","150"))
    chat_history_lock=asyncio.Lock()
    chat_history_epochs={}
    retrieval_timeout=float(retrieval_timeout_seconds or os.getenv("LEARNING_RETRIEVAL_TIMEOUT_SECONDS","60"))
    persistence_reserve=float(persistence_reserve_seconds or os.getenv("LEARNING_PERSISTENCE_RESERVE_SECONDS","20"))
    if min(request_timeout,retrieval_timeout,persistence_reserve)<=0 or retrieval_timeout+persistence_reserve>=request_timeout:
        raise ValueError("Invalid learning timeout configuration")
    from curated_knowledge_bank import activity_bank
    curated_bank=load_curated_question_bank()
    try: curated_flashcard_bank=load_curated_flashcard_bank()
    except (OSError,ValueError,TypeError): curated_flashcard_bank={"flashcards":[]}

    async def generate_with_authority(access,context,kind,request,topic,correlation_id,deadline,timeout_seconds,
                                      existing_pairs=None,require_reviewed=False):
        failures=[]
        def validate(scope,learning):
            try: return publications.validate_learning_context(scope,learning,access)
            except Exception as error:
                failures.append(error); raise
        generation=LearningGenerationService(quizzes,cards,repository.quizzes,repository.evidence,context_validator=validate)
        learning=publications.learning_context(context)
        try:
            if kind=="quiz":
                return await generation.generate_quiz(learning.scope,learning,topic=topic,
                    question_count=request.count,difficulty=request.difficulty,correlation_id=correlation_id,
                    deadline=deadline,timeout_seconds=timeout_seconds,
                    require_topic_match=request.topic is not None,require_reviewed=require_reviewed)
            return await generation.generate_flashcards(learning.scope,learning,topic=topic,
                count=request.count,difficulty=request.difficulty,correlation_id=correlation_id,
                deadline=deadline,timeout_seconds=timeout_seconds,existing_pairs=existing_pairs,
                explicit_topic=request.topic)
        except ValueError:
            if failures: raise failures[-1]
            raise

    async def generate_curated_with_authority(access,context,items,request,correlation_id):
        failure=[]
        def validate(scope,learning):
            try: return publications.validate_learning_context(scope,learning,access)
            except Exception as error:
                failure.append(error); raise
        generation=LearningGenerationService(quizzes,cards,repository.quizzes,repository.evidence,
                                             context_validator=validate)
        learning=publications.learning_context(context)
        try:
            return await generation.generate_curated_quiz(
                learning.scope,learning,candidates=items,topic=request.topic,
                correlation_id=correlation_id,
                question_count=request.count,difficulty=request.difficulty)
        except ValueError:
            if failure: raise failure[-1]
            raise

    @asynccontextmanager
    async def curated_learning_context(access,scope,items):
        bindings={(item["source_binding"]["document_id"],
                   item["source_binding"]["document_version_id"],
                   item["source_binding"]["source_sha256"],
                   item["source_binding"]["pdf_page"]) for item in items}
        lease=publications.curated_page_context(
            scope,"\n".join(item["question"] for item in items),bindings)
        context=await run_in_threadpool(lease.__enter__)
        try:
            await run_in_threadpool(access.reauthorize,scope)
            publications.revalidate(context)
            yield context
        finally:
            await run_in_threadpool(lease.__exit__,None,None,None)

    def learning_scope(scope): return LearningScope(owner_id=scope.owner_ref,course_id=scope.course_key)
    def public_agent_profile(profile): return {key:value for key,value in profile.items() if key!="owner_ref"}
    def public_agent_plan(plan): return ({key:value for key,value in plan.items() if key!="owner_ref"}
                                         if plan is not None else None)

    @router.get("/courses/{course_id}/agent/profile")
    async def agent_profile(course_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        profile=await run_in_threadpool(personalized.profile,learning_scope(scope),publication_scope=scope)
        return public_agent_profile(profile)

    @router.get("/courses/{course_id}/agent/wrong-answers")
    async def agent_wrong_answers(course_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        profile=await run_in_threadpool(personalized.profile,learning_scope(scope),publication_scope=scope)
        return {"course_id":scope.course_key,"wrong_answers":profile["wrong_answers"]}

    @router.get("/courses/{course_id}/agent/weak-topics")
    async def agent_weak_topics(course_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        profile=await run_in_threadpool(personalized.profile,learning_scope(scope),publication_scope=scope)
        return {"course_id":scope.course_key,"weak_topics":profile["weak_topics"],
                "under_assessed_topics":profile["under_assessed_topics"]}

    @router.get("/courses/{course_id}/agent/materials")
    async def agent_materials(course_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        return {"course_id":scope.course_key,"materials":await run_in_threadpool(personalized.course_materials,scope)}

    @router.get("/courses/{course_id}/agent/plan")
    async def agent_current_plan(course_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        plan=await run_in_threadpool(personalized.current_plan,scope)
        return {"course_id":scope.course_key,"plan":public_agent_plan(plan)}

    @router.post("/courses/{course_id}/agent/plan")
    async def agent_create_plan(course_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        profile=await run_in_threadpool(personalized.profile,learning_scope(scope),publication_scope=scope)
        current=await run_in_threadpool(personalized.current_plan,scope)
        if current and current.get("status")=="active":
            return public_agent_plan(current)
        tasks=await run_in_threadpool(personalized.plan_tasks,scope,profile)
        tasks=await order_study_tasks(plan_provider,tasks)
        await run_in_threadpool(access.reauthorize,scope)
        plan=await run_in_threadpool(personalized.create_plan,scope,profile,tasks)
        return public_agent_plan(plan)

    @router.post("/courses/{course_id}/agent/plans/{plan_id}/evaluate")
    async def agent_evaluate_plan(course_id:str,plan_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        profile=await run_in_threadpool(personalized.profile,learning_scope(scope),publication_scope=scope)
        plan=await run_in_threadpool(personalized.evaluate_plan,scope,plan_id,profile)
        return public_agent_plan(plan)

    @router.post("/courses/{course_id}/agent/plans/{plan_id}/tasks/{task_id}/reviewed")
    async def agent_mark_material_reviewed(course_id:str,plan_id:str,task_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        profile=await run_in_threadpool(personalized.profile,learning_scope(scope),publication_scope=scope)
        plan=await run_in_threadpool(personalized.evaluate_plan,scope,plan_id,profile,
                                     reviewed_task_id=task_id)
        return public_agent_plan(plan)

    def saved_flashcard_pairs(scope):
        # shortcut: concurrent generation can race without a normalized DB key, add one in a future additive migration.
        pairs=set()
        for item in repository.list("flashcard",scope):
            card=repository.evidence.flashcard(item["artifact_id"],learning_scope(scope))
            pairs.add((" ".join(card["front_text"].casefold().split()),
                       " ".join(card["back_text"].casefold().split())))
        return pairs

    def normalized_flashcard_pair(card):
        return (" ".join(card.front_text.casefold().split())," ".join(card.back_text.casefold().split()))

    def verified_source_signature(context):
        sources=[]
        for source in context.sources:
            if source.provenance_status!="verified" or not all((source.source_id,source.document_id,source.version,source.content_hash)):
                return None
            sources.append((source.source_id,source.document_id,source.version,source.content_hash))
        return frozenset(sources) if sources else None

    def reusable_flashcards(scope):
        candidates={}
        for item in repository.list("flashcard",scope):
            card=FlashcardRegistration.model_validate(repository.evidence.flashcard(item["artifact_id"],learning_scope(scope)))
            signature=verified_source_signature(card.learning_context) if card.learning_context else None
            if signature:
                key=(normalized_flashcard_pair(card),signature)
                candidates[key]=card if key not in candidates else None
        return candidates

    async def owned_record(kind,identifier,access):
        artifact=await run_in_threadpool(repository.get,kind,identifier)
        access.require_owner(artifact["owner_ref"])
        scope=await run_in_threadpool(access.scope,artifact["course_id"])
        return artifact,scope

    async def owned(kind,identifier,access):
        artifact,scope=await owned_record(kind,identifier,access)
        context=restore_context(artifact["payload"]["context"])
        if context.scope!=scope: raise HTTPException(403,detail={"code":"context_scope_denied","message":"Context scope is not permitted."})
        return artifact,scope,context

    async def owned_attempt(identifier,access):
        attempt=await run_in_threadpool(repository.attempt,identifier)
        access.require_owner(attempt["owner_ref"])
        await run_in_threadpool(access.scope,attempt["course_id"])
        artifact,scope,context=await owned("quiz",attempt["quiz_id"],access)
        return attempt,scope,context

    @router.on_event("startup")
    def initialize(): repository.ensure_schema()

    @router.get("/courses/{course_id}/documents")
    def documents(course_id:str,access=Depends(authorizer)):
        scope=access.scope(course_id)
        published=publications.documents(scope)
        return {"course_id":scope.course_key,"resources":[],"publications":published}

    @router.get("/courses/{course_id}/documents/{document_id}/file")
    def read_document(course_id:str,document_id:str,access=Depends(authorizer)):
        source=moodle.read_active_document(access,course_id,document_id)
        is_pdf=source.mime_type.casefold()=="application/pdf" or source.filename.casefold().endswith(".pdf")
        disposition="inline" if is_pdf else "attachment"
        safe_name=quote(source.filename,safe="")
        return Response(source.content,media_type=source.mime_type,
            headers={"Content-Disposition":f"{disposition}; filename*=UTF-8''{safe_name}",
                     "Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

    @router.get("/courses/{course_id}/overview")
    def overview(course_id:str,access=Depends(authorizer)):
        """Course-scoped facts only; never expose another learner's activity."""
        scope=access.scope(course_id)
        can_manage_documents=False
        if access.boundary.capability_evidence is not None:
            try:
                access.scope(course_id,action=CourseAction.SYNC_COURSE_RESOURCE)
                can_manage_documents=True
            except HTTPException:
                pass
        return {"course_id":scope.course_key,
                "active_publication_count":len(publications.documents(scope)),
                "can_manage_documents":can_manage_documents}

    @router.get("/courses/{course_id}/resources")
    def resources(course_id:str,access=Depends(authorizer)):
        return {"resources":moodle.resources(access,course_id)}

    @router.post("/courses/{course_id}/sync")
    def sync_course(course_id:str,access=Depends(authorizer)): return moodle.sync(access,course_id)

    @router.post("/courses/{course_id}/documents/{resource_id}/sync")
    def sync(course_id:str,resource_id:str,access=Depends(authorizer)):
        return moodle.sync_document(access,course_id,resource_id)

    @router.delete("/courses/{course_id}/documents/{resource_id}")
    def delete_document(course_id:str,resource_id:str,access=Depends(authorizer)):
        scope=access.scope(course_id,action=CourseAction.SYNC_COURSE_RESOURCE)
        return publications.delete(scope,resource_id)

    @router.post("/courses/{course_id}/chat")
    async def chat(course_id:str,request:ChatInput,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id,request.kb_name)
        history_key=(scope.owner_ref,scope.course_key)
        async with chat_history_lock:
            request_epoch=chat_history_epochs.get(history_key,0)
        from knowledge_first_tutor import is_followup
        previous=None
        if is_followup(request.question):
            recent=await run_in_threadpool(repository.list,"chat",scope)
            if recent:
                previous=recent[-1]["payload"].get("response")
        response=await verified_chat(publications,access,request.question,scope.course_key,scope.kb_name,chat_service,
                                     document_id=request.document_id,knowledge_first=True,previous=previous)
        async with chat_history_lock:
            if chat_history_epochs.get(history_key,0)!=request_epoch:
                raise HTTPException(409,detail={"code":"chat_history_cleared","message":"Chat history was cleared while this response was processing."})
            await run_in_threadpool(repository.put,"chat",uuid4().hex,scope,{"question":request.question,"response":response})
        return response

    @router.get("/courses/{course_id}/history")
    def history(course_id:str,access=Depends(authorizer)):
        scope=access.scope(course_id)
        return {"history":[item["payload"] for item in repository.list("chat",scope)]}

    @router.delete("/courses/{course_id}/history")
    async def clear_history(course_id:str,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        history_key=(scope.owner_ref,scope.course_key)
        async with chat_history_lock:
            chat_history_epochs[history_key]=chat_history_epochs.get(history_key,0)+1
            await run_in_threadpool(repository.clear_history,scope)
        return {"status":"cleared"}

    @router.post("/courses/{course_id}/quizzes")
    async def generate_quiz(course_id:str,request:GenerationInput,http_request:Request,access=Depends(authorizer)):
        correlation_id=getattr(http_request.state,"learning_correlation_id",uuid4().hex)
        request_started=getattr(http_request.state,"learning_started_at",time.monotonic())
        deadline=request_started+request_timeout
        scope=await run_in_threadpool(access.scope,course_id,request.kb_name)
        topic=generation_topic(request,publications,scope)
        record_quiz_stage(correlation_id,"authorization_pre_generation","passed",(time.monotonic()-request_started)*1000)
        http_request.state.learning_authorization_recorded=True
        retrieval_started=time.monotonic(); retrieval_finished=False
        try:
            active_documents=publications.documents(scope)
            active_document_ids={item.get("document_id") for item in active_documents}
            active_document_bindings={item.get("document_id"):(item.get("document_version_id"),item.get("source_sha256"))
                                      for item in active_documents}
            reviewed_candidates=(approved_items_for_topic(scope.course_key,request.topic,request.difficulty)
                if request.topic else approved_items_for_scope(scope.course_key,request.difficulty,active_document_ids))
            reviewed_candidates=[item for item in reviewed_candidates
                                 if item.get("active_document_id") in active_document_ids
                                 and (item.get("active_source_version"),item.get("source_sha256"))
                                     ==active_document_bindings.get(item.get("active_document_id"))]
            reviewed_items=([item for item in reviewed_candidates
                             if item.get("active_document_id")==request.selected_document_id]
                            if request.selected_document_id is not None else reviewed_candidates)
            practice_bank=activity_bank(curated_bank,"questions",scope.course_key,active_documents,
                                        request.selected_document_id,request.topic,request.knowledge_id)
            if request.knowledge_id:
                reviewed_items=[]
            curated_items=[] if reviewed_items else select_curated_questions(
                practice_bank,scope.course_key,active_documents,None if request.knowledge_id else request.topic,request.difficulty,
                len(practice_bank["questions"]),request.selected_document_id)
            seen=set()
            if curated_items:
                seen=await run_in_threadpool(repository.quizzes.attempted_question_ids,
                                             scope.course_key,scope.owner_ref,None)
                curated_items.sort(key=lambda item:item["id"] in seen)
                curated_items=curated_items[:request.count]
            if reviewed_candidates and not reviewed_items and not curated_items:
                raise DeepTutorError("reviewed_question_unavailable",
                    "No reviewed question is bound to the selected publication.",status_code=409)
            if not reviewed_items and not curated_items:
                raise DeepTutorError("curated_question_unavailable",
                    "Hiện có 0 câu luyện tập phù hợp với học phần, học liệu, chủ đề và độ khó đã chọn.",
                    status_code=409)
            if reviewed_items:
                bindings={(item["active_source_id"],item["active_document_id"],item["active_source_version"],
                           item["active_source_content_hash"],item["page"]) for item in reviewed_items}
                retrieval_question="\n".join(item["question"]["question"] for item in reviewed_items)
                context_manager=learning_context(publications,scope,retrieval_question,reviewed_bindings=bindings)
            elif curated_items:
                context_manager=curated_learning_context(access,scope,curated_items)
            else:
                retrieval_question=quiz_retrieval_query(scope,request)
                context_manager=learning_context(publications,scope,retrieval_question,
                    document_id=request.selected_document_id,
                    deadline=min(deadline-persistence_reserve,retrieval_started+retrieval_timeout))
            async with context_manager as context:
                record_quiz_stage(correlation_id,
                    "active_page_manifest" if curated_items else "retrieval_context","passed",
                    (time.monotonic()-retrieval_started)*1000)
                retrieval_finished=True
                provider_timeout=deadline-time.monotonic()-persistence_reserve
                if provider_timeout<=0: raise ValueError("LEARNING_GENERATION_TIMEOUT")
                if curated_items:
                    generated=await generate_curated_with_authority(
                        access,context,curated_items,request,correlation_id)
                else:
                    generated=await generate_with_authority(access,context,"quiz",request,topic,correlation_id,
                                                            deadline,provider_timeout,require_reviewed=bool(reviewed_items))
                artifact_started=time.monotonic()
                record_quiz_stage(correlation_id,"artifact_persistence","started",0)
                try:
                    await run_in_threadpool(repository.put,"quiz",generated["quiz_id"],scope,{
                        "context":context_payload(context),
                        "quiz_display":{"scope_mode":request.scope_mode,"chapter_id":request.selected_document_id,
                                        "assessment_mode":generated["assessment_mode"],
                                        "source_mode":generated.get("source_mode")},
                    })
                except Exception:
                    record_quiz_stage(correlation_id,"artifact_persistence","failed",(time.monotonic()-artifact_started)*1000)
                    raise
                record_quiz_stage(correlation_id,"artifact_persistence","passed",(time.monotonic()-artifact_started)*1000)
                # Public projection comes from Quan, with stable IDs and no raw context.
                result={**generated,"topic":topic,"context_id":context.context_id,
                        "scope_mode":request.scope_mode,
                        "sources":publications.learning_context(context).source_metadata()}
                if seen:
                    for question in result.get("questions",[]):
                        if question["question_id"] in seen:
                            question["previously_attempted"]=True
                if request.selected_document_id is not None: result["chapter_id"]=request.selected_document_id
                record_quiz_stage(correlation_id,"response","passed",(time.monotonic()-request_started)*1000)
                http_request.state.learning_response_recorded=True
                return result
        except Exception:
            if not retrieval_finished:
                record_quiz_stage(correlation_id,"retrieval_context","failed",(time.monotonic()-retrieval_started)*1000)
            raise

    @router.get("/quizzes/{quiz_id}")
    async def quiz(quiz_id:str,access=Depends(authorizer)):
        artifact,_,context=await owned("quiz",quiz_id,access)
        quiz=await run_in_threadpool(repository.quizzes.quiz,quiz_id)
        return public_quiz(quiz,context,artifact["payload"].get("quiz_display"))

    @router.post("/quizzes/{quiz_id}/attempts")
    async def start(quiz_id:str,access=Depends(authorizer)):
        _,scope,_=await owned("quiz",quiz_id,access)
        return await run_in_threadpool(repository.quizzes.start,
            StartAttemptRequest(student_id=scope.owner_ref,course_id=scope.course_key,quiz_id=quiz_id))

    @router.post("/attempts/{attempt_id}/submit")
    async def submit(attempt_id:str,request:SubmissionInput,access=Depends(authorizer)):
        _,scope,_=await owned_attempt(attempt_id,access)
        return await run_in_threadpool(repository.quizzes.submit,attempt_id,[a.model_dump() for a in request.answers],grader,scope=learning_scope(scope))

    @router.get("/attempts/{attempt_id}/review")
    async def review(attempt_id:str,question_id:list[str] | None=Query(default=None),access=Depends(authorizer)):
        attempt,scope,context=await owned_attempt(attempt_id,access)
        if attempt["status"]!="SUBMITTED": raise HTTPException(409,detail={"code":"attempt_not_submitted","message":"Attempt is not submitted."})
        quiz=await run_in_threadpool(repository.quizzes.quiz,attempt["quiz_id"])
        answers=await run_in_threadpool(repository.answers,attempt_id)
        positions={q["question_id"]:(index,q) for index,q in enumerate(quiz["questions"],1)}
        answers.sort(key=lambda row:positions.get(row["question_id"],(len(positions)+1,None))[0])
        if question_id is not None:
            requested=set(question_id)
            answers=[answer for answer in answers if answer["question_id"] in requested]
        results=[]
        lease=publications.ledger._locked(); await run_in_threadpool(lease.__enter__)
        try:
            try:
                await run_in_threadpool(access.reauthorize,scope)
                publications.revalidate(context); active=True
            except DeepTutorError: active=False
            for answer in answers:
                item={**answer,"explanation_status":"publication_unavailable" if not active else "provider_unavailable"}
                number,question=positions.get(answer["question_id"],(None,None))
                item["question_number"]=number
                if active:
                    if question is None:
                        item["explanation_status"]="question_unavailable"
                        results.append(item)
                        continue
                    item["question"]=question["question"]
                    options={o["id"]:o["text"] for o in question["options"]}
                    item["correct_option_id"]=question["correct_option_id"]
                    item["correct_answer"]=options[question["correct_option_id"]]
                    question_sources=question_citations(question,context.citations())
                    approved=REVIEWED_ITEMS.get(question["question_id"])
                    if approved and scope.course_key=="INT1339":
                        original=approved["question"]
                        cited=[s for s in question_sources if s.get("source_id")==approved["active_source_id"]
                               and s.get("document_id")==approved["active_document_id"]
                               and s.get("document_version_id")==approved["active_source_version"]
                               and s.get("source_sha256")==approved["source_sha256"]]
                        if cited and all(original[k]==question[k] for k in ("question","options","correct_option_id")):
                            item.update(explanation_status="available",explanation=original["explanation"],
                                        sources=[{**s,"page":approved["page"]} for s in cited])
                            results.append(item)
                            continue
                    binding=question.get("curated_source_binding")
                    if (question.get("assessment_use")=="practice"
                            and question.get("review_status")=="pending_instructor_review"
                            and question.get("assessment_eligible") is False
                            and isinstance(binding,dict) and type(binding.get("page")) is int
                            and binding["page"]>0):
                        cited=[source for source in question_sources
                               if source.get("document_id")==binding.get("document_id")
                               and source.get("document_version_id")==binding.get("document_version_id")
                               and source.get("source_sha256")==binding.get("source_sha256")]
                        if not cited:
                            item["explanation_status"]="publication_unavailable"
                            results.append(item)
                            continue
                        text=(question.get("explanation") or "").strip()
                        item.update(explanation_status="available" if text else "explanation_unavailable",
                            explanation=text,
                            key_concept=question.get("curated_topic") or quiz["topic"],
                            sources=[{**source,"page":binding["page"]} for source in cited])
                        results.append(item)
                        continue
                    try:
                        explanation=await explanations.generate_explanation(question["question"],
                            options.get(answer["selected_option_id"]),options[question["correct_option_id"]],
                            answer_state=("unanswered" if answer["selected_option_id"] is None
                                          else "correct" if answer.get("correct") else "incorrect"),
                            context=context.text(),source_metadata=question_sources)
                        item.update(explanation_status="available",explanation=explanation["explanation"],
                                    key_concept=explanation["key_concept"],sources=explanation["sources"])
                    except ValueError as error:
                        item["sources"]=question_sources
                        code=str(error).split(":",1)[0]
                        item["explanation_status"]={
                            "LEARNING_RATE_LIMITED":"provider_rate_limited",
                            "LEARNING_PROVIDER_UNAVAILABLE":"provider_unavailable",
                            "LEARNING_GENERATION_TIMEOUT":"provider_timeout",
                        }.get(code,"provider_unavailable")
                results.append(item)
        finally: await run_in_threadpool(lease.__exit__,None,None,None)
        return {"attempt_id":attempt_id,"results":results}

    @router.post("/attempts/{attempt_id}/review-flashcards")
    async def review_flashcards(attempt_id:str,http_request:Request,access=Depends(authorizer)):
        attempt,scope,_=await owned_attempt(attempt_id,access)
        if attempt["status"]!="SUBMITTED":
            raise HTTPException(409,detail={"code":"attempt_not_submitted","message":"Attempt is not submitted."})
        answers=await run_in_threadpool(repository.answers,attempt_id)
        wrong={item["question_id"] for item in answers if not item["correct"]}
        if not wrong:
            return {"attempt_id":attempt_id,"status":"NO_REVIEW_NEEDED","flashcards":[]}
        quiz=await run_in_threadpool(repository.quizzes.quiz,attempt["quiz_id"])
        questions={item["question_id"]:item for item in quiz["questions"]}
        grouped={}
        for question_id in wrong:
            question=questions.get(question_id); provenance=question.get("trusted_provenance") if question else None
            bindings=provenance.get("bindings") if isinstance(provenance,dict) and provenance.get("version")==1 else None
            chapters={item.get("chapter_id") for item in bindings or [] if isinstance(item,dict) and item.get("chapter_id")}
            if not question or len(chapters)!=1:
                raise HTTPException(409,detail={"code":"trusted_topic_mapping_unavailable","message":"Review material is unavailable."})
            grouped.setdefault(next(iter(chapters)),[]).append(question)
        reservation=await run_in_threadpool(repository.reserve_review_batch,attempt_id,scope,{"chapters":sorted(grouped)})
        if reservation["status"]=="READY":
            return {"attempt_id":attempt_id,"batch_id":reservation["batch_id"],"status":"READY","flashcards":[]}
        if reservation["status"]=="PENDING" and not reservation.get("lease_id"):
            return {"attempt_id":attempt_id,"batch_id":reservation["batch_id"],"status":"PENDING","flashcards":[]}
        batch_cards=[]; reused_cards=[]; chapters={}; payloads={}; display_topics={}; wrong_question_ids={}; contexts={}
        reusable=await run_in_threadpool(reusable_flashcards,scope)
        selected={}
        generation=LearningGenerationService(quizzes,cards,repository.quizzes,repository.evidence,
            context_validator=lambda scoped,learning: publications.validate_learning_context(scoped,learning,access))
        try:
            for chapter,items in grouped.items():
                for item in items:
                    async with trusted_question_context(publications,access,scope,item) as context:
                        learning=VerifiedPublicationService.learning_context(context)
                        filename=next((source.filename for source in context.chunks if source.filename.strip()),None)
                        review_question={"question_id":item["question_id"],"question":item["question"],"explanation":item["explanation"]}
                        prepared=await generation.prepare_flashcards(learning.scope,learning,topic=chapter,count=1,difficulty="medium",
                            review_question=review_question,
                            correlation_id=getattr(http_request.state,"learning_correlation_id",uuid4().hex))
                        for card in prepared["_cards"]:
                            key=(normalized_flashcard_pair(card),verified_source_signature(learning))
                            selected_card=selected.get(key) or reusable.get(key) or card
                            if key not in selected:
                                selected[key]=selected_card
                                if selected_card is card:
                                    batch_cards.append(card)
                                else:
                                    reused_cards.append(selected_card)
                                chapters[selected_card.flashcard_id]=chapter
                                display_topics[selected_card.flashcard_id]=display_document_title(filename.rsplit(".",1)[0] if isinstance(filename,str) else None,"Ôn tập Quiz")
                                contexts[selected_card.flashcard_id]=context_payload(context)
                            wrong_question_ids.setdefault(selected_card.flashcard_id,[]).append(item["question_id"])
                            if selected_card is card:
                                payloads[card.flashcard_id]={"context":context_payload(context),"wrong_question_ids":wrong_question_ids[card.flashcard_id],"display_topic":display_topics[card.flashcard_id]}
            result=await run_in_threadpool(repository.publish_review_batch,reservation["batch_id"],reservation["lease_id"],scope,batch_cards,chapters,payloads,
                reused_cards=reused_cards,batch_provenance={"wrong_question_ids_by_card":wrong_question_ids,"contexts_by_card":contexts})
        except Exception:
            await run_in_threadpool(repository.fail_review_batch,reservation["batch_id"],reservation["lease_id"],scope)
            raise
        return {"attempt_id":attempt_id,"batch_id":result["batch_id"],"status":result["status"],"flashcards":[
            {"flashcard_id":card.flashcard_id,"front_text":card.front_text,"back_text":card.back_text,"topic":display_topics[card.flashcard_id]} for card in batch_cards+reused_cards]}

    @router.post("/courses/{course_id}/flashcards")
    async def generate_cards(course_id:str,request:GenerationInput,http_request:Request,access=Depends(authorizer)):
        correlation_id=getattr(http_request.state,"learning_correlation_id",uuid4().hex)
        request_started=getattr(http_request.state,"learning_started_at",time.monotonic())
        deadline=request_started+request_timeout
        scope=await run_in_threadpool(access.scope,course_id,request.kb_name)
        topic=generation_topic(request,publications,scope)
        record_generation_stage("flashcard",correlation_id,"authorization","passed",(time.monotonic()-request_started)*1000)
        http_request.state.learning_authorization_recorded=True
        retrieval_started=time.monotonic(); retrieval_finished=False
        try:
            async with learning_context(publications,scope,request.question,
                                        document_id=request.selected_document_id,
                                        deadline=min(deadline-persistence_reserve,retrieval_started+retrieval_timeout)) as context:
                record_generation_stage("flashcard",correlation_id,"retrieval","passed",(time.monotonic()-retrieval_started)*1000)
                retrieval_finished=True
                provider_timeout=deadline-time.monotonic()-persistence_reserve
                if provider_timeout<=0: raise ValueError("LEARNING_GENERATION_TIMEOUT")
                existing_pairs=await run_in_threadpool(saved_flashcard_pairs,scope)
                generated=await generate_with_authority(access,context,"flashcard",request,topic,correlation_id,
                    deadline,provider_timeout,existing_pairs)
                artifact_started=time.monotonic()
                record_generation_stage("flashcard",correlation_id,"artifact_persistence","started",0)
                try:
                    await run_in_threadpool(repository.put_many,"flashcard",
                        [(card["flashcard_id"],{"context":context_payload(context)}) for card in generated["flashcards"]],scope)
                except Exception:
                    record_generation_stage("flashcard",correlation_id,"artifact_persistence","failed",(time.monotonic()-artifact_started)*1000)
                    raise
                record_generation_stage("flashcard",correlation_id,"artifact_persistence","passed",(time.monotonic()-artifact_started)*1000)
                result={**generated,"sources":context.citations(),"context_id":context.context_id}
                record_generation_stage("flashcard",correlation_id,"response","passed",(time.monotonic()-request_started)*1000)
                http_request.state.learning_response_recorded=True
                return result
        except Exception:
            if not retrieval_finished:
                record_generation_stage("flashcard",correlation_id,"retrieval","failed",(time.monotonic()-retrieval_started)*1000)
            raise

    @router.post("/courses/{course_id}/flashcard-decks")
    async def select_flashcard_deck(course_id:str,request:FlashcardDeckInput,access=Depends(authorizer)):
        scope=await run_in_threadpool(access.scope,course_id)
        active_documents=publications.documents(scope)
        review_states=await run_in_threadpool(repository.curated_flashcard_review_states,scope)
        deck_bank=activity_bank(curated_flashcard_bank,"flashcards",scope.course_key,active_documents,
                                request.document_id,request.topic,request.knowledge_id)
        selected,available=select_curated_flashcards(
            deck_bank,scope.course_key,active_documents,None if request.knowledge_id else request.topic,
            request.difficulty,request.count,request.document_id,
            review_states)
        if not selected:
            topic_message=f" về chủ đề {request.topic}" if request.topic else ""
            raise HTTPException(409,detail={"code":"curated_flashcard_unavailable",
                "message":f"Hiện có 0 thẻ ôn tập phù hợp{topic_message} với học liệu ACTIVE và độ khó đã chọn. Hãy đổi bộ lọc."})
        learning_scope=LearningScope(owner_id=scope.owner_ref,course_id=scope.course_key)
        registrations=[]; payloads={}; projected=[]
        for item in selected:
            identifier=scoped_flashcard_id(scope.owner_ref,scope.course_key,item["id"])
            source=item["source_binding"]
            context=VerifiedLearningContext(scope=learning_scope,kb_id=scope.kb_name,
                retrieval_id=f"curated-flashcard:{item['id']}",
                text=f"Câu hỏi: {item['front']}\nĐáp án: {item['back']}")
            card=FlashcardRegistration(flashcard_id=identifier,course_id=scope.course_key,
                topic=item["topic"],front_text=item["front"],back_text=item["back"],
                owner_id=scope.owner_ref,learning_context=context)
            source_record={"curated_card_id":item["id"],"course_id":scope.course_key,
                "document_id":source["document_id"],"document_version_id":source["document_version_id"],
                "source_sha256":source["source_sha256"],
                "publication_artifact_sha256":source["publication_artifact_sha256"],
                "publication_status":"ACTIVE","filename":source["active_filename"],
                "pdf_page":source["pdf_page"],"page_text_sha256":source["pdf_page_text_sha256"],
                "page_evidence_kind":"verified_original_pdf_page",
                "difficulty":item["difficulty"],"review_status":"pending_instructor_review",
                "assessment_eligible":False}
            registrations.append(card)
            payloads[identifier]={"context":context.model_dump(exclude_none=True),"curated_source":source_record,
                "practice_only":True,"assessment_eligible":False}
            review_state=review_states.get(item["id"],{})
            latest_rating=review_state.get("rating")
            projected.append({"flashcard_id":identifier,"curated_card_id":item["id"],
                "front_text":item["front"],"back_text":item["back"],"topic":item["topic"],
                "difficulty":item["difficulty"],"review_status":"pending_instructor_review",
                "assessment_eligible":False,"source":{key:source_record[key] for key in
                    ("document_id","document_version_id","filename","pdf_page","source_sha256","page_evidence_kind")},
                "reviewed":latest_rating is not None,
                "needs_review":latest_rating in {None,"AGAIN","HARD"},"latest_rating":latest_rating})
        await run_in_threadpool(repository.persist_curated_flashcards,registrations,payloads,scope)
        return {"source_mode":"curated_bank","difficulty":request.difficulty,
            "requested_count":request.count,"available_count":available,
            "selected_count":len(projected),"assessment_eligible":False,
            "review_status":"pending_instructor_review","flashcards":projected}

    @router.get("/courses/{course_id}/flashcards")
    def list_cards(course_id:str,access=Depends(authorizer)):
        scope=access.scope(course_id)
        labels=chapter_labels(publications.documents(scope))
        active={item["document_id"]:item for item in publications.documents(scope)}
        result=[]
        for item in repository.list("flashcard",scope):
            payload=repository.get("flashcard",item["artifact_id"])["payload"]
            curated_source=payload.get("curated_source")
            if isinstance(curated_source,dict):
                publication=active.get(curated_source.get("document_id"))
                if (not publication or publication.get("document_version_id")!=curated_source.get("document_version_id")
                        or publication.get("source_sha256")!=curated_source.get("source_sha256")
                        or publication.get("artifact_sha256")!=curated_source.get("publication_artifact_sha256")):
                    continue
            card=repository.evidence.flashcard(item["artifact_id"],learning_scope(scope))
            result.append({key:card[key] for key in ("flashcard_id","front_text","back_text","topic")})
            if isinstance(curated_source,dict):
                result[-1].update({"curated_card_id":curated_source["curated_card_id"],
                    "difficulty":curated_source["difficulty"],"review_status":curated_source["review_status"],
                    "assessment_eligible":False,"source":{key:curated_source[key] for key in
                        ("document_id","document_version_id","filename","pdf_page","source_sha256","page_evidence_kind")}})
            if isinstance(payload.get("display_topic"),str): result[-1]["display_topic"]=payload["display_topic"]
            result[-1]["sources"]=card["learning_context"]["sources"] if card.get("learning_context") else []
            document_ids={source.get("document_id") for source in result[-1]["sources"]
                          if isinstance(source,dict) and source.get("document_id") in labels}
            if len(document_ids)==1: result[-1]["chapter_label"]=labels[document_ids.pop()]
            result[-1].update(repository.flashcard_review_state(item["artifact_id"],learning_scope(scope)))
        return {"flashcards":result}

    @router.post("/flashcards/{flashcard_id}/reviews")
    async def review_card(flashcard_id:str,request:ReviewInput,access=Depends(authorizer)):
        # Reviews require the authenticated owner/course binding, but they do
        # not consume a retrieval receipt. Curated cards store a compact,
        # source-bound VerifiedLearningContext instead of the retrieval receipt
        # used by generated artifacts.
        artifact,scope=await owned_record("flashcard",flashcard_id,access)
        source=artifact["payload"].get("curated_source")
        if source and not any(doc.get("status")=="ACTIVE"
                and doc.get("document_id")==source["document_id"]
                and doc.get("document_version_id")==source["document_version_id"]
                and doc.get("source_sha256")==source["source_sha256"]
                and doc.get("artifact_sha256")==source["publication_artifact_sha256"]
                for doc in await run_in_threadpool(publications.documents,scope)):
            raise HTTPException(409,detail={"code":"publication_unavailable",
                "message":"Nguồn thẻ không còn khả dụng. Vui lòng chọn lại bộ thẻ."})
        return await run_in_threadpool(repository.evidence.review,flashcard_id,
            FlashcardReviewRequest(student_id=scope.owner_ref,rating=request.rating,review_id=request.review_id),scope=learning_scope(scope))

    @router.get("/courses/{course_id}/progress")
    def progress(course_id:str,access=Depends(authorizer)):
        scope=access.scope(course_id)
        try: topics=repository.evidence.mastery_for(scope.owner_ref,scope.course_key)
        except ValueError as error:
            if str(error)!="mastery_not_found": raise
            topics=[]
        documents=publications.documents(scope)
        topics_by_document={item["topic"]:item for item in topics if isinstance(item.get("topic"),str)}
        ranked=recommendations.rank_rule_first(topics)
        recommendations_by_document={item["topic"]:item for item in ranked if isinstance(item.get("topic"),str)}
        review_counts,topic_review_counts=repository.evidence.document_review_counts(
            learning_scope(scope),publications.active_source_bindings(scope))
        projected=[]
        for document in documents:
            document_id=document["document_id"]
            mastery=topics_by_document.get(document_id)
            recommendation=recommendations_by_document.get(document_id)
            activity_count=(mastery.get("evidence_count",0) if mastery else 0)
            activity_count+=review_counts.get(document_id,0)-topic_review_counts.get(document_id,0)
            projected.append({"title":display_document_title(document.get("filename"),"Tài liệu đã xác minh"),
                              "mastery_score":mastery.get("mastery_score") if mastery else None,
                              "level":mastery.get("level") if mastery else None,
                              "confidence":mastery.get("confidence") if mastery else None,
                              "activity_count":activity_count,
                              "recommendation":recommendation})
        scored=[item for item in projected if isinstance(item["mastery_score"],(int,float)) and type(item["activity_count"]) is int and item["activity_count"]>0]
        overall=(sum(item["mastery_score"]*item["activity_count"] for item in scored)/sum(item["activity_count"] for item in scored)
                 if projected and len(scored)==len(projected) else None)
        summary={"accessible_document_count":len(projected),**repository.progress_counts(scope),
                 "overall_mastery":overall,
                 "documents_needing_review":[item["title"] for item in projected if item["level"] in {"WEAK","DEVELOPING"}]}
        # Rule recommendations use server evidence only; no extra generation or ML claim.
        return {"owner_ref":scope.owner_ref,"course_id":scope.course_key,"topics":topics,
                "recommendations":ranked,"summary":summary,"documents":projected,
                "mastery_model":"heuristic/rule-based",
                "mastery_policy":repository.evidence.mastery.policy_metadata()}

    @router.get("/courses/{course_id}/recommendations")
    def recommendation(course_id:str,access=Depends(authorizer)):
        scope=access.scope(course_id)
        try: topics=repository.evidence.mastery_for(scope.owner_ref,scope.course_key)
        except ValueError as error:
            if str(error)!="mastery_not_found": raise
            topics=[]
        return {"owner_ref":scope.owner_ref,"course_id":scope.course_key,
                "recommendations":recommendations.rank_rule_first(topics),
                "mastery_policy":repository.evidence.mastery.policy_metadata()}

    return router
