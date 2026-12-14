from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lms-dlu-demo"))
from agent_evidence_policy import REJECTED_PYTHON_ITEMS, REVIEWED_ITEMS, resolve_topic, assess_question
from curated_flashcard_bank import load_curated_flashcard_bank
from personalized_learning import (
    PersonalizedLearningService,
    _source_details,
    build_learning_profile,
    canonical_topic_id,
    order_study_tasks,
)


def quiz_rows(owner="student-a", count=3, correct=False):
    return [{
        "attempt_id": f"attempt-{owner}-{index}", "question_id": f"q-{index}",
        "topic": "Vòng lặp while", "question": "Khi nào while tiếp tục?",
        "options": [{"id": "yes", "text": "Khi điều kiện đúng"}, {"id": "no", "text": "Khi điều kiện sai"}],
        "correct_option_id": "yes", "selected_option_id": "yes" if correct else "no",
        "correct": correct, "assessment_quality": "reliable", "submitted_at": datetime(2026, 12, index + 1, tzinfo=timezone.utc),
        "sources": [{"document_id": "doc-a", "page": 7, "source_id": "chunk-a",
                     "version": "v1", "content_hash": "hash-a"}],
    } for index in range(count)]


def test_profile_separates_students_and_keeps_low_evidence_uncertain():
    struggling = build_learning_profile(owner_ref="student-a", course_id="INT1339",
        quiz_rows=quiz_rows("student-a", count=5), review_rows=[])
    successful = build_learning_profile(owner_ref="student-b", course_id="INT1339",
        quiz_rows=quiz_rows("student-b", correct=True), review_rows=[])

    assert struggling["owner_ref"] == "student-a"
    assert struggling["weak_topics"] == [{
        "topic_id": "while", "topic": "Vòng lặp while", "mastery_score": 0.0,
        "evidence_count": 5, "confidence": "MEDIUM"}]
    assert len(struggling["wrong_answers"]) == 5
    assert struggling["repeated_mistakes"] == []  # distinct fixture items
    assert successful["weak_topics"] == []
    assert successful["topic_mastery"][0]["mastery_score"] == 100.0
    assert successful["overall_mastery_status"] == "unknown"

    low_evidence = build_learning_profile(owner_ref="student-c", course_id="INT1339",
        quiz_rows=quiz_rows("student-c", count=3), review_rows=[])
    assert low_evidence["weak_topics"] == []
    assert low_evidence["under_assessed_topics"][0]["evidence_count"] == 3


def test_flashcard_self_rating_records_practice_without_assigning_mastery():
    profile = build_learning_profile(owner_ref="student-a", course_id="INT1339", quiz_rows=[],
        review_rows=[{"topic": "Dictionary", "rating": "AGAIN", "flashcard_id": "card-a"}])
    topic = profile["topic_mastery"][0]
    assert topic["topic_id"] == "dictionary"
    assert topic["mastery_score"] is None
    assert topic["evidence_count"] == 0
    assert topic["flashcard_review_count"] == 1
    assert profile["under_assessed_topics"][0]["topic"] == "Dictionary"


class FakeArtifacts:
    def __init__(self):
        self.items = {}

    def put(self, kind, identifier, scope, payload):
        self.items[(kind, identifier)] = {"owner_ref": scope.owner_ref,
            "course_id": scope.course_key, "payload": payload}

    def create_study_plan(self, scope, plan):
        self.put("study_plan",plan["plan_id"],scope,plan)
        return plan

    def list(self, kind, scope):
        return [item for (item_kind, _), item in self.items.items()
                if item_kind == kind and item["owner_ref"] == scope.owner_ref
                and item["course_id"] == scope.course_key]

    def get(self, kind, identifier):
        return self.items[(kind, identifier)]


class FakePublications:
    def active_source_bindings(self, scope):
        return {"doc-a": {("chunk-a", "v1", "hash-a")}}

    def documents(self, scope):
        return [{"document_id": "doc-a", "filename": "Python.pdf"}]

    def reviewed_page_binding_is_active(self, scope, binding):
        return False


class ActiveBankPublications(FakePublications):
    def __init__(self):
        bank=load_curated_flashcard_bank()
        self.docs=[{"course_id":item["course_code"],"document_id":item["document_id"],
            "document_version_id":item["document_version_id"],"source_sha256":item["sha256"],
            "artifact_sha256":item["publication_artifact_sha256"],"filename":item["active_filename"],
            "status":"ACTIVE"} for item in bank["documents"] if item["course_code"]=="INT1339"]
    def documents(self,scope): return self.docs
    def active_source_bindings(self,scope): return {item["document_id"]:set() for item in self.docs}


class ApprovedPagePublications(FakePublications):
    def __init__(self, active=True):
        self.active = active
        self.checked = []
        item = REVIEWED_ITEMS["INT1339-A02-r1"]
        self.document_id = item["active_document_id"]

    def documents(self, scope):
        return [{"document_id": self.document_id, "filename": "Chuong 1.pdf"}]

    def active_source_bindings(self, scope):
        return {self.document_id:set()}

    def reviewed_page_binding_is_active(self, scope, binding):
        self.checked.append(binding)
        return self.active


def reviewed_wrong_profile():
    item = REVIEWED_ITEMS["INT1339-A02-r1"]
    question = item["question"]
    wrong_option = next(option["id"] for option in question["options"]
                        if option["id"] != question["correct_option_id"])
    row = {"attempt_id":"attempt-a", "question_id":item["question_id"],
        "topic":"functions", "question":question["question"], "options":question["options"],
        "correct_option_id":question["correct_option_id"], "selected_option_id":wrong_option,
        "correct":False, "assessment_quality":"reliable", "assessment_reason":"operator_approved_source_bound_item",
        "assessment_item":item["fingerprint"], "submitted_at":"2026-12-13T03:08:33+00:00",
        "sources":[{"source_id":item["active_source_id"], "document_id":item["active_document_id"],
            "version":item["active_source_version"], "content_hash":item["active_source_content_hash"],
            "page":item["page"], "provenance_status":"verified"}]}
    return build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=[row],review_rows=[])


def test_single_reliable_wrong_answer_prioritizes_exact_approved_page_without_weak_mastery():
    publications = ApprovedPagePublications()
    service = PersonalizedLearningService(lambda: None, FakeArtifacts(), publications)
    scope = SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    profile = reviewed_wrong_profile()

    assert profile["weak_topics"] == []
    assert profile["topic_mastery"][0]["evidence_count"] == 1
    tasks = service.plan_tasks(scope,profile)
    assert [task["task_type"] for task in tasks] == ["review_material","tutor_review"]
    assert all(task["topic_id"] == "functions" for task in tasks)
    assert "một câu trả lời chưa chính xác" in tasks[0]["reason"]
    assert "Chuong 1.pdf · trang 2" in tasks[0]["reason"]
    assert tasks[0]["source_materials"][0]["pages"] == 2
    assert publications.checked  # exact page, version and fingerprint were revalidated


def test_cold_start_chapter_materials_use_introductory_numeric_order():
    publications=FakePublications()
    publications.documents=lambda _scope:[
        {"document_id":"3","filename":"Chuong 3.pdf"},
        {"document_id":"1","filename":"Chuong 1.pdf"},
        {"document_id":"2","filename":"Chuong 2.pdf"},
    ]
    service=PersonalizedLearningService(lambda:None,FakeArtifacts(),publications)
    scope=SimpleNamespace(owner_ref="student-b",course_key="INT1339")
    materials=service.course_materials(scope)
    assert [item["title"] for item in materials]==[
        "Chuong 1.pdf","Chuong 2.pdf","Chuong 3.pdf"]


def test_targeted_quiz_task_uses_approved_difficulty_only_for_its_bound_active_pdf(monkeypatch):
    item = REVIEWED_ITEMS["INT1339-A02-r1"]
    monkeypatch.setattr("personalized_learning.assess_question",
        lambda _course, _topic, question, _sources: ("reliable", "synthetic", question["question_id"]))
    rows=[]
    for index in range(5):
        row=quiz_rows(count=1)[0]
        row.update(question_id=f"functions-{index}",topic="Hàm trong Python")
        row["sources"]=[{"source_id":item["active_source_id"],
            "document_id":item["active_document_id"],"version":item["active_source_version"],
            "content_hash":item["active_source_content_hash"],"page":item["page"],
            "provenance_status":"verified"}]
        rows.append(row)
    scope=SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=rows,review_rows=[])
    service=PersonalizedLearningService(lambda:None,FakeArtifacts(),ApprovedPagePublications())
    quiz=next(task for task in service.plan_tasks(scope,profile) if task["task_type"]=="targeted_quiz")
    assert quiz["quiz_difficulty"]==item["difficulty"]=="easy"
    assert quiz["source_materials"][0]["document_id"]==item["active_document_id"]


def test_plan_source_cap_keeps_exact_reviewed_page_ahead_of_older_chunk_refs():
    publications = ApprovedPagePublications()
    publications.active_source_bindings = lambda scope: {publications.document_id: {("old-chunk", "v1", "old-hash")}}
    service = PersonalizedLearningService(lambda: None, FakeArtifacts(), publications)
    scope = SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    profile = reviewed_wrong_profile()
    profile["wrong_answers"][0]["sources"].insert(0, {
        "source_id":"old-chunk", "document_id":publications.document_id,
        "version":"v1", "content_hash":"old-hash", "provenance_status":"verified"})

    material = service.plan_tasks(scope,profile)[0]

    assert material["source_materials"][0]["pages"] == 2
    assert "Chuong 1.pdf · trang 2" in material["reason"]


def test_new_single_error_can_precede_an_older_repeated_mistake():
    publications = ApprovedPagePublications()
    service = PersonalizedLearningService(lambda: None,FakeArtifacts(),publications)
    profile = reviewed_wrong_profile()
    profile["under_assessed_topics"].append({"topic_id":"factorial-recursion",
        "topic":"Giai thừa đệ quy","evidence_count":1,"confidence":"LOW"})
    profile["repeated_mistakes"] = [{"topic_id":"factorial-recursion",
        "reliable_wrong_count":3,"last_wrong_at":"2026-12-12T10:00:00+00:00",
        "recommendation":"Prior repeated-error recommendation."}]
    scope = SimpleNamespace(owner_ref="student-a",course_key="INT1339")

    tasks = service.plan_tasks(scope,profile)

    assert tasks[0]["topic_id"] == "functions"
    assert "một câu trả lời chưa chính xác" in tasks[0]["reason"]


def test_plan_evaluation_persists_new_observed_error_material_and_tutor_recommendation():
    artifacts = FakeArtifacts(); state = {}
    scope = SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    service = PersonalizedLearningService(lambda: FakeConnection(state),artifacts,ApprovedPagePublications())
    prior = {"plan_id":"plan-a","owner_ref":"student-a","course_id":"INT1339",
        "created_at":"2026-12-01T00:00:00+00:00","tasks":[
            {"task_id":"material-functions","task_type":"review_material","topic_id":"functions",
             "topic":"Hàm trong Python","status":"pending","source_materials":[],"reason":"old generic task"},
            {"task_id":"tutor-recursion","task_type":"tutor_review","topic_id":"recursion",
             "topic":"Đệ quy","status":"pending","source_materials":[],"reason":"old topic"}]}
    artifacts.put("study_plan","plan-a",scope,prior)

    updated = service.evaluate_plan(scope,"plan-a",reviewed_wrong_profile())

    material = next(task for task in updated["tasks"] if task["task_id"]=="material-functions")
    tutor = next(task for task in updated["tasks"] if task["task_type"]=="tutor_review" and task["topic_id"]=="functions")
    old_tutor = next(task for task in updated["tasks"] if task["task_id"]=="tutor-recursion")
    assert "Chuong 1.pdf · trang 2" in material["reason"]
    assert material["source_materials"][0]["pages"] == 2
    assert tutor["status"] == "pending"
    assert old_tutor["status"] == "superseded"
    assert state["committed"] is True


class FakeConnection:
    def __init__(self, state):
        self.state = state
        self.rowcount = 1

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self):
        return self

    def execute(self, _sql, payload, plan_id, owner_ref, course_id, _original):
        self.state["update"] = (json.loads(payload), plan_id, owner_ref, course_id)
        return self

    def commit(self):
        self.state["committed"] = True


def test_plan_is_persisted_with_owner_course_and_official_materials():
    scope = SimpleNamespace(owner_ref="student-a", course_key="INT1339")
    artifacts = FakeArtifacts()
    service = PersonalizedLearningService(lambda: None, artifacts, FakePublications())
    profile = build_learning_profile(owner_ref="student-a", course_id="INT1339",
        quiz_rows=quiz_rows(count=5), review_rows=[])

    plan = service.create_plan(scope, profile)
    assert artifacts.get("study_plan", plan["plan_id"])["owner_ref"] == "student-a"
    assert {task["task_type"] for task in plan["tasks"]} == {"review_material", "targeted_quiz"}
    assert all(task["topic_id"] == "while" for task in plan["tasks"])
    assert all(task["source_materials"][0]["document_id"] == "doc-a" for task in plan["tasks"])
    quiz_task = next(task for task in plan["tasks"] if task["task_type"] == "targeted_quiz")
    assert "quiz_difficulty" not in quiz_task  # the fixture document is not the approved source
    assert service.current_plan(scope) == plan


def test_different_students_receive_plans_from_their_own_learning_evidence():
    artifacts = FakeArtifacts()
    service = PersonalizedLearningService(lambda: None, artifacts, FakePublications())
    scope_a = SimpleNamespace(owner_ref="student-a", course_key="INT1339")
    scope_b = SimpleNamespace(owner_ref="student-b", course_key="INT1339")
    profile_a = build_learning_profile(owner_ref="student-a", course_id="INT1339",
        quiz_rows=quiz_rows("student-a", count=5), review_rows=[])
    profile_b = build_learning_profile(owner_ref="student-b", course_id="INT1339",
        quiz_rows=quiz_rows("student-b", count=5, correct=True), review_rows=[])

    plan_a = service.create_plan(scope_a, profile_a)
    plan_b = service.create_plan(scope_b, profile_b)
    assert [task["task_type"] for task in plan_a["tasks"]] == [
        "review_material", "targeted_quiz"]
    assert all(task["topic_id"] == "while" for task in plan_a["tasks"])
    assert all(task["task_type"] == "introductory_material" for task in plan_b["tasks"])


def test_agent_flashcard_task_uses_exact_active_topic_and_pdf_binding():
    publications=ActiveBankPublications(); artifacts=FakeArtifacts()
    service=PersonalizedLearningService(lambda:None,artifacts,publications)
    scope=SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",
        quiz_rows=quiz_rows(count=5),review_rows=[])
    plan=service.create_plan(scope,profile)
    task=next(item for item in plan["tasks"] if item["task_type"]=="generate_flashcard")
    assert resolve_topic("INT1339",task["topic"])[0]=="while"
    assert task["flashcard_difficulty"]=="mixed"
    assert len(task["source_materials"])==1
    source=task["source_materials"][0]
    assert source["document_id"]==publications.docs[2]["document_id"]
    assert source["page_evidence_kind"]=="verified_original_pdf_page"


def test_difficult_self_rating_prompts_practice_without_creating_assessed_mastery():
    publications=ActiveBankPublications(); service=PersonalizedLearningService(lambda:None,FakeArtifacts(),publications)
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=[],review_rows=[{
        "topic":"Functions","rating":"AGAIN","flashcard_id":"old-card",
        "reviewed_at":"2026-12-14T11:00:00+00:00",
        "sources":[{"document_id":publications.docs[0]["document_id"],"page":2}],
    }])
    assert profile["weak_topics"]==[]
    assert profile["topic_mastery"][0]["evidence_count"]==0
    tasks=service.plan_tasks(SimpleNamespace(owner_ref="student-a",course_key="INT1339"),profile)
    task=next(item for item in tasks if item["task_type"]=="generate_flashcard")
    assert task["topic"]=="Functions"
    assert "AGAIN" in task["reason"]
    assert task["source_materials"][0]["document_id"]==publications.docs[0]["document_id"]


def test_evaluation_rejects_other_students_plan():
    artifacts = FakeArtifacts()
    owner_scope = SimpleNamespace(owner_ref="student-a", course_key="INT1339")
    service = PersonalizedLearningService(lambda: None, artifacts, FakePublications())
    artifacts.put("study_plan", "plan-a", owner_scope,
        {"owner_ref": "student-a", "course_id": "INT1339", "tasks": [], "created_at": ""})
    other_scope = SimpleNamespace(owner_ref="student-b", course_key="INT1339")
    with pytest.raises(ValueError, match="learning_scope_forbidden"):
        service.evaluate_plan(other_scope, "plan-a", {"recent_activity": []})


def test_evaluation_completes_only_new_matching_topic_activity_and_persists_scope():
    artifacts = FakeArtifacts()
    state = {}
    scope = SimpleNamespace(owner_ref="student-a", course_key="INT1339")
    service = PersonalizedLearningService(lambda: FakeConnection(state), artifacts, FakePublications())
    payload = {"plan_id": "plan-a", "owner_ref": "student-a", "course_id": "INT1339",
        "created_at": "2026-12-01T00:00:00+00:00", "tasks": [
            {"task_id": "task-a", "task_type": "targeted_quiz", "topic_id": "while", "status": "pending"},
            {"task_id": "task-b", "task_type": "targeted_quiz", "topic_id": "for", "status": "pending"},
        ]}
    artifacts.put("study_plan", "plan-a", scope, payload)
    profile = {"recent_activity": [
        {"activity_type": "quiz_answer", "assessment_quality": "reliable", "topic_id": "while", "timestamp": "2026-12-02 00:00:00"},
        {"activity_type": "quiz_answer", "assessment_quality": "reliable", "topic_id": "for", "timestamp": "2026-11-30 00:00:00"},
    ]}

    result = service.evaluate_plan(scope, "plan-a", profile)
    assert [task["status"] for task in result["tasks"]] == ["completed", "pending"]
    assert state["committed"] is True
    assert state["update"][1:] == ("plan-a", "student-a", "INT1339")


def test_flashcard_task_completes_only_after_good_or_easy_review_after_the_plan():
    artifacts = FakeArtifacts()
    state = {}
    scope = SimpleNamespace(owner_ref="student-a", course_key="INT1339")
    service = PersonalizedLearningService(lambda: FakeConnection(state), artifacts, FakePublications())
    plan = {"owner_ref": "student-a", "course_id": "INT1339",
        "created_at": "2026-12-01T00:00:00+00:00", "tasks": [{
            "task_id": "task-card", "task_type": "generate_flashcard", "topic_id": "while", "status": "pending"}]}
    artifacts.put("study_plan", "plan-card", scope, plan)
    before_plan_review = {"recent_activity": [{"activity_type": "flashcard_review", "topic_id": "while",
        "timestamp": "2026-11-30T00:00:00+00:00", "rating": "GOOD", "card_created_at": "2026-11-01T00:00:00+00:00"}]}
    assert service.evaluate_plan(scope, "plan-card", before_plan_review)["tasks"][0]["status"] == "pending"
    difficult = {"recent_activity": [{"activity_type": "flashcard_review", "topic_id": "while",
        "timestamp": "2026-12-02T00:00:00+00:00", "rating": "AGAIN", "card_created_at": "2026-11-01T00:00:00+00:00"}]}
    assert service.evaluate_plan(scope, "plan-card", difficult)["tasks"][0]["status"] == "pending"
    reviewed = {"recent_activity": [{"activity_type": "flashcard_review", "topic_id": "while",
        "timestamp": "2026-12-02T00:00:00+00:00", "rating": "GOOD", "card_created_at": "2026-11-01T00:00:00+00:00"}]}
    assert service.evaluate_plan(scope, "plan-card", reviewed)["tasks"][0]["status"] == "completed"


def test_topic_id_is_stable_for_vietnamese_labels():
    assert canonical_topic_id("  Vòng lặp While  ") == "vong-lap-while"
    assert canonical_topic_id("Đệ quy") == "de-quy"


def test_pilot_catalog_preserves_subtopics_and_excludes_document_labels():
    assert resolve_topic("INT1339","recursion")[:1] == ("recursion",)
    assert resolve_topic("INT1339","giai thừa đệ quy")[2] == "recursion"
    assert resolve_topic("INT1339","Đệ quy và điều kiện dừng")[0] == "recursion-base-case"
    assert resolve_topic("INT1339","while else")[2] == "while"
    assert resolve_topic("INT1339","Chuong 3.pdf") is None
    assert resolve_topic("OTHER","while")[0] != resolve_topic("INT1339","while")[0]
    assert resolve_topic("OTHER","C#")[0] != resolve_topic("OTHER","C++")[0]


def test_quiz_retakes_are_grouped_but_do_not_inflate_mastery_and_bad_items_stay_in_history():
    assert all(len(item)==64 for item in REJECTED_PYTHON_ITEMS)
    rows=quiz_rows(count=5)
    for row in rows:
        row["assessment_item"]="reviewed-while-item"
    rows[-1]["correct"]=True
    rows[-1]["selected_option_id"]="yes"
    rows.append({**rows[0],"assessment_quality":"invalid","assessment_item":"invalid-other",
                 "assessment_reason":"answer_in_stem"})
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=rows,review_rows=[])
    assert profile["topic_mastery"][0]["evidence_count"]==1
    assert profile["topic_mastery"][0]["mastery_score"]==100
    assert profile["overall_mastery"] is None and not profile["weak_topics"]
    assert profile["repeated_mistakes"][0]["reliable_wrong_count"]==4
    assert profile["assessment_quality"]=={"reliable":5,"unverified":0,"invalid":1}
    assert any(row["assessment_reason"]=="answer_in_stem" for row in profile["wrong_answers"])
    assert assess_question("INT1339","while",rows[0],[])[0]=="unverified"


def test_source_page_recovery_requires_matching_document_version_and_chunk_hash():
    source={"source_id":"chunk-a","document_id":"doc-a","version":"v1","content_hash":"hash-a"}
    receipt={"context":{"chunks":[{"source_ref":"chunk-a","document_id":"doc-a",
              "document_version_id":"v1","content_sha256":"hash-a","page":7}]}}
    assert _source_details([source],json.dumps(receipt))[0]["page"]==7
    assert "page" not in _source_details([{**source,"version":"v2"}],json.dumps(receipt))[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("order,expected",[
    ([2,3,0,1],["review-b","quiz-b","review-a","quiz-a"]),
    ([3,2,0,1],["review-a","quiz-a","review-b","quiz-b"]),
    ([0,1,2,9],["review-a","quiz-a","review-b","quiz-b"]),
])
async def test_local_model_can_only_order_valid_server_proposed_activities(order,expected):
    class Provider:
        base_url="http://127.0.0.1:11434"

        async def generate(self, **kwargs):
            candidates=json.loads(kwargs["prompt"])["activities"]
            assert set(candidates[0])=={"number","topic","task_type"}
            return SimpleNamespace(status="success",content=json.dumps({"order":order}))

    tasks=[{"task_id":f"{activity}-{topic}","topic_id":topic,"topic":topic,"task_type":kind}
           for topic in ("a","b") for activity,kind in (
               ("review","review_material"),("quiz","targeted_quiz"))]
    ordered=await order_study_tasks(Provider(),tasks)
    assert [task["task_id"] for task in ordered]==expected
