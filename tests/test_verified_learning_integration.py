import sys
import logging
import asyncio
import httpx
from hashlib import sha256
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"lms-dlu-demo"))
from copy import deepcopy
import json
from unittest.mock import AsyncMock, MagicMock
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.services.ai.grounded_chat import GroundedChatService
from backend.services.ai.provider_base import LLMResult
from backend.services.ai.quiz_service import QuizService
from backend.services.ai.recommendation_service import RecommendationService
from quiz_lifecycle import QuizDefinitionRequest, QuizRepository
from learning_evidence import LearningEvidenceRepository
from verified_learning_repository import VerifiedLearningRepository, restore_context
from verified_learning_router import create_verified_learning_router, question_citations, display_document_title, chapter_labels
from verified_identity_router import create_identity_router
from course_query_auth import create_moodle_query_authorizer
from deeptutor_integration.service import DeepTutorService
from deeptutor_integration.errors import DeepTutorError
from deeptutor_integration.contracts import AuthorizedCourseScope
from deeptutor_integration.contracts import SourceDocument
from deeptutor_integration.auth_contracts import CourseAction
from test_verified_chat_integration import runtime, document
from verified_learning_fakes import LearningConnection
from curated_flashcard_bank import load_curated_flashcard_bank
from deeptutor_integration.moodle_ingestion_ledger import (
    ChunkManifestEntry, LedgerV2Lifecycle, LedgerV2Record,
)
from curated_question_bank import load_curated_question_bank
from agent_evidence_policy import REVIEWED_ITEMS


def quiz_events(caplog):
    prefix="quiz_observability "
    return [json.loads(record.getMessage()[len(prefix):]) for record in caplog.records
            if record.getMessage().startswith(prefix)]


def flashcard_events(caplog):
    prefix="flashcard_observability "
    return [json.loads(record.getMessage()[len(prefix):]) for record in caplog.records
            if record.getMessage().startswith(prefix)]


def assert_curated_quiz_bypasses_unrelated_provider(response,state,orch,adapter):
    assert response.status_code==200,response.text
    quiz=response.json()
    assert quiz["source_mode"]=="curated_bank" and quiz["assessment_mode"]=="practice"
    assert quiz["generated_count"]==len(quiz["questions"])
    assert all("correct_option_id" not in item for item in quiz["questions"])
    assert state["definitions"] and state["bindings"]
    orch.generate.assert_not_awaited()
    adapter.retrieve.assert_not_called()
    return quiz


@pytest.fixture
def learning(runtime):
    _,pub,scope,adapter,_,indexed=runtime
    reviewed_path=pub.config.repository_root/"lms-dlu-demo"/"int1339_reviewed_question_bank.json"
    reviewed_path.parent.mkdir(parents=True,exist_ok=True)
    reviewed_path.write_text((Path(__file__).parents[1]/"lms-dlu-demo"/"int1339_reviewed_question_bank.json").read_text(encoding="utf-8"),encoding="utf-8")
    pub.publish(scope,document(
        "Python is a versatile programming language used to build software. "
        "Variables store values while a program executes instructions. "
        "Functions package reusable instructions into named blocks. "
        "Python variables store values while a program executes instructions. "
        "Python functions package reusable instructions into named blocks. "
        "Python classes define custom types that group related data and behavior. "
        "Classes define custom types that group related data and behavior. "
        "Modules organize code so separate programs can reuse components. "
        "Conditional branches choose operations by evaluating boolean expressions. "
        "Loops repeat instructions while a condition remains true. "
        "A function call transfers control to the named reusable block. "
        "A module can contain functions and classes for an application."))
    # Keep the generic publication for provider and provenance tests, and add
    # one verified ACTIVE source binding for bank-first Quiz route coverage.
    question=next(item for item in load_curated_question_bank()["questions"]
                  if item["course_code"]=="INT1339" and item["topic"]=="Functions"
                  and item["difficulty"]=="basic")
    binding=question["source_binding"]
    source_ref=binding["indexed_source_ids"][0]
    source_payload=json.loads(source_ref[len("ssv1:"):])
    chunk_id=source_payload[2]
    publication_binding=next(item for item in load_curated_flashcard_bank()["documents"]
                             if item["document_id"]==binding["document_id"])
    fixture_text="Fixture source binding for the curated Functions quiz bank."
    record=LedgerV2Record(
        moodle_course_id=scope.moodle_course_id,original_filename=publication_binding["active_filename"],
        moodle_resource_id=int(binding["document_id"].rsplit(":",1)[1]),
        source_namespace=scope.source_namespace,course_id=scope.course_key,kb_id=scope.kb_name,
        document_id=binding["document_id"],document_version_id=binding["document_version_id"],
        source_sha256=binding["source_sha256"],artifact_sha256=publication_binding["publication_artifact_sha256"],
        normalizer_version="test-curated/v1",index_provider="llamaindex",index_version="test-curated/v1",
        lifecycle=LedgerV2Lifecycle.PENDING,created_at=pub.ledger._now())
    pub.ledger.create_pending(record)
    pub.ledger.publish_replacement(record,"curated-fixture-publication",
        (ChunkManifestEntry(chunk_id=chunk_id,source_ref=source_ref,
                            content_sha256=sha256(fixture_text.encode("utf-8")).hexdigest()),),
        index_version="test-curated/v1")
    indexed["curated-fixture-publication"]={"provider":"llamaindex","index_version":"test-curated/v1",
        "publication_ref":"curated-fixture-publication","chunks":[{
            "chunk_id":chunk_id,"content":fixture_text}]}
    state={"definitions":{},"attempts":{},"answers":{},"cards":{},"reviews":{},"events":[],"mastery":{},"bindings":{}}
    connect=lambda:LearningConnection(state)
    evidence=LearningEvidenceRepository(connect)
    quiz=QuizRepository(connect,evidence)
    store=VerifiedLearningRepository(connect,quiz,evidence)
    service=DeepTutorService(pub.config,MagicMock())
    auth=create_moodle_query_authorizer(service,"https://moodle.test")
    orch=MagicMock()
    async def generate(**kwargs):
        system=kwargs["system_prompt"]
        if "Independently review each proposed quiz item" in system:
            payload=json.loads(kwargs["prompt"])
            questions=payload.get("items",[])
            content=json.dumps({"reviews":[{
                "topic_relevant":True,"correct_answer_supported":True,
                "exactly_one_correct":True,"explanation_supported":True,
                "distractors":[{"incorrect":True,"unambiguous":True,
                    "not_equivalent_to_answer":True,"same_type":True} for _ in range(3)]
            } for _ in questions]})
        elif "grounded Vietnamese multiple-choice" in system:
            payload=json.loads(kwargs["prompt"])
            if "original_request" in payload:
                payload=payload["original_request"]
            candidates=payload["question_candidates"]
            questions=[]
            for candidate in candidates:
                answer=candidate["locked_answer_phrase"]
                if candidate["answer_type"]=="term" and answer=="while":
                    questions.append({"question":"Từ khóa nào lặp khi điều kiện còn đúng?",
                        "correct_answer":answer,"distractors":["break","continue","return"],
                        "explanation":"Vòng lặp tiếp tục chừng nào điều kiện vẫn đúng."})
                    continue
                lower_answer=answer.casefold()
                requested_topic=str(payload.get("topic") or "")
                subject=("biến trong Python" if "variable" in lower_answer else
                         "hàm trong Python" if "function" in lower_answer else
                         "lớp trong Python" if "class" in lower_answer else
                         f"chủ đề {requested_topic}" if requested_topic.casefold()!="python" else
                         "mô tả về Python")
                questions.append({
                    "question":f"Phát biểu nào mô tả {subject}?",
                    "correct_answer":answer,
                    "distractors":[
                        "Python is a database server used only to store tables.",
                        "Python is a hardware device for executing machine instructions.",
                        "Python is an image editor for designing illustrations.",
                    ],
                    "explanation":"Học liệu xác định phát biểu đúng về Python.",
                })
            content=json.dumps({"questions":questions},ensure_ascii=False)
        elif "question stems" in system:
            payload=json.loads(kwargs["prompt"])
            questions=[{"question":f"Phát biểu nào mô tả nội dung thứ {i + 1} trong học liệu?"}
                       for i,_candidate in enumerate(payload["question_candidates"])]
            content=json.dumps({"questions":questions})
        elif "flashcard" in system.casefold():
            request=json.loads(kwargs["prompt"]); count=request["count"]
            review=request.get("review_question")
            cards=([{"front_text":review["question"],"back_text":review["explanation"],"topic":request["topic"],"difficulty":"medium"}]
                   if review else [{"front_text":"Hàm trong Python là gì?","back_text":"Hàm là khối lệnh có tên, có thể gọi để thực hiện lại." ,"topic":request["topic"],"difficulty":"medium"}]
                   if count==1 else [{"front_text":f"Hàm trong Python {i} là gì?","back_text":"Hàm gom lệnh để tái sử dụng.","topic":request["topic"],"difficulty":"medium"} for i in range(count)])
            content=json.dumps({"flashcards":cards})
        elif "already-known grading result" in system:
            content=json.dumps({"explanation":"Python is a language.","key_concept":"Programming"})
        else: content="Python is a versatile programming language used to build software. [Nguồn 1]"
        return LLMResult("success","fake","fake",content,0)
    orch.generate=AsyncMock(side_effect=generate)
    app=FastAPI(); app.include_router(create_identity_router(auth)); app.include_router(create_verified_learning_router(auth,pub,store,orch,GroundedChatService(orch),RecommendationService(orch)))
    return TestClient(app),store,state,orch,pub,adapter


@pytest.fixture
def reviewed_learning(learning):
    """Install approved question definitions only for tests of assessed quiz flows."""
    _,store,_,_,pub,_=learning
    records=tuple(pub.ledger.snapshot().records.values())
    active={(record.document_id,record.document_version_id,record.source_sha256)
            for record in records if record.lifecycle is LedgerV2Lifecycle.ACTIVE}
    groups={}
    for item in REVIEWED_ITEMS.values():
        if (item.get("active_document_id"),item.get("active_source_version"),item.get("source_sha256")) not in active:
            continue
        groups.setdefault((item["topic_label"],item["difficulty"]),[]).append(item)
    scope=next(record for record in records
               if record.document_id=="moodle:802c9fc977a8335465ee:course:2:resource:1")
    authorized=AuthorizedCourseScope(scope.moodle_course_id,scope.course_id,scope.kb_id,"owner",scope.source_namespace)
    for index,((topic,difficulty),items) in enumerate(groups.items()):
        bindings={(item["active_source_id"],item["active_document_id"],item["active_source_version"],
                   item["active_source_content_hash"],item["page"]) for item in items}
        with pub.reviewed_page_context(authorized," ".join(item["question"]["question"] for item in items),bindings) as verified:
            context=pub.learning_context(verified)
        questions=[{**item["question"],"source_metadata":[{"source_id":item["active_source_id"]}]}
                   for item in items]
        store.quizzes.save_quiz(QuizDefinitionRequest(quiz_id=f"fixture-reviewed-{index}",
            course_id="INT1339",topic=topic,difficulty=difficulty,questions=questions,
            learning_context=context))
    return learning


def headers(user="A"): return {"Authorization":"Bearer "+user}
def generation(): return {"question":"Explain Python","topic":"Functions","count":1,"difficulty":"medium"}
def reviewed_generation(count=1):
    return {"question":"Use approved source-bound review questions.","count":count,"difficulty":"easy"}


def test_targeted_flashcard_cannot_store_an_unrelated_answer_under_named_method(learning):
    client,_,state,orch,_,_=learning
    orch.generate.side_effect=None
    orch.generate.return_value=LLMResult("success","fake","fake",json.dumps({"flashcards":[{
        "front_text":"List có thể chứa các kiểu dữ liệu khác nhau không?",
        "back_text":"List trong Python có thể chứa nhiều kiểu dữ liệu.",
        "topic":"Phương thức append của list","difficulty":"easy",
    }]}),0)
    result=client.post("/learning/courses/INT1339/flashcards",headers=headers(),
                       json={**generation(),"topic":"Phương thức append của list"})
    assert result.status_code==502,result.text
    assert result.json()["detail"]["code"]=="INVALID_FLASHCARD_SCHEMA"
    assert not state["cards"] and not state["bindings"]


def test_agent_profile_and_plan_are_course_authorized_and_persisted(learning):
    client,store,state,_,_,_=learning
    profile=client.get("/learning/courses/INT1339/agent/profile",headers=headers("A"))
    assert profile.status_code==200,profile.text
    assert profile.json()["course_id"]=="INT1339"
    assert "owner_ref" not in profile.json()
    assert profile.json()["overall_mastery_status"]=="unknown"

    plan=client.post("/learning/courses/INT1339/agent/plan",headers=headers("A"))
    assert plan.status_code==200,plan.text
    payload=plan.json()
    assert payload["cold_start"] is True
    assert {task["task_type"] for task in payload["tasks"]}=={"introductory_material","generate_flashcard"}
    starter=next(task for task in payload["tasks"] if task["task_type"]=="generate_flashcard")
    assert starter["source_materials"] and starter["reason"].endswith("practice, chưa phải bằng chứng mastery.")
    assert "owner_ref" not in payload
    assert ("study_plan",payload["plan_id"]) in state["bindings"]
    stored_owner,stored_course,_=state["bindings"][("study_plan",payload["plan_id"])]
    assert stored_owner and stored_course=="INT1339"
    profiled=client.get("/learning/courses/INT1339/agent/profile",headers=headers("A"))
    assert profiled.status_code==200,profiled.text
    task_snapshot=profiled.json()["learning_tasks"]
    assert task_snapshot["available"] is True
    assert task_snapshot["pending_count"]==len(payload["tasks"])
    assert all(task["source_materials"] for task in task_snapshot["tasks"])
    current=client.get("/learning/courses/INT1339/agent/plan",headers=headers("A"))
    assert current.status_code==200 and current.json()["plan"]["plan_id"]==payload["plan_id"]

    foreign=client.get("/learning/courses/INT1339/agent/profile",headers=headers("B"))
    assert foreign.status_code==403


def test_agent_builds_distinct_scoped_profiles_and_plans_for_two_enrolled_students(learning,monkeypatch):
    client,_,state,_,pub,_=learning
    binding=next(item["source_binding"] for item in load_curated_question_bank()["questions"]
                 if item["course_code"]=="INT1339" and item["topic"]=="Functions")
    monkeypatch.setattr("personalized_learning.assess_question",
        lambda course, topic, question, sources: ("reliable", "synthetic_review", question["question_id"]))
    def moodle_for_two_students(_url,**kwargs):
        token=kwargs["data"]["wstoken"]
        uid=1 if token=="A" else 2
        if kwargs["data"]["wsfunction"]=="core_webservice_get_site_info":
            return httpx.Response(200,json={"userid":uid,"siteurl":"https://moodle.test",
                "functions":[{"name":"core_enrol_get_users_courses"}]})
        return httpx.Response(200,json=[{"id":9,"shortname":"INT1339"}])
    monkeypatch.setattr("deeptutor_integration.moodle_trust.requests.post",moodle_for_two_students)
    owner_ids={token:sha256(("https://moodle.test\0"+str(uid)).encode()).hexdigest()
               for token,uid in (("A",1),("B",2))}
    question={"question_id":"q-while","question":"When does while repeat?","type":"mcq",
        "options":[{"id":"correct","text":"while the condition is true"},
                   {"id":"wrong","text":"only once"}],"correct_option_id":"correct",
        "source_metadata":[{"source_id":"source-while"}]}
    # Plans require an exact current binding, including version and chunk hash.
    from types import SimpleNamespace
    doc=binding["document_id"]
    source,version,digest=next(iter(pub.active_source_bindings(SimpleNamespace(
        course_key="INT1339",moodle_course_id=9,source_namespace="https://moodle.test",
        kb_name="int1339-python"))[doc]))
    question["source_metadata"]=[{"source_id":source}]
    context=json.dumps({"sources":[{"source_id":source,"document_id":doc,
        "title":"Chuong 1.pdf","version":version,"content_hash":digest,"page":2}]})
    for token,owner in owner_ids.items():
        quiz_id="quiz-"+token
        for index in range(5):
            quiz_id=f"quiz-{token}-{index}"
            qid=f"q-{index}"
            state["definitions"][quiz_id]=("INT1339","Python","easy",
                json.dumps([{**question,"question_id":qid}]),context,None)
            attempt_id=f"{token}-attempt-{index}"
            state["attempts"][attempt_id]={"id":attempt_id,"quiz_id":quiz_id,"student_id":owner,
                "course_id":"INT1339","status":"SUBMITTED","started_at":None,
                "submitted_at":f"2026-12-12T09:0{index}:00"}
            correct=token=="B" or index>=3
            state["answers"][(attempt_id,qid)]=("correct" if correct else "wrong",correct)

    profiles={token:client.get("/learning/courses/INT1339/agent/profile",
        headers=headers(token)).json() for token in ("A","B")}
    assert profiles["A"]["weak_topics"][0]["topic"]=="Python"
    assert profiles["A"]["topic_mastery"][0]["mastery_score"]==40.0
    assert profiles["B"]["weak_topics"]==[]
    assert profiles["B"]["topic_mastery"][0]["mastery_score"]==100.0

    plans={token:client.post("/learning/courses/INT1339/agent/plan",
        headers=headers(token)).json() for token in ("A","B")}
    assert {task["task_type"] for task in plans["A"]["tasks"]}=={
        "review_material","targeted_quiz","generate_flashcard"}
    assert all(task["topic_id"]==profiles["A"]["weak_topics"][0]["topic_id"]
        for task in plans["A"]["tasks"] if task["task_type"]!="generate_flashcard")
    starter=next(task for task in plans["A"]["tasks"] if task["task_type"]=="generate_flashcard")
    assert starter["topic"]=="Functions" and starter["source_materials"][0]["document_id"]==binding["document_id"]
    assert {task["task_type"] for task in plans["B"]["tasks"]}=={
        "introductory_material","generate_flashcard"}
    b_starter=next(task for task in plans["B"]["tasks"] if task["task_type"]=="generate_flashcard")
    assert b_starter["source_materials"][0]["document_id"]==binding["document_id"]
    assert state["bindings"][("study_plan",plans["A"]["plan_id"])][0]==owner_ids["A"]
    assert state["bindings"][("study_plan",plans["B"]["plan_id"])][0]==owner_ids["B"]

    evaluate_a=f"/learning/courses/INT1339/agent/plans/{plans['A']['plan_id']}/evaluate"
    assert client.post(evaluate_a,headers=headers("B")).status_code==403
    review_task=next(task for task in plans["A"]["tasks"] if task["task_type"]=="review_material")
    review_path=evaluate_a.removesuffix("/evaluate")+f"/tasks/{review_task['task_id']}/reviewed"
    checked=client.post(review_path,headers=headers("A"))
    assert checked.status_code==200,checked.text
    assert next(task for task in checked.json()["tasks"] if task["task_id"]==review_task["task_id"])["status"]=="completed"
    practice=client.post("/learning/courses/INT1339/quizzes",headers=headers("A"),json=generation())
    assert practice.status_code==200,practice.text
    quiz=practice.json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers("A")).json()
    result=client.post(f"/learning/attempts/{attempt['attempt_id']}/submit",headers=headers("A"),
                       json=submitted_answers(quiz,state,correct=True))
    assert result.status_code==200,result.text

    adjusted=client.post(evaluate_a,headers=headers("A"))
    assert adjusted.status_code==200,adjusted.text
    tasks={task["task_type"]:task["status"] for task in adjusted.json()["tasks"]}
    assert tasks["targeted_quiz"]=="pending"
    assert tasks["generate_flashcard"]=="pending"
    assert adjusted.json()["weak_topics"]==profiles["A"]["weak_topics"]
    assert json.loads(state["bindings"][("study_plan",plans["A"]["plan_id"])][2])["weak_topics"]==profiles["A"]["weak_topics"]


def submitted_answers(quiz,state,*,correct):
    """Build client answers from public options; answer keys stay repository-owned."""
    internal=json.loads(state["definitions"][quiz["quiz_id"]][3])
    answers=[]
    for public,private in zip(quiz["questions"],internal):
        correct_id=private["correct_option_id"]
        selected=correct_id if correct else next(
            option["id"] for option in public["options"] if option["id"]!=correct_id)
        answers.append({"question_id":public["question_id"],"selected_option_id":selected})
    return {"answers":answers}


def test_question_citations_use_only_the_question_source_id():
    citations=[
        {"source_id":"course-a/chunk-1","document_id":"doc-a","title":"A.pdf"},
        {"source_id":"course-a/chunk-2","document_id":"doc-a","title":"A.pdf"},
        {"source_id":"course-a/chunk-3","document_id":"doc-b","title":"B.pdf"},
        {"source_id":"other-course/chunk-1","document_id":"doc-other","title":"Other.pdf"},
    ]
    question={"source_metadata":[{"source_id":"course-a/chunk-1"},{"source_id":"course-a/chunk-2"}]}
    assert question_citations(question,citations) == citations[:2]
    assert question_citations({},citations) == []


def test_document_title_projection_hides_technical_identifiers():
    assert display_document_title("Lecture 1.pdf","Tài liệu đã xác minh")=="Lecture 1.pdf"
    assert display_document_title("moodle:802c:resource:16","Tài liệu đã xác minh")=="Tài liệu đã xác minh"
    assert display_document_title("16","Tài liệu đã xác minh")=="Tài liệu đã xác minh"


def test_chapter_labels_use_verified_document_membership_without_raw_identifiers():
    labels=chapter_labels([{"document_id":"16","filename":"Chương 2.pdf"},{"document_id":"17","filename":"lecture.md"}])
    assert labels=={"16":"Chương 2","17":"Chương 3"}


def test_chat_quiz_grade_evidence_progress_and_explanation_vertical_flow(learning):
    client,store,state,orch,pub,_=learning
    reply=client.post("/learning/courses/INT1339/chat",headers=headers(),json={"question":"Python?"})
    assert reply.status_code==200 and reply.json()["sources"]
    history=client.get("/learning/courses/INT1339/history",headers=headers()).json()["history"]
    assert history[0]["response"]["sources"]==reply.json()["sources"]
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    assert "correct_option_id" not in json.dumps(quiz) and "answer_key" not in json.dumps(quiz)
    quiz_id=quiz["quiz_id"]
    reloaded=client.get("/learning/quizzes/"+quiz_id,headers=headers()).json()
    stable_fields=("quiz_id","course_id","topic","questions","context_id","sources",
                   "scope_mode","assessment_mode","source_mode")
    assert {key:reloaded[key] for key in stable_fields}=={key:quiz[key] for key in stable_fields}
    assert quiz["requested_count"]==quiz["generated_count"]==len(quiz["questions"])
    attempt=client.post(f"/learning/quizzes/{quiz_id}/attempts",headers=headers()).json()["attempt_id"]
    orch.generate.reset_mock()
    question_id=quiz["questions"][0]["question_id"]
    spoof=client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[{"question_id":question_id,"selected_option_id":"B","correct_option_id":"B"}]})
    assert spoof.status_code==422
    score=client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]}).json()
    assert score["score_percent"]==0 and score["correct_count"]==0
    orch.generate.assert_not_awaited()


def test_chat_retrieves_only_selected_active_publication(learning):
    client,_,_,orch,pub,adapter=learning
    scope=AuthorizedCourseScope(9,"INT1339","int1339-python","owner","https://moodle.test")
    pub.publish(scope,document("Alternate document content.").model_copy(update={"document_id":"2","original_filename":"other.docx"}))
    adapter.retrieve.reset_mock()
    selected=client.post("/learning/courses/INT1339/chat",headers=headers(),json={
        "question":"Python?","document_id":"1"})
    assert selected.status_code==200,selected.text
    assert {source["document_id"] for source in selected.json()["sources"]}=={"1"}
    adapter.retrieve.assert_called_once()
    adapter.retrieve.reset_mock(); orch.generate.reset_mock()
    inactive=client.post("/learning/courses/INT1339/chat",headers=headers(),json={
        "question":"Python?","document_id":"missing"})
    assert inactive.status_code==422
    adapter.retrieve.assert_not_called(); orch.generate.assert_not_awaited()


def test_quiz_without_explicit_topic_uses_authorized_evidence_with_default_display_label(learning):
    client,_,_,_,_,_=learning
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json={
        "question":"Tạo câu hỏi từ Python trong học liệu ACTIVE.","count":1,"difficulty":"mixed"})
    assert response.status_code==200,response.text
    assert response.json()["topic"]=="Kiến thức tổng hợp"
    assert len(response.json()["questions"])==1


@pytest.mark.asyncio
async def test_clear_history_prevents_inflight_chat_from_repopulating_history(learning):
    client,_,_,orch,_,_=learning
    started=asyncio.Event(); release=asyncio.Event()
    async def delayed_reply(**_kwargs):
        started.set(); await release.wait()
        return LLMResult("success","fake","fake","Python is a programming language. [Nguồn 1]",0)
    orch.generate.side_effect=delayed_reply
    transport=httpx.ASGITransport(app=client.app)
    async with httpx.AsyncClient(transport=transport,base_url="http://test") as async_client:
        pending=asyncio.create_task(async_client.post("/learning/courses/INT1339/chat",headers=headers(),json={"question":"Compare Python language and modular programming approaches?"}))
        await asyncio.wait_for(started.wait(),timeout=5)
        cleared=await async_client.delete("/learning/courses/INT1339/history",headers=headers())
        assert cleared.status_code==200
        release.set()
        late=await pending
        assert late.status_code==409 and late.json()["detail"]["code"]=="chat_history_cleared"
        history=await async_client.get("/learning/courses/INT1339/history",headers=headers())
        assert history.status_code==200 and history.json()["history"]==[]


def test_post_quiz_review_flashcards_uses_server_wrong_answers_and_is_idempotent(learning):
    client,_,state,orch,_,adapter=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json={**generation(),"count":3,"difficulty":"mixed"}).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json=submitted_answers(quiz,state,correct=False))
    adapter.retrieve.reset_mock(); adapter.manifest.reset_mock()
    adapter.retrieve.side_effect=lambda *_args,**_kwargs: {"chunks":[]}
    created=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert created.status_code==200,created.text
    body=created.json(); assert body["status"]=="READY" and body["flashcards"]
    assert "correct_option_id" not in created.text and state["cards"]
    assert body["flashcards"]
    linked={json.loads(payload)["wrong_question_ids"][0] for (kind,_),(_,_,payload) in state["bindings"].items() if kind=="flashcard"}
    assert linked=={item["question_id"] for item in quiz["questions"]}
    listed=client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"]
    question_by_id={item["question_id"]:item for item in json.loads(state["definitions"][quiz["quiz_id"]][3])}
    wrong_by_card={identifier:json.loads(payload)["wrong_question_ids"]
                   for (kind,identifier),(_,_,payload) in state["bindings"].items() if kind=="flashcard"}
    for card in listed:
        linked_questions=wrong_by_card[card["flashcard_id"]]
        expected_documents={question_by_id[question_id]["curated_source_binding"]["document_id"]
                            for question_id in linked_questions}
        assert {source["document_id"] for source in card["sources"]}==expected_documents
    adapter.retrieve.assert_not_called()
    assert adapter.manifest.call_count==3
    again=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert again.json()=={"attempt_id":attempt,"batch_id":body["batch_id"],"status":"READY","flashcards":[]}


@pytest.mark.parametrize("final_rating",["HARD","GOOD","EASY"])
def test_post_quiz_review_reuses_and_reactivates_same_verified_card(learning,final_rating):
    client,_,state,orch,_,_=learning
    first_quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    first_attempt=client.post(f"/learning/quizzes/{first_quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{first_attempt}/submit",headers=headers(),json={"answers":[submitted_answers(first_quiz,state,correct=False)["answers"][0]]})
    first=client.post(f"/learning/attempts/{first_attempt}/review-flashcards",headers=headers()).json()
    card_id=first["flashcards"][0]["flashcard_id"]
    path=f"/learning/flashcards/{card_id}/reviews"
    assert client.post(path,headers=headers(),json={"rating":"GOOD","review_id":"first-good"}).status_code==200
    assert client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"][0]["needs_review"] is False
    history_before=dict(state["reviews"])

    fresh=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    assert fresh["questions"][0]["question_id"]!=first_quiz["questions"][0]["question_id"]
    # Reattempt the original question explicitly to exercise same-card reactivation.
    second_quiz=first_quiz
    second_attempt=client.post(f"/learning/quizzes/{second_quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{second_attempt}/submit",headers=headers(),json={"answers":[submitted_answers(second_quiz,state,correct=False)["answers"][0]]})
    created=client.post(f"/learning/attempts/{second_attempt}/review-flashcards",headers=headers())
    assert created.status_code==200
    second=created.json(); assert [card["flashcard_id"] for card in second["flashcards"]]==[card_id]
    assert len(state["cards"])==1 and len(state["batch_cards"])==2 and state["reviews"]==history_before
    batch=next(row for row in state["batches"].values() if row[0]==second_attempt)
    assert json.loads(batch[5])["wrong_question_ids_by_card"][card_id]==[second_quiz["questions"][0]["question_id"]]
    active=client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"][0]
    assert active["flashcard_id"]==card_id and active["latest_rating"]=="GOOD" and active["needs_review"] is True
    orch.generate.reset_mock()
    assert client.post(f"/learning/attempts/{second_attempt}/review-flashcards",headers=headers()).json()=={"attempt_id":second_attempt,"batch_id":second["batch_id"],"status":"READY","flashcards":[]}
    orch.generate.assert_not_awaited()
    assert client.post(path,headers=headers(),json={"rating":"AGAIN","review_id":"second-again"}).status_code==200
    assert client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"][0]["needs_review"] is True
    assert client.post(path,headers=headers(),json={"rating":final_rating,"review_id":"second-final-"+final_rating}).status_code==200
    completed=client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"][0]
    assert completed["needs_review"] is False and len(state["reviews"])==3
    assert len([event for event in state["events"] if event["type"]=="flashcard"])==3


def test_post_quiz_review_batch_can_mix_reused_and_new_cards(learning):
    client,_,state,_,_,_=learning
    original=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    first_attempt=client.post(f"/learning/quizzes/{original['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{first_attempt}/submit",headers=headers(),json={"answers":[submitted_answers(original,state,correct=False)["answers"][0]]})
    reused_id=client.post(f"/learning/attempts/{first_attempt}/review-flashcards",headers=headers()).json()["flashcards"][0]["flashcard_id"]

    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json={**generation(),"count":2}).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json=submitted_answers(quiz,state,correct=False))
    created=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers()).json()
    identifiers={card["flashcard_id"] for card in created["flashcards"]}
    assert created["status"]=="READY" and reused_id in identifiers and len(identifiers)==2
    assert len(state["cards"])==2
    assert {card_id for batch_id,card_id,_ in state["batch_cards"] if batch_id==created["batch_id"]}==identifiers


def test_mixed_reuse_batch_rolls_back_without_partial_cards(learning):
    client,_,state,_,_,_=learning
    original=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    first_attempt=client.post(f"/learning/quizzes/{original['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{first_attempt}/submit",headers=headers(),json={"answers":[submitted_answers(original,state,correct=False)["answers"][0]]})
    client.post(f"/learning/attempts/{first_attempt}/review-flashcards",headers=headers())
    before_cards=set(state["cards"]); before_mappings=set(state["batch_cards"])
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json={**generation(),"count":2}).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json=submitted_answers(quiz,state,correct=False))
    state["fail_batch_card"]=True
    failed=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert failed.status_code==503 and set(state["cards"])==before_cards and state["batch_cards"]==before_mappings
    assert next(row for row in state["batches"].values() if row[0]==attempt)[3]=="FAILED"


def test_post_quiz_review_flashcards_all_correct_skips_provider(learning):
    client,_,state,orch,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=True)["answers"][0]]})
    orch.generate.reset_mock()
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.json()=={"attempt_id":attempt,"status":"NO_REVIEW_NEEDED","flashcards":[]}
    orch.generate.assert_not_awaited()


def test_progress_recommendations_are_authenticated_ranked_and_public_safe(learning):
    client,_,state,_,_,_=learning
    empty=client.get("/learning/courses/INT1339/recommendations",headers=headers())
    assert empty.status_code==200 and empty.json()["recommendations"]==[]
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    response=client.get("/learning/courses/INT1339/recommendations?owner_ref=forged&mastery_score=100",headers=headers())
    assert response.status_code==200
    body=response.json(); assert body["mastery_policy"]["version"]=="p1-80-20-v1"
    assert body["recommendations"]==[] and not state["mastery"]
    assert "correct_option_id" not in response.text and "answer_key" not in response.text
    assert client.get("/learning/courses/INT1339/recommendations",headers=headers("B")).status_code==403


def test_progress_projects_current_documents_without_exposing_stale_topic_ids(learning):
    client,_,state,_,pub,_=learning
    pub.publish(AuthorizedCourseScope(9,"INT1339","int1339-python","owner","https://moodle.test"),
                document("Verified Java lessons.").model_copy(update={"document_id":"2","original_filename":"chapter-two.md"}))
    bank_document=next(item["source_binding"]["document_id"] for item in load_curated_question_bank()["questions"]
                       if item["course_code"]=="INT1339" and item["topic"]=="Functions")
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json={**generation(),"scope_mode":"chapter","chapter_id":bank_document}).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    state["mastery"][("A","INT1339","moodle:retired:resource:16")]=(99,"MASTERED","HIGH",8,"2026-01-01")
    response=client.get("/learning/courses/INT1339/progress",headers=headers())
    assert response.status_code==200
    body=response.json()
    assert body["summary"]["accessible_document_count"]==3 and body["summary"]["completed_quiz_attempts"]==1
    documents={item["title"]:item for item in body["documents"]}
    assert set(documents)=={"lecture.md","Chuong 1.pdf","chapter-two.md"}
    assert documents["Chuong 1.pdf"]["activity_count"]==0
    assert documents["lecture.md"]["activity_count"]==0 and documents["chapter-two.md"]["activity_count"]==0
    assert all("moodle:" not in item["title"] for item in body["documents"])
    assert client.get("/learning/courses/OTHER/progress",headers=headers()).status_code==403


def test_progress_maps_flashcard_reviews_only_to_exact_active_document(learning):
    client,_,_,_,_,_=learning
    created=client.post("/learning/courses/INT1339/flashcards",headers=headers(),json={
        "question":"Python loop","topic":"Python loop","count":1,"difficulty":"easy",
        "scope_mode":"chapter","chapter_id":"1",
    })
    assert created.status_code==200,created.text
    card=created.json()["flashcards"][0]
    assert card["sources"] and {source["document_id"] for source in card["sources"]}=={"1"}
    reviewed=client.post(f"/learning/flashcards/{card['flashcard_id']}/reviews",headers=headers(),json={
        "rating":"GOOD","review_id":"progress-map-review",
    })
    assert reviewed.status_code==200
    result=client.get("/learning/courses/INT1339/progress",headers=headers()).json()
    document=next(item for item in result["documents"] if item["title"]=="lecture.md")
    assert result["summary"]["reviewed_flashcards"]==1
    assert document["activity_count"]==1
    assert document["mastery_score"] is None


def test_post_quiz_review_flashcards_denies_foreign_owner_and_unsubmitted_attempt(learning):
    client,_,_,_,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    assert client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers("B")).status_code==403
    pending=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert pending.status_code==409 and pending.json()["detail"]["code"]=="attempt_not_submitted"


def test_post_quiz_review_flashcards_rechecks_revoked_course_access(learning):
    client,_,state,orch,_,adapter=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    adapter.authorization_state["revoked"]=True; orch.generate.reset_mock()
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.status_code==403 and response.json()["detail"]["code"]=="course_access_denied"
    orch.generate.assert_not_awaited()


@pytest.mark.parametrize("mutation",["legacy","ambiguous"])
def test_post_quiz_review_flashcards_rejects_untrusted_provenance(learning,mutation):
    client,_,state,_,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    definition=list(state["definitions"][quiz["quiz_id"]]); questions=json.loads(definition[3])
    if mutation=="legacy": questions[0].pop("trusted_provenance",None)
    else: questions[0]["trusted_provenance"]["bindings"].append({**questions[0]["trusted_provenance"]["bindings"][0],"chapter_id":"other-chapter"})
    definition[3]=json.dumps(questions); state["definitions"][quiz["quiz_id"]]=tuple(definition)
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.status_code==409 and response.json()["detail"]=={"code":"trusted_topic_mapping_unavailable","message":"Review material is unavailable."}


def test_post_quiz_review_flashcards_provider_failure_keeps_batch_unpublished(learning):
    client,_,state,orch,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    orch.generate.side_effect=lambda **_: LLMResult("error","fake","fake","",0,error_code="HTTP_500")
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.status_code==502 and response.json()["detail"]["code"]=="FLASHCARD_GENERATION_FAILED" and not state["cards"]
    assert state["batches"] and next(iter(state["batches"].values()))[3]=="FAILED"


def test_post_quiz_review_flashcards_rejects_irrelevant_card_without_partial_publish(learning):
    client,_,state,orch,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    orch.generate.side_effect=lambda **_: LLMResult("success","groq","qwen",json.dumps({"flashcards":[{"front_text":"Generic architecture","back_text":"General guidance","topic":"generic","difficulty":"medium"}]}),0)
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.status_code==502 and response.json()["detail"]["code"]=="INVALID_FLASHCARD_SCHEMA"
    assert not state["cards"] and next(iter(state["batches"].values()))[3]=="FAILED"


def test_post_quiz_review_flashcards_rejects_deleted_active_source(learning):
    client,_,state,orch,pub,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    source_document=quiz["sources"][0]["document_id"]
    record=next(record for record in pub.ledger.snapshot().records.values()
                if record.document_id==source_document)
    from deeptutor_integration.contracts import AuthorizedCourseScope
    scope=AuthorizedCourseScope(record.moodle_course_id,record.course_id,record.kb_id,"owner",record.source_namespace)
    pub.delete(scope,source_document); orch.generate.reset_mock()
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.status_code==409 and response.json()["detail"]=={"code":"trusted_topic_mapping_unavailable","message":"Learning request could not be completed."}
    assert not orch.generate.await_count


def test_post_quiz_review_flashcards_rejects_stale_source_binding(learning):
    client,_,state,orch,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    definition=list(state["definitions"][quiz["quiz_id"]]); questions=json.loads(definition[3])
    questions[0]["trusted_provenance"]["bindings"][0]["version"]="retired-version"
    definition[3]=json.dumps(questions); state["definitions"][quiz["quiz_id"]]=tuple(definition)
    orch.generate.reset_mock()
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.status_code==409 and response.json()["detail"]=={"code":"trusted_topic_mapping_unavailable","message":"Learning request could not be completed."}
    orch.generate.assert_not_awaited()


def test_post_quiz_review_flashcards_groups_distinct_trusted_chapters(learning):
    client,_,state,_,pub,_=learning
    pub.publish(AuthorizedCourseScope(9,"INT1339","int1339-python","owner","https://moodle.test"),
                document("Verified Java lessons cover classes interfaces modules.").model_copy(update={"document_id":"2","original_filename":"Chương 2.pdf"}))
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json={**generation(),"count":2}).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    answers=submitted_answers(quiz,state,correct=False)["answers"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":answers})
    chapter_one=next(record for record in pub.ledger.snapshot().records.values() if record.document_id=="1")
    chapter_two=next(record for record in pub.ledger.snapshot().records.values() if record.document_id=="2")
    definition=list(state["definitions"][quiz["quiz_id"]]); questions=json.loads(definition[3])
    questions[0]["trusted_provenance"]={"version":1,"bindings":[{"source_id":chapter_one.chunk_manifest[0].source_ref,
        "chapter_id":"1","version":chapter_one.document_version_id,"content_hash":chapter_one.chunk_manifest[0].content_sha256}]}
    questions[1]["trusted_provenance"]={"version":1,"bindings":[{"source_id":chapter_two.chunk_manifest[0].source_ref,
        "chapter_id":"2","version":chapter_two.document_version_id,"content_hash":chapter_two.chunk_manifest[0].content_sha256}]}
    definition[3]=json.dumps(questions); state["definitions"][quiz["quiz_id"]]=tuple(definition)
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.status_code==200,response.text
    body=response.json(); assert body["status"]=="READY" and len(body["flashcards"])==2
    assert {row[2] for row in state["batch_cards"]}=={"1","2"}
    listed=client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"]
    assert {card["chapter_label"] for card in listed}=={"Chương 1","Chương 2"}


def test_post_quiz_review_flashcards_reports_active_reservation_as_pending(learning):
    client,store,state,orch,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    row=state["attempts"][attempt]
    scope=AuthorizedCourseScope(9,"INT1339","int1339-python",row["student_id"],"https://moodle.test")
    reserved=store.reserve_review_batch(attempt,scope,{"chapters":["1"]})
    orch.generate.reset_mock()
    response=client.post(f"/learning/attempts/{attempt}/review-flashcards",headers=headers())
    assert response.json()=={"attempt_id":attempt,"batch_id":reserved["batch_id"],"status":"PENDING","flashcards":[]}
    orch.generate.assert_not_awaited()


def test_review_uses_original_positions_across_attempts(learning,monkeypatch):
    client,store,state,*_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),
                     json={**generation(),"count":3,"difficulty":"mixed"}).json()
    original=store.answers
    attempts=[]
    for correct in (True,False):
        attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
        response=client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),
                             json=submitted_answers(quiz,state,correct=correct))
        assert response.status_code==200
        attempts.append(attempt)
    saved=dict(state["answers"])
    monkeypatch.setattr(store,"answers",lambda key:list(reversed(original(key))))
    for index,attempt in enumerate(attempts):
        url=f"/learning/attempts/{attempt}/review"
        results=client.get(url,headers=headers()).json()["results"]
        assert [x["question_number"] for x in results]==[1,2,3]
        assert [x["question"] for x in results]==[q["question"] for q in quiz["questions"]]
        assert all(bool(x["correct"])==(index==0) for x in results)
        subset=client.get(url,headers=headers(),params={"question_id":results[2]["question_id"]}).json()
        assert subset["results"]==results[2:]
    assert saved==state["answers"]
    saved_quiz=store.quizzes.quiz
    def missing_explanation(identifier):
        stored=deepcopy(saved_quiz(identifier))
        stored["questions"][1].pop("explanation",None)
        return stored
    monkeypatch.setattr(store.quizzes,"quiz",missing_explanation)
    partial=client.get(url,headers=headers()).json()["results"]
    assert [r["question_number"] for r in partial]==[1,2,3]
    assert partial[1]["explanation_status"]=="explanation_unavailable"
    assert partial[1]["sources"] and partial[1]["question"]==quiz["questions"][1]["question"]
    def unavailable(_context):
        raise DeepTutorError("unavailable","Unavailable",status_code=409)
    monkeypatch.setattr(learning[4],"revalidate",unavailable)
    missing=client.get(url,headers=headers()).json()["results"]
    assert [r["question_number"] for r in missing]==[1,2,3]
    assert all(r["explanation_status"]=="publication_unavailable" and "question" not in r for r in missing)


def test_reviewed_explanation_is_from_pinned_question(reviewed_learning):
    client,_,state,orch,*_=reviewed_learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=reviewed_generation(2)).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),
                json=submitted_answers(quiz,state,correct=False))
    orch.generate.reset_mock()
    result=client.get(f"/learning/attempts/{attempt}/review",headers=headers()).json()["results"]
    assert len(result)==2
    for item in result:
        approved=REVIEWED_ITEMS[item["question_id"]]
        assert item["explanation"]==approved["question"]["explanation"]
        assert item["sources"][0]["page"]==approved["page"]
    orch.generate.assert_not_awaited()


def test_three_question_review_is_mapped_by_question_id(learning):
    client,_,state,orch,_,_=learning
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),
                         json={**generation(),"count":3,"difficulty":"mixed"})
    assert response.status_code==200, response.json().get("detail",{}).get("code")
    quiz=response.json()
    assert len(quiz["questions"])==3
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    answers=submitted_answers(quiz,state,correct=True)["answers"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":answers})
    review=client.get(f"/learning/attempts/{attempt}/review",headers=headers()).json()["results"]
    assert [item["question_id"] for item in review] == [item["question_id"] for item in answers]
    assert all(item["explanation_status"] == "available" for item in review)
    assert all(item["correct_answer"] for item in review)


def test_review_can_request_only_unavailable_question_without_reordering(learning):
    client,_,state,_,_,_=learning
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),
                         json={**generation(),"count":3,"difficulty":"mixed"})
    assert response.status_code==200, response.json().get("detail",{}).get("code")
    quiz=response.json()
    assert len(quiz["questions"])==3
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    answers=submitted_answers(quiz,state,correct=True)["answers"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),json={"answers":answers})
    requested=answers[1]["question_id"]
    review=client.get(f"/learning/attempts/{attempt}/review?question_id={requested}",headers=headers()).json()["results"]
    assert [item["question_id"] for item in review] == [requested]


def test_curated_review_explanation_remains_available_without_provider(learning):
    client,_,state,orch,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()
    attempt=client.post(f"/learning/quizzes/{quiz['quiz_id']}/attempts",headers=headers()).json()["attempt_id"]
    question_id=quiz["questions"][0]["question_id"]
    client.post(f"/learning/attempts/{attempt}/submit",headers=headers(),
                json={"answers":[submitted_answers(quiz,state,correct=False)["answers"][0]]})
    orch.generate.side_effect=lambda **kwargs: LLMResult(
        "error","groq","model","",0,error_code="HTTP_429")
    orch.generate.reset_mock()
    review=client.get(f"/learning/attempts/{attempt}/review",headers=headers()).json()["results"]
    assert review[0]["explanation_status"] == "available"
    orch.generate.assert_not_awaited()


def test_flashcard_content_persists_and_review_evidence_is_idempotent(learning):
    client,store,state,orch,_,_=learning
    created=client.post("/learning/courses/INT1339/flashcards",headers=headers(),json=generation()).json()
    card=created["flashcards"][0]
    assert card["front_text"]=="Hàm trong Python là gì?" and card["back_text"]=="Hàm là khối lệnh có tên, có thể gọi để thực hiện lại." and card["topic"]=="Functions"
    reloaded=client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"]
    assert reloaded[0]["flashcard_id"]==card["flashcard_id"]
    assert reloaded[0]["reviewed"] is False and reloaded[0]["needs_review"] is True
    path=f"/learning/flashcards/{card['flashcard_id']}/reviews"
    assert client.post(path,headers=headers(),json={"rating":"GOOD","review_id":"once"}).status_code==200
    assert client.post(path,headers=headers(),json={"rating":"GOOD","review_id":"once"}).status_code==200
    assert len(state["events"])==1
    reviewed=client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"][0]
    assert reviewed["reviewed"] is True and reviewed["needs_review"] is False
    assert reviewed["latest_rating"]=="GOOD"
    progress=client.get("/learning/courses/INT1339/progress",headers=headers()).json()
    assert progress["topics"][0]["mastery_score"]==75
    assert client.post(path,headers=headers(),json={"rating":"AGAIN","review_id":"again"}).status_code==200
    after_again=client.get("/learning/courses/INT1339/flashcards",headers=headers()).json()["flashcards"][0]
    assert after_again["reviewed"] is True and after_again["needs_review"] is True and after_again["latest_rating"]=="AGAIN"
    assert len(state["events"])==2
    before=deepcopy(state)
    assert client.post(path,headers=headers("B"),json={"rating":"EASY","review_id":"spoof"}).status_code==403
    assert state==before


@pytest.mark.parametrize("operation",["quiz","flashcard","chat"])
def test_course_b_cannot_generate_course_a_material(learning,operation):
    client,_,state,orch,_,adapter=learning
    path={"quiz":"quizzes","flashcard":"flashcards","chat":"chat"}[operation]
    body=generation() if operation!="chat" else {"question":"Python?"}
    adapter.retrieve.reset_mock(); orch.generate.reset_mock(); before=deepcopy(state)
    response=client.post("/learning/courses/INT1339/"+path,headers=headers("B"),json=body)
    assert response.status_code==403 and state==before
    adapter.retrieve.assert_not_called(); orch.generate.assert_not_awaited()


def test_foreign_attempt_owner_is_denied_before_grade_or_mutation(learning):
    client,_,state,orch,_,_=learning
    quiz=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation()).json()["quiz_id"]
    attempt=client.post(f"/learning/quizzes/{quiz}/attempts",headers=headers()).json()["attempt_id"]
    before=deepcopy(state); orch.generate.reset_mock()
    assert client.post(f"/learning/attempts/{attempt}/submit",headers=headers("B"),json={"answers":[]}).status_code==403
    assert client.get(f"/learning/attempts/{attempt}/review",headers=headers("B")).status_code==403
    assert state==before; orch.generate.assert_not_awaited()


def test_client_identity_key_score_and_context_claims_are_rejected(learning):
    client,_,state,orch,_,adapter=learning
    adapter.retrieve.reset_mock(); orch.generate.reset_mock()
    assert client.post("/learning/courses/INT1339/quizzes",headers=headers(),json={**generation(),"student_id":"B","source_metadata":[]}).status_code==422
    adapter.retrieve.assert_not_called(); orch.generate.assert_not_awaited()
    assert not state["definitions"]


@pytest.mark.parametrize("path",["quizzes","flashcards"])
def test_generation_can_select_only_an_active_chapter(learning,path):
    client,_,state,orch,pub,adapter=learning
    active=client.get("/learning/courses/INT1339/documents",headers=headers()).json()["publications"][0]
    if path=="quizzes":
        bank_document=next(item["source_binding"]["document_id"] for item in load_curated_question_bank()["questions"]
                           if item["course_code"]=="INT1339" and item["topic"]=="Functions")
        active=next(item for item in client.get("/learning/courses/INT1339/documents",headers=headers()).json()["publications"]
                    if item["document_id"]==bank_document)
    adapter.retrieve.reset_mock()
    body={**generation(),"scope_mode":"chapter","chapter_id":active["document_id"]}
    response=client.post("/learning/courses/INT1339/"+path,headers=headers(),json=body)
    assert response.status_code==200
    if path=="quizzes":
        assert adapter.retrieve.call_count==0 and adapter.manifest.call_count==1
    else:
        assert adapter.retrieve.call_count==1
    before=deepcopy(state); orch.generate.reset_mock(); adapter.retrieve.reset_mock()
    denied=client.post("/learning/courses/INT1339/"+path,headers=headers(),json={
        **body,"chapter_id":"not-active"})
    if path=="quizzes":
        assert denied.status_code==409 and denied.json()["detail"]["code"]=="curated_question_unavailable"
    else:
        assert denied.status_code==422 and denied.json()["detail"]["code"]=="invalid_chapter"
    assert state==before and adapter.retrieve.call_count==0
    orch.generate.assert_not_awaited()


def test_exact_saved_flashcard_duplicate_is_not_persisted_again(learning):
    client,_,state,_,_,_=learning
    first=client.post("/learning/courses/INT1339/flashcards",headers=headers(),json=generation())
    assert first.status_code==200 and len(state["cards"])==1
    before=deepcopy(state)
    second=client.post("/learning/courses/INT1339/flashcards",headers=headers(),json=generation())
    assert second.status_code==409 and second.json()["detail"]["code"]=="NO_NEW_FLASHCARDS"
    assert state==before


def test_curated_quiz_ignores_malformed_provider_output_when_source_items_are_available(learning):
    client,_,state,orch,_,adapter=learning
    orch.generate.side_effect=None; orch.generate.return_value=LLMResult("success","fake","fake","INVALID JSON",0)
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    quiz=assert_curated_quiz_bypasses_unrelated_provider(response,state,orch,adapter)
    assert quiz["questions"] and all(item["question_id"].startswith("DT-INT1339-") for item in quiz["questions"])


def test_curated_quiz_keeps_source_grounding_when_provider_returns_forged_answer_fields(learning):
    client,_,state,orch,_,adapter=learning
    async def forged_fields(**kwargs):
        payload=json.loads(kwargs["prompt"])
        if "original_request" in payload: payload=payload["original_request"]
        return LLMResult("success","fake","fake",json.dumps({"questions":[{
            "question":"Phát biểu nào mô tả Python?",
            "correct_answer":"forged provider answer",
            "distractors":["Python is a database server.","Python is a hardware device.","Python is an image editor."],
            "explanation":"untrusted provider explanation",
            "answer_span_id":"not-a-span","evidence_id":"forged",
        }]}),0)
    orch.generate.side_effect=forged_fields
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    quiz=assert_curated_quiz_bypasses_unrelated_provider(response,state,orch,adapter)
    assert "forged provider answer" not in response.text
    assert quiz["sources"]


def test_curated_quiz_succeeds_without_calling_a_timed_out_provider(learning,caplog):
    client,_,state,orch,_,adapter=learning
    caplog.set_level(logging.INFO,logger="uvicorn.error")
    orch.generate.side_effect=None
    orch.generate.return_value=LLMResult(
        "error","ollama","qwen2.5:3b","SECRET_PROVIDER_BODY",30000,
        error_code="TIMEOUT_OR_NETWORK_ERROR")
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    quiz=assert_curated_quiz_bypasses_unrelated_provider(response,state,orch,adapter)
    events=quiz_events(caplog)
    assert {event["stage"] for event in events}=={
        "authorization_pre_generation","active_page_manifest","persistence",
        "artifact_persistence","response"}
    assert len({event["correlation_id"] for event in events})==1
    assert "SECRET_PROVIDER_BODY" not in caplog.text
    assert all(event["elapsed_ms"]>=0 for event in events)
    assert quiz["sources"]


def test_curated_quiz_succeeds_without_calling_a_rate_limited_provider(learning):
    client,_,state,orch,_,adapter=learning
    orch.generate.side_effect=None
    orch.generate.return_value=LLMResult(
        "error","groq","qwen/qwen3.8-27b","",10,error_code="HTTP_429",
        metadata={"provider_http_status":429,"retry_after_seconds":30})
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    quiz=assert_curated_quiz_bypasses_unrelated_provider(response,state,orch,adapter)
    assert quiz["questions"]


def test_curated_quiz_uses_the_verified_page_manifest_without_semantic_retrieval(learning,caplog):
    client,_,state,orch,_,adapter=learning
    caplog.set_level(logging.INFO,logger="uvicorn.error")
    orch.generate.reset_mock()
    adapter.retrieve.side_effect=DeepTutorError(
        "retrieval_timeout","Verified retrieval timed out.",status_code=504)
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    quiz=assert_curated_quiz_bypasses_unrelated_provider(response,state,orch,adapter)
    assert quiz["sources"] and adapter.retrieve.call_count==0


def test_flashcard_sql_failure_rolls_back_and_stops_loading(learning,caplog):
    client,store,state,orch,_,_=learning
    caplog.set_level(logging.INFO,logger="uvicorn.error")
    store.evidence.register_flashcards=MagicMock(side_effect=ValueError("persistence_failure"))
    response=client.post("/learning/courses/INT1339/flashcards",headers=headers(),json=generation())
    assert response.status_code==503
    assert response.json()["detail"]["code"]=="persistence_failure"
    assert not state["cards"] and not state["bindings"]
    assert [(event["stage"],event["result"]) for event in flashcard_events(caplog)][-4:]==[
        ("persistence","started"),("persistence","failed"),
        ("failure_classification","failed"),("response","failed")]
    orch.generate.assert_awaited_once()


def test_success_observability_reaches_persistence_without_private_content(learning,caplog):
    client,_,state,orch,_,_=learning
    caplog.set_level(logging.INFO,logger="uvicorn.error")
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    assert response.status_code==200 and len(state["definitions"])==1
    events=quiz_events(caplog)
    assert [(event["stage"],event["result"]) for event in events]==[
        ("authorization_pre_generation","passed"),("active_page_manifest","passed"),
        ("persistence","started"),("persistence","passed"),
        ("artifact_persistence","started"),("artifact_persistence","passed"),
        ("response","passed")]
    assert len({event["correlation_id"] for event in events})==1
    assert "trusted full lecture context" not in caplog.text
    assert "correct_option_id" not in caplog.text
    orch.generate.assert_not_awaited()


def test_quiz_persistence_failure_is_sanitized_and_observable(learning,caplog):
    client,store,state,orch,_,_=learning
    caplog.set_level(logging.INFO,logger="uvicorn.error")
    store.quizzes.save_quiz=MagicMock(side_effect=ValueError("persistence_failure"))
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    assert response.status_code==503
    assert response.json()["detail"]=={
        "code":"persistence_failure","message":"Learning request could not be completed."}
    assert [(event["stage"],event["result"]) for event in quiz_events(caplog)][-4:]==[
        ("persistence","started"),("persistence","failed"),
        ("failure_classification","failed"),("response","failed")]
    assert not state["definitions"] and not state["bindings"]
    assert "trusted full lecture context" not in caplog.text
    assert "correct_option_id" not in caplog.text
    orch.generate.assert_not_awaited()


def test_artifact_persistence_failure_is_sanitized_and_observable(learning,caplog):
    client,store,state,orch,_,_=learning
    caplog.set_level(logging.INFO,logger="uvicorn.error")
    store.put=MagicMock(side_effect=ValueError("persistence_failure"))
    response=client.post("/learning/courses/INT1339/quizzes",headers=headers(),json=generation())
    assert response.status_code==503
    assert response.json()["detail"]=={
        "code":"persistence_failure","message":"Learning request could not be completed."}
    events=[(event["stage"],event["result"]) for event in quiz_events(caplog)]
    assert events[-6:]==[("persistence","started"),("persistence","passed"),
                        ("artifact_persistence","started"),("artifact_persistence","failed"),
                        ("failure_classification","failed"),
                        ("response","failed")]
    assert len(state["definitions"])==1 and not state["bindings"]
    assert "trusted full lecture context" not in caplog.text
    assert "correct_option_id" not in caplog.text
    orch.generate.assert_not_awaited()


@pytest.mark.parametrize("path",["quizzes","flashcards"])
def test_learning_update_delete_never_sends_old_context_to_provider(learning,path):
    client,store,_,orch,pub,_=learning
    scope=next(iter(pub.ledger.snapshot().records.values()))
    from deeptutor_integration.contracts import AuthorizedCourseScope
    authorized=AuthorizedCourseScope(scope.moodle_course_id,scope.course_id,scope.kb_id,"owner",scope.source_namespace)
    pub.publish(authorized,document(
        "NEW_VERSION_ONLY establishes the sole active verified context for this test."))
    orch.generate.reset_mock()
    request=({"question":"Explain NEW_VERSION_ONLY in the current active material.",
              "topic":"NEW_VERSION_ONLY","count":1,"difficulty":"easy"}
             if path=="quizzes" else {**generation(),"scope_mode":"chapter","chapter_id":"1"})
    response=client.post("/learning/courses/INT1339/"+path,headers=headers(),json=request)
    if path=="quizzes":
        assert response.status_code==409 and response.json()["detail"]["code"]=="curated_question_unavailable"
        orch.generate.assert_not_awaited()
        return
    assert response.status_code==200, response.json().get("detail",{}).get("code")
    prompt=orch.generate.call_args.kwargs["prompt"]
    assert "NEW_VERSION_ONLY" in prompt and "trusted full lecture context" not in prompt
    pub.delete(authorized,"1"); orch.generate.reset_mock()
    after_delete={**request,"scope_mode":"chapter","chapter_id":"1"}
    denied=client.post("/learning/courses/INT1339/"+path,headers=headers(),json=after_delete)
    assert denied.status_code==422 and denied.json()["detail"]["code"]=="invalid_chapter"
    orch.generate.assert_not_awaited()


def test_owner_history_and_progress_are_never_taken_from_client(learning):
    client,_,_,_,_,_=learning
    client.post("/learning/courses/INT1339/chat",headers=headers(),json={"question":"Python?"})
    assert client.get("/learning/courses/INT1339/history",headers=headers("B")).status_code==403
    assert client.get("/learning/courses/OTHER/history",headers=headers("B")).json()["history"]==[]
    assert client.get("/learning/courses/OTHER/progress?student_id=A",headers=headers("B")).json()["topics"]==[]


def test_clear_history_deletes_only_the_authenticated_course_scope(learning):
    client,_,_,_,_,_=learning
    assert client.post("/learning/courses/INT1339/chat",headers=headers(),json={"question":"Python?"}).status_code==200
    assert client.post("/learning/courses/OTHER/chat",headers=headers("B"),json={"question":"No source available"}).status_code==200
    assert len(client.get("/learning/courses/OTHER/history",headers=headers("B")).json()["history"])==1
    deleted=client.delete("/learning/courses/INT1339/history",headers=headers())
    assert deleted.status_code==200 and deleted.json()=={"status":"cleared"}
    assert client.get("/learning/courses/INT1339/history",headers=headers()).json()["history"]==[]
    other=client.get("/learning/courses/OTHER/history",headers=headers("B"))
    assert other.status_code==200 and len(other.json()["history"])==1


def test_course_overview_is_authorized_active_only_and_has_no_private_learner_data(learning):
    client,_,state,_,_,_=learning
    before=deepcopy(state)
    response=client.get("/learning/courses/INT1339/overview",headers=headers())
    assert response.status_code==200
    assert response.json()=={"course_id":"INT1339","active_publication_count":2,"can_manage_documents":False}
    assert client.get("/learning/courses/INT1339/overview",headers=headers("B")).status_code==403
    assert client.get("/learning/courses/INT1339/overview").status_code==401
    assert state==before


def test_course_overview_exposes_management_capability_only_after_live_authorization(learning):
    client,store,_,orch,pub,_=learning
    from types import SimpleNamespace
    from fastapi import FastAPI
    class Access:
        owner_ref="owner"
        boundary=SimpleNamespace(capability_evidence=object())
        def __init__(self): self.actions=[]
        def scope(self,course_id,action=CourseAction.QUERY_COURSE):
            assert course_id=="INT1339"; self.actions.append(action)
            return AuthorizedCourseScope(9,"INT1339","int1339-python","owner","https://moodle.test")
    access=Access()
    app=FastAPI()
    app.include_router(create_verified_learning_router(lambda:access,pub,store,orch,
                       GroundedChatService(orch),RecommendationService(orch)))
    response=TestClient(app).get("/learning/courses/INT1339/overview")
    assert response.json()["can_manage_documents"] is True
    assert access.actions==[CourseAction.QUERY_COURSE,CourseAction.SYNC_COURSE_RESOURCE]


def test_lecturer_sync_requires_actual_capability_before_discovery(learning,monkeypatch):
    client,_,_,_,_,engine=learning
    from deeptutor_integration.moodle_trust import MoodleTrustBoundary
    discovery=MagicMock()
    monkeypatch.setattr(MoodleTrustBoundary,"discover",discovery)
    before=engine.publish.call_count
    assert client.post("/learning/courses/INT1339/documents/1/sync",headers=headers()).status_code==503
    assert client.post("/learning/courses/INT1339/documents/1/sync",headers=headers("B")).status_code==403
    discovery.assert_not_called(); assert engine.publish.call_count==before


def test_publication_unpublish_checks_management_scope_and_supports_resync(learning,runtime):
    from types import SimpleNamespace
    from fastapi import HTTPException

    _,store,state,orch,pub,_=learning
    _,_,scope,_,_,_=runtime
    bank_document=next(item["source_binding"]["document_id"] for item in load_curated_question_bank()["questions"]
                       if item["course_code"]=="INT1339" and item["topic"]=="Functions")
    pub.delete(scope,bank_document)
    pub.publish(scope,document("Verified Moodle test source content. "*20))
    learning_state_before=deepcopy(state)
    calls=[]

    class Access:
        def __init__(self):
            self.owner_ref=scope.owner_ref
            self.boundary=SimpleNamespace(capability_evidence=object())
            self._token="test-token"
            self.can_manage=False

        def scope(self,course_id,action=CourseAction.QUERY_COURSE):
            calls.append(action)
            if course_id!=scope.course_key or (action==CourseAction.SYNC_COURSE_RESOURCE and not self.can_manage):
                raise HTTPException(403,detail={"code":"course_access_denied"})
            return scope

        def project(self,context):
            return scope

        def reauthorize(self,authorized_scope,action=CourseAction.QUERY_COURSE):
            if authorized_scope!=scope:
                raise HTTPException(403,detail={"code":"course_access_denied"})
            return self.scope(scope.course_key,action)

    access=Access()
    resource=SimpleNamespace(document_id="1",resource_id=1,filename="lecture.md")
    access.boundary.discover=MagicMock(return_value=(object(),[resource]))
    access.boundary.download=MagicMock(return_value=SourceDocument(
        document_id="1",course_id=scope.course_key,filename="lecture.md",mime_type="text/markdown",
        source="moodle",metadata={"moodle_namespace":scope.source_namespace,
                                  "moodle_course_id":scope.moodle_course_id,"moodle_resource_id":1},
        content=("Verified Moodle test source content. "*20).encode("utf-8")))
    app=FastAPI()
    app.include_router(create_verified_learning_router(
        lambda:access,pub,store,orch,GroundedChatService(orch),RecommendationService(orch)))
    client=TestClient(app)

    denied=client.delete(f"/learning/courses/{scope.course_key}/documents/1")
    assert denied.status_code==403
    assert len(pub.documents(scope))==1
    access.boundary.discover.assert_not_called()

    access.can_manage=True
    deleted=client.delete(f"/learning/courses/{scope.course_key}/documents/1")
    assert deleted.status_code==200 and deleted.json()["retired_versions"]==1
    assert client.get(f"/learning/courses/{scope.course_key}/documents").json()["publications"]==[]

    restored=client.post(f"/learning/courses/{scope.course_key}/documents/1/sync")
    assert restored.status_code==200,restored.text
    assert restored.json()["status"]=="ACTIVE"
    assert len(client.get(f"/learning/courses/{scope.course_key}/documents").json()["publications"])==1
    access.boundary.discover.assert_called_once()
    assert CourseAction.SYNC_COURSE_RESOURCE in calls
    assert state==learning_state_before


def test_curated_flashcard_deck_is_source_scoped_stable_and_does_not_call_llm(learning,monkeypatch,caplog):
    client,store,_state,orch,pub,_adapter=learning
    bank=load_curated_flashcard_bank(); binding=bank["documents"][0]
    active={"course_id":binding["course_code"],"document_id":binding["document_id"],
        "document_version_id":binding["document_version_id"],"filename":binding["active_filename"],
        "source_sha256":binding["sha256"],"artifact_sha256":binding["publication_artifact_sha256"],
        "status":"ACTIVE"}
    monkeypatch.setattr(pub,"documents",lambda _scope:[active])
    store.curated_flashcard_review_states=lambda _scope:{}
    store.persist_curated_flashcards=MagicMock()
    calls=orch.generate.await_count
    request={"count":5,"difficulty":"mixed","document_id":binding["document_id"]}
    response=client.post("/learning/courses/INT1339/flashcard-decks",headers=headers(),json=request)
    assert response.status_code==200,f"{response.text} {flashcard_events(caplog)}"
    data=response.json()
    assert data["source_mode"]=="curated_bank" and data["available_count"]==30
    assert data["selected_count"]==5 and data["assessment_eligible"] is False
    assert len({card["curated_card_id"] for card in data["flashcards"]})==5
    assert all(card["source"]["document_id"]==binding["document_id"] for card in data["flashcards"])
    first_ids=[card["flashcard_id"] for card in data["flashcards"]]
    again=client.post("/learning/courses/INT1339/flashcard-decks",headers=headers(),json=request).json()
    assert [card["flashcard_id"] for card in again["flashcards"]]==first_ids
    assert orch.generate.await_count==calls
    assert store.persist_curated_flashcards.call_count==2


def test_curated_flashcard_deck_zero_match_is_clear_and_writes_nothing(learning,monkeypatch):
    client,store,_state,orch,pub,_adapter=learning
    bank=load_curated_flashcard_bank(); binding=bank["documents"][0]
    monkeypatch.setattr(pub,"documents",lambda _scope:[{"course_id":binding["course_code"],"document_id":binding["document_id"],
        "document_version_id":binding["document_version_id"],"source_sha256":binding["sha256"],
        "artifact_sha256":binding["publication_artifact_sha256"],"status":"ACTIVE"}])
    store.curated_flashcard_review_states=lambda _scope:{}
    store.persist_curated_flashcards=MagicMock()
    calls=orch.generate.await_count
    response=client.post("/learning/courses/INT1339/flashcard-decks",headers=headers(),json={
        "count":5,"difficulty":"mixed","topic":"No eligible cards"})
    assert response.status_code==409
    assert response.json()["detail"]["code"]=="curated_flashcard_unavailable"
    assert "0 thẻ" in response.json()["detail"]["message"]
    assert not store.persist_curated_flashcards.called
    assert orch.generate.await_count==calls


def test_curated_flashcard_review_persists_with_public_context_contract(learning,monkeypatch):
    client,store,state,_orch,pub,_adapter=learning
    binding=load_curated_flashcard_bank()["documents"][0]
    active={"course_id":binding["course_code"],"document_id":binding["document_id"],
        "document_version_id":binding["document_version_id"],"filename":binding["active_filename"],
        "source_sha256":binding["sha256"],"artifact_sha256":binding["publication_artifact_sha256"],
        "status":"ACTIVE"}
    monkeypatch.setattr(pub,"documents",lambda _scope:[active])
    store.curated_flashcard_review_states=lambda _scope:{}
    deck=client.post("/learning/courses/INT1339/flashcard-decks",headers=headers(),json={
        "count":1,"difficulty":"mixed","document_id":binding["document_id"]})
    assert deck.status_code==200,deck.text
    card=deck.json()["flashcards"][0]
    reviewed=client.post(f"/learning/flashcards/{card['flashcard_id']}/reviews",headers=headers(),json={
        "rating":"HARD","review_id":"curated-context-review"})
    assert reviewed.status_code==200,reviewed.text
    assert reviewed.json()["status"]=="RECORDED"
    assert len(state["reviews"])==1 and len(state["events"])==1
    assert not state["attempts"]
    monkeypatch.setattr(pub,"documents",lambda _scope:[])
    revoked=client.post(f"/learning/flashcards/{card['flashcard_id']}/reviews",headers=headers(),json={
        "rating":"EASY","review_id":"retired-context-review"})
    assert revoked.status_code==409
    assert len(state["reviews"])==1 and len(state["events"])==1
