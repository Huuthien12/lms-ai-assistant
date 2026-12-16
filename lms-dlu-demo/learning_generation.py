"""Generation/persistence adapter for Thiện's verified retrieval caller.

Never expose VerifiedLearningContext as a client request model. Call only after
the shared guard and verified retrieval have succeeded. No arbitrary KB search
or provider payload is exposed to the integration caller.
"""
import uuid
import time
import asyncio
import re

from backend.services.ai.learning_context import LearningScope, VerifiedLearningContext
from backend.services.ai.quiz_service import record_generation_stage, record_quiz_stage, schema_log_fields
from backend.services.ai.quiz_service import QuizService
from quiz_lifecycle import QuizDefinitionRequest
from learning_evidence import FlashcardRegistration
from agent_evidence_policy import course_catalog, label_key, resolve_topic
from reviewed_assessment import select_reviewed_questions


def named_method(topic):
    """Identify an explicitly named Python method in a learner's topic."""
    if not topic:
        return None
    quoted = re.search(r"`([A-Za-z_]\w*)(?:\([^)]*\))?`",topic)
    named = re.search(r"\b(?:phương thức|method)\s+([A-Za-z_]\w*)\b",topic,re.IGNORECASE)
    call = re.search(r"\b([A-Za-z_]\w*)\(\)", topic)
    match = quoted or named or call
    return match.group(1) if match else None


def flashcard_matches_target(card, course_id, topic):
    content = card["front_text"] + " " + card["back_text"]
    method = named_method(topic)
    if method:
        return bool(re.search(rf"(?<!\w){re.escape(method)}(?!\w)", content, re.IGNORECASE))
    resolved = resolve_topic(course_id, topic) if topic else None
    entry = course_catalog(course_id).get(resolved[0]) if resolved else None
    if not entry:
        return True
    title, _, aliases = entry
    text = label_key(content)
    return any(re.search(rf"(?<!\w){re.escape(label_key(name))}(?!\w)", text)
               for name in (title, *aliases))


class LearningGenerationService:
    def __init__(self, quiz_service, flashcard_service, quizzes, evidence, *, context_validator=None):
        self.quiz_service, self.flashcard_service = quiz_service, flashcard_service
        self.quizzes, self.evidence = quizzes, evidence
        self.context_validator = context_validator

    async def _context(self, scope: LearningScope, context: VerifiedLearningContext):
        if not isinstance(scope, LearningScope) or not isinstance(context, VerifiedLearningContext):
            raise ValueError("INVALID_LEARNING_CONTEXT")
        scope.require(context.scope.owner_id, context.scope.course_id)
        if not context.sources:
            raise ValueError("INSUFFICIENT_GROUNDED_CONTEXT")
        # Shape/type/flags cannot establish trust. The shared integration layer
        # must revalidate its receipt, active sources and current authorization.
        if self.context_validator is None:
            raise ValueError("learning_context_verifier_not_configured")
        try:
            accepted = await asyncio.to_thread(self.context_validator,scope,context)
        except Exception:
            raise ValueError("learning_context_rejected") from None
        if accepted is not True:
            raise ValueError("learning_context_rejected")

    @staticmethod
    def _may_schema_retry(kind, error, remaining):
        expected="INVALID_QUIZ_SCHEMA" if kind=="quiz" else "INVALID_FLASHCARD_SCHEMA"
        diagnostics=getattr(error,"diagnostics",{})
        return (str(error).split(":",1)[0] == expected and remaining > 0
                and not diagnostics.get("generation_attempts_exhausted")
                and not diagnostics.get("grounding_failure_reason"))

    async def _generate_with_schema_retry(self, kind, generate, correlation_id,
                                          timeout_seconds, kwargs):
        started=time.monotonic()
        try:
            return await asyncio.wait_for(generate(**kwargs),timeout_seconds)
        except asyncio.TimeoutError:
            raise ValueError("LEARNING_GENERATION_TIMEOUT") from None
        except ValueError as error:
            code=str(error).split(":",1)[0]
            elapsed=time.monotonic()-started
            remaining=(timeout_seconds-elapsed if timeout_seconds is not None else 0)
            if not self._may_schema_retry(kind,error,remaining):
                raise
            record_generation_stage(kind,correlation_id,"schema_retry","started",0,
                                    attempt=2,**schema_log_fields(error))
            kwargs={**kwargs,"timeout_seconds":remaining}
            if kind=="flashcard":
                category=getattr(error,"category",None)
                field=getattr(error,"field",None)
                if category=="provider_response":
                    kwargs["regeneration_feedback"]=(
                        "Return one complete JSON object matching the required flashcards schema; "
                        "do not include Markdown or text outside JSON."
                    )
                elif category=="quality" and field=="front_text":
                    kwargs["regeneration_feedback"]=(
                        "Every front_text must be a distinct, standalone Vietnamese learner question "
                        "ending with a question mark, not a title or fragment."
                    )
                elif category=="quality" and field=="back_text":
                    kwargs["regeneration_feedback"]=(
                        "Each back_text must directly answer the question in complete sentences "
                        "and must not end with an unfinished introduction."
                    )
                elif category is not None:
                    kwargs["regeneration_feedback"]=(
                        "Return exactly the requested number of distinct grounded cards with all required fields."
                    )
            retry_started=time.monotonic()
            try:
                result=await asyncio.wait_for(generate(**kwargs),remaining)
            except asyncio.TimeoutError:
                record_generation_stage(kind,correlation_id,"schema_retry","failed",
                                        (time.monotonic()-retry_started)*1000,attempt=2)
                raise ValueError("LEARNING_GENERATION_TIMEOUT") from None
            except Exception:
                record_generation_stage(kind,correlation_id,"schema_retry","failed",
                                        (time.monotonic()-retry_started)*1000,attempt=2)
                raise
            record_generation_stage(kind,correlation_id,"schema_retry","passed",
                                    (time.monotonic()-retry_started)*1000,attempt=2)
            return result

    async def generate_quiz(self, scope: LearningScope, context: VerifiedLearningContext,
                            *, topic: str, question_count: int, difficulty: str,
                            correlation_id: str | None = None, timeout_seconds: float | None = None,
                            deadline: float | None = None, temperature: float = 0,
                            max_tokens: int = 2048, require_topic_match: bool = True,
                            require_reviewed: bool = False):
        await self._context(scope, context)
        correlation_id = correlation_id or uuid.uuid4().hex
        started = time.monotonic()
        reviewed = []
        resolved = resolve_topic(scope.course_id, topic) if require_topic_match else None
        topic_entry = course_catalog(scope.course_id).get(resolved[0]) if resolved else None
        try:
            catalog=course_catalog(scope.course_id)
            if topic_entry or not require_topic_match:
                labels=([topic_entry[0],*topic_entry[2]] if topic_entry else
                        list(dict.fromkeys(label for title,_,aliases in catalog.values() for label in (title,*aliases))))
                definitions = await asyncio.wait_for(asyncio.to_thread(
                    self.quizzes.assessment_candidates, scope.course_id, tuple(labels), difficulty,
                ), timeout_seconds)
                attempted_method=getattr(self.quizzes,"attempted_question_ids",None)
                attempted=(await asyncio.to_thread(attempted_method,scope.course_id,scope.owner_id,tuple(labels))
                           if callable(attempted_method) else set())
                reviewed = select_reviewed_questions(definitions, context, topic if require_topic_match else None,
                                                     question_count, difficulty, attempted)
            if reviewed:
                internal = {"questions": reviewed}
            else:
                if require_reviewed:
                    raise ValueError("reviewed_question_unavailable")
                remaining = None if timeout_seconds is None else timeout_seconds - (time.monotonic() - started)
                if remaining is not None and remaining <= 0:
                    raise ValueError("LEARNING_GENERATION_TIMEOUT")
                internal = await self._generate_with_schema_retry(
                    "quiz", self.quiz_service.generate_grounded_quiz, correlation_id,
                    remaining, dict(
                        topic=topic, question_count=question_count, difficulty=difficulty,
                        question_types=["mcq"], retrieved_context=context.text,
                        source_metadata=context.source_metadata(), client_facing=False,
                        correlation_id=correlation_id, temperature=temperature, max_tokens=max_tokens,
                        **({} if require_topic_match else {"require_topic_match": False}),
                        **({"timeout_seconds": remaining} if remaining is not None else {}),
                    ),
                )
                for question in internal["questions"]:
                    question["assessment_use"] = "practice"
        except asyncio.TimeoutError:
            record_quiz_stage(correlation_id, "persistence", "not_reached", 0)
            raise ValueError("LEARNING_GENERATION_TIMEOUT") from None
        except Exception:
            record_quiz_stage(correlation_id, "persistence", "not_reached", 0)
            raise
        for question in internal["questions"]:
            # Approved bank items carry a stable ID so distinct-question mastery
            # cannot be inflated by reusing the same item in another attempt.
            if not question.get("question_id"):
                question["question_id"] = str(uuid.uuid4())
        quiz_id = str(uuid.uuid4())
        if deadline is not None and time.monotonic() >= deadline:
            record_quiz_stage(correlation_id,"persistence","not_reached",0)
            raise ValueError("LEARNING_GENERATION_TIMEOUT")
        await self._context(scope, context)
        if deadline is not None and time.monotonic() >= deadline:
            record_quiz_stage(correlation_id,"persistence","not_reached",0)
            raise ValueError("LEARNING_GENERATION_TIMEOUT")
        persistence_started = time.monotonic()
        record_quiz_stage(correlation_id, "persistence", "started", 0)
        try:
            await asyncio.to_thread(self.quizzes.save_quiz,QuizDefinitionRequest(
                quiz_id=quiz_id, course_id=scope.course_id, topic=topic,
                difficulty=difficulty, questions=internal["questions"], learning_context=context,
            ))
        except Exception:
            record_quiz_stage(
                correlation_id, "persistence", "failed",
                (time.monotonic() - persistence_started) * 1000)
            raise
        record_quiz_stage(
            correlation_id, "persistence", "passed",
            (time.monotonic() - persistence_started) * 1000)
        public = QuizService.to_public_result(internal)
        if reviewed:
            for item in public["questions"]:
                if item["question_id"] in attempted:
                    item["previously_attempted"] = True
        return {"quiz_id": quiz_id, "course_id": scope.course_id,
                "requested_count":question_count,"generated_count":len(internal["questions"]),
                "assessment_mode": "reviewed" if reviewed else "practice", **public}

    async def generate_curated_quiz(self, scope: LearningScope, context: VerifiedLearningContext,
                                   *, candidates: list[dict], topic: str | None,
                                   correlation_id: str | None = None,
                                   question_count: int, difficulty: str):
        """Persist exact active-source bank items as practice, without an LLM call."""
        await self._context(scope, context)
        questions = []
        for item in candidates:
            binding = item.get("source_binding") or {}
            available_ids = set(binding.get("indexed_source_ids") or ())
            source = next((source for source in context.sources
                           if source.source_id in available_ids
                           and source.document_id == binding.get("document_id")
                           and source.version == binding.get("document_version_id")
                           and (source.page is None or str(source.page) == str(binding.get("pdf_page")))
                           and source.provenance_status == "verified"), None)
            if source is None:
                continue
            questions.append({
                "question_id": item["id"], "question": item["question"],
                "type": "mcq", "options": item["options"], "correct_option_id": item["correct_option_id"],
                "explanation": item["explanation"], "source_metadata": [{"source_id": source.source_id}],
                "assessment_use": "practice", "assessment_eligible": False,
                "review_status": "pending_instructor_review",
                "curated_topic": item["topic"],
                "curated_source_binding": {
                    "document_id": binding["document_id"],
                    "document_version_id": binding["document_version_id"],
                    "source_sha256": binding["source_sha256"],
                    "page": binding["pdf_page"],
                },
            })
        if not questions:
            raise ValueError("curated_source_unavailable")
        quiz_id = str(uuid.uuid4())
        quiz_topic = topic or "Ngân hàng câu hỏi"
        correlation_id=correlation_id or "quiz"
        persistence_started=time.monotonic()
        record_quiz_stage(correlation_id,"persistence","started",0)
        try:
            await asyncio.to_thread(self.quizzes.save_quiz, QuizDefinitionRequest(
                quiz_id=quiz_id, course_id=scope.course_id, topic=quiz_topic,
                difficulty=difficulty, questions=questions, learning_context=context,
            ))
        except Exception:
            record_quiz_stage(correlation_id,"persistence","failed",
                              (time.monotonic()-persistence_started)*1000)
            raise
        record_quiz_stage(correlation_id,"persistence","passed",
                          (time.monotonic()-persistence_started)*1000)
        internal = {"questions": questions}
        return {"quiz_id": quiz_id, "course_id": scope.course_id,
                "requested_count": question_count, "generated_count": len(questions),
                "assessment_mode": "practice", "source_mode": "curated_bank",
                **QuizService.to_public_result(internal)}

    async def prepare_flashcards(self, scope: LearningScope, context: VerifiedLearningContext,
                                 *, topic: str, count: int, difficulty: str,
                                 existing_pairs: set[tuple[str,str]] | None = None,
                                 review_question: dict[str,str] | None = None,
                                 correlation_id: str | None = None, timeout_seconds: float | None = None,
                                 deadline: float | None = None, temperature: float = 0.1,
                                 max_tokens: int = 1536, explicit_topic: str | None = None):
        correlation_id=correlation_id or uuid.uuid4().hex
        await self._context(scope, context)
        internal = await self._generate_with_schema_retry(
            "flashcard",self.flashcard_service.generate_grounded_flashcards,correlation_id,
            timeout_seconds,dict(
            topic=topic, count=count, difficulty=difficulty, retrieved_context=context.text,
            source_metadata=context.source_metadata(),correlation_id=correlation_id,
            temperature=temperature,max_tokens=max_tokens,
            quality_gate=True,
            **({"review_question":review_question} if review_question is not None else {}),
            **({"timeout_seconds":timeout_seconds} if timeout_seconds is not None else {}),
        ))
        existing_pairs=existing_pairs or set()
        if any(not flashcard_matches_target(card, scope.course_id, explicit_topic)
               for card in internal["flashcards"]):
            record_generation_stage("flashcard",correlation_id,"persistence","not_reached",0)
            raise ValueError("INVALID_FLASHCARD_SCHEMA: requested concept missing from card")
        unique=[]; seen=set(existing_pairs)
        for card in internal["flashcards"]:
            pair=(" ".join(card["front_text"].casefold().split()),
                  " ".join(card["back_text"].casefold().split()))
            if pair not in seen:
                seen.add(pair); unique.append(card)
        if not unique:
            record_generation_stage("flashcard",correlation_id,"persistence","not_reached",0)
            raise ValueError("NO_NEW_FLASHCARDS")
        cards = [FlashcardRegistration(
            flashcard_id=str(uuid.uuid4()), course_id=scope.course_id, topic=topic,
            front_text=card["front_text"], back_text=card["back_text"],
            owner_id=scope.owner_id, learning_context=context,
        ) for card in unique]
        if deadline is not None and time.monotonic() >= deadline:
            record_generation_stage("flashcard",correlation_id,"persistence","not_reached",0)
            raise ValueError("LEARNING_GENERATION_TIMEOUT")
        await self._context(scope, context)
        if deadline is not None and time.monotonic() >= deadline:
            record_generation_stage("flashcard",correlation_id,"persistence","not_reached",0)
            raise ValueError("LEARNING_GENERATION_TIMEOUT")
        return {"course_id": scope.course_id,"requested_count":count,
                "created_count":len(cards),"skipped_duplicate_count":count-len(cards),"_cards":cards,
                "_wrong_question_by_card":{card.flashcard_id:review_question["question_id"] for card in cards} if review_question else {},"flashcards": [
            {"flashcard_id": card.flashcard_id, "front_text": card.front_text,
             "back_text": card.back_text, "topic": card.topic,
             "sources": context.source_metadata()} for card in cards]}

    async def generate_flashcards(self,*args,**kwargs):
        prepared=await self.prepare_flashcards(*args,**kwargs)
        cards=prepared.pop("_cards")
        prepared.pop("_wrong_question_by_card",None)
        correlation_id=kwargs.get("correlation_id") or "flashcard"
        started=time.monotonic(); record_generation_stage("flashcard",correlation_id,"persistence","started",0)
        try: await asyncio.to_thread(self.evidence.register_flashcards,cards)
        except Exception:
            record_generation_stage("flashcard",correlation_id,"persistence","failed",(time.monotonic()-started)*1000); raise
        record_generation_stage("flashcard",correlation_id,"persistence","passed",(time.monotonic()-started)*1000)
        return prepared
