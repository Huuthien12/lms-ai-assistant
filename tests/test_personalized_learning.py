from datetime import datetime, timezone
from copy import deepcopy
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
    adaptive_learning_needs,
    summarize_learning_tasks,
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


def test_profile_reports_practice_performance_and_recency_without_assessed_mastery():
    now=datetime(2026,12,14,tzinfo=timezone.utc)
    rows=[]
    for index,correct in enumerate((True,False,False)):
        row=quiz_rows(count=1,correct=correct)[0]
        row.update(question_id=f"practice-{index}",assessment_quality="unverified",
                   assessment_reason="generated_practice",submitted_at=now.replace(day=10+index))
        rows.append(row)
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=rows,
        review_rows=[{"topic":"Vòng lặp while","rating":"AGAIN","flashcard_id":"card-1",
                      "reviewed_at":now.replace(day=13)}],now=now)
    topic=next(item for item in profile["topic_mastery"] if item["topic_id"]=="while")
    assert topic["mastery_score"] is None and topic["evidence_count"]==0
    assert topic["practice_quiz"]=={"correct":1,"incorrect":2,"distinct_items":3,
                                    "accuracy_percent":33.33}
    assert profile["last_activity_at"]==now.replace(day=13).isoformat()
    assert profile["activity_recency_days"]==1
    assert profile["data_sufficiency"]=={"assessment":"insufficient","practice":"available",
                                         "activity":"available"}


def test_mistake_analysis_requires_recurrence_for_a_hypothesis():
    single=quiz_rows(count=1)[0]
    single["assessment_quality"]="unverified"
    one=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=[single],review_rows=[])
    assert one["mistake_analysis"][0]["mistake_category"]=="unknown_or_insufficient_evidence"
    assert one["mistake_analysis"][0]["possible_misunderstanding"] is None
    repeated=[{**single,"question_id":"same-item","submitted_at":datetime(2026,12,day,tzinfo=timezone.utc)}
              for day in (12,13)]
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=repeated,review_rows=[])
    analysis=profile["mistake_analysis"][0]
    assert analysis["mistake_category"]=="logic_or_control_flow"
    assert analysis["evidence_strength"]=="repeated_same_item"
    assert analysis["observed_evidence"]["repeat_count"]==2
    assert analysis["source_references"]==single["sources"]


def test_adaptive_needs_explain_practice_without_changing_mastery_policy():
    now=datetime(2026,12,14,tzinfo=timezone.utc)
    rows=[]
    for index,correct in enumerate((False,False,True)):
        row=quiz_rows(count=1,correct=correct)[0]
        row.update(question_id=f"practice-{index}",assessment_quality="unverified",
                   submitted_at=now.replace(day=10+index))
        rows.append(row)
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=rows,
        review_rows=[],now=now)
    needs=adaptive_learning_needs(profile)
    assert needs[0]["reason_code"]=="low_practice_performance"
    assert needs[0]["priority"]==70
    assert needs[0]["supporting_evidence"]["distinct_items"]==3
    assert "practice" in needs[0]["explanation"]
    assert profile["overall_mastery_status"]=="unknown"


def test_new_correct_practice_removes_low_practice_priority_without_claiming_mastery():
    struggling_rows=[]
    for index in range(2):
        row=quiz_rows(count=1,correct=False)[0]
        row.update(question_id=f"practice-{index}",assessment_quality="unverified",
                   assessment_reason="generated_practice")
        struggling_rows.append(row)
    struggling=build_learning_profile(owner_ref="student-a",course_id="INT1339",
        quiz_rows=struggling_rows,review_rows=[])
    before=adaptive_learning_needs(struggling)[0]
    assert before["reason_code"]=="low_practice_performance"
    assert before["recommended_activity"]=="targeted_quiz"

    improved_rows=list(struggling_rows)
    for index in range(2,5):
        row=quiz_rows(count=1,correct=True)[0]
        row.update(question_id=f"practice-{index}",assessment_quality="unverified",
                   assessment_reason="generated_practice")
        improved_rows.append(row)
    improved=build_learning_profile(owner_ref="student-a",course_id="INT1339",
        quiz_rows=improved_rows,review_rows=[])
    after=adaptive_learning_needs(improved)[0]
    topic=next(item for item in improved["topic_mastery"] if item["topic_id"]=="while")
    assert topic["practice_quiz"]["accuracy_percent"]==60.0
    assert all(item["reason_code"]!="low_practice_performance"
               for item in adaptive_learning_needs(improved))
    assert after["reason_code"]=="insufficient_evidence"
    assert after["priority"]==50
    assert improved["overall_mastery_status"]=="unknown"


@pytest.mark.asyncio
@pytest.mark.parametrize("failure",["timeout","malformed"])
async def test_planner_timeout_or_malformed_output_falls_back_to_server_order(failure):
    class Provider:
        base_url="http://127.0.0.1:11434"

        async def generate(self,**kwargs):
            if failure=="timeout":
                raise TimeoutError("local planner timeout")
            return SimpleNamespace(status="success",content="not-json")

    tasks=[{"task_id":"review-a","topic_id":"a","topic":"A","task_type":"review_material"},
           {"task_id":"quiz-a","topic_id":"a","topic":"A","task_type":"targeted_quiz"}]
    ordered=await order_study_tasks(Provider(),tasks)
    assert ordered==tasks


def test_higher_priority_repeated_mistake_is_not_overridden_by_lower_practice_signal():
    rows=[]
    for index in range(2):
        row=quiz_rows(count=1)[0]
        row.update(question_id="same-practice-item",assessment_quality="unverified",
            submitted_at=f"2026-12-{12+index}T00:00:00+00:00")
        rows.append(row)
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=rows,review_rows=[])
    need=adaptive_learning_needs(profile)[0]
    assert need["reason_code"]=="recent_repeated_mistakes"
    assert need["priority"]==90 and need["supporting_evidence"]["wrong_count"]==2


def test_task_profile_snapshot_counts_only_persisted_current_lifecycle_states():
    snapshot=summarize_learning_tasks({"plan_id":"plan-a","tasks":[
        {"task_id":"done","topic":"Loops","task_type":"review_material","status":"completed"},
        {"task_id":"next","topic":"Loops","task_type":"targeted_quiz","status":"pending",
         "priority":70,"reason_code":"low_practice_performance",
         "source_materials":[{"document_id":"doc-a","pages":3}]},
        {"task_id":"old","topic":"Java","task_type":"review_material","status":"superseded"}]})
    assert snapshot["available"] is True
    assert snapshot["completed_count"]==1 and snapshot["pending_count"]==1
    assert [task["task_id"] for task in snapshot["tasks"]]==["done","next"]
    assert snapshot["tasks"][1]["source_materials"][0]["pages"]==3
    assert summarize_learning_tasks(None)=={"plan_id":None,"available":False,
        "completed_count":0,"pending_count":0,"tasks":[]}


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


@pytest.mark.parametrize("key,page",[("INT1339-B03-r1",11),("INT1339-C05-r1",12)])
def test_material_links_require_complete_reviewed_binding(key,page):
    approved=REVIEWED_ITEMS[key]
    pub=ApprovedPagePublications()
    pub.document_id=approved["active_document_id"]
    expected=(approved["active_source_id"],pub.document_id,approved["active_source_version"],
              approved["active_source_content_hash"],page)
    pub.reviewed_page_binding_is_active=lambda scope,binding: binding==expected and pub.active
    service=PersonalizedLearningService(lambda:None,FakeArtifacts(),pub)
    scope=SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    topic=approved["topic_id"]
    source=dict(zip(("source_id","document_id","version","content_hash","page"),expected),
                provenance_status="verified")
    profile=reviewed_wrong_profile()
    profile["under_assessed_topics"]=[{"topic":approved["topic_label"],"topic_id":topic}]
    profile["wrong_answers"]=[dict(profile["wrong_answers"][0],topic_id=topic,
                                   question_id=key,sources=[source])]
    profile["recent_activity"]=[]
    tasks=service.plan_tasks(scope,profile)
    assert [t["task_type"] for t in tasks]==["review_material","tutor_review"]
    assert all(t["source_materials"][0]["pages"]==page for t in tasks)
    legacy={"tasks":[dict(t,source_materials=[]) for t in tasks]}
    assert all(t["source_materials"][0]["pages"]==page for t in service.visible_plan(scope,legacy)["tasks"])
    pub.active=False
    assert not any(t["source_materials"] for t in service.visible_plan(scope,legacy)["tasks"])
    assert not any(t["task_type"]=="review_material" for t in service.plan_tasks(scope,profile))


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


def test_agent_prioritizes_again_card_with_same_stable_curated_identity():
    bank=load_curated_flashcard_bank()
    card=next(item for item in bank["flashcards"] if item["course_code"]=="INT1339")
    binding=card["source_binding"]
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=[],
        review_rows=[{"topic":card["topic"],"rating":"AGAIN","flashcard_id":"saved-card",
            "curated_card_id":card["id"],"reviewed_at":"2026-12-14T00:00:00+00:00",
            "sources":[{"document_id":binding["document_id"],"page":binding["pdf_page"]}]}])
    service=PersonalizedLearningService(lambda:None,FakeArtifacts(),ActiveBankPublications())
    tasks=service.plan_tasks(SimpleNamespace(owner_ref="student-a",course_key="INT1339"),profile)
    task=next(item for item in tasks if item["task_type"]=="generate_flashcard")
    assert task["source_materials"][0]["document_id"]==binding["document_id"]
    assert task["source_materials"][0]["pages"]==binding["pdf_page"]
    assert task["reason_code"]=="insufficient_evidence"
    assert task["source_references"]


def test_low_practice_need_routes_to_exact_active_curated_quiz_only():
    rows=[]
    for index in range(2):
        row=quiz_rows(count=1)[0]
        row.update(question_id=f"practice-functions-{index}",topic="Functions",
            assessment_quality="unverified",assessment_reason="generated_practice",
            submitted_at=f"2026-12-{12+index}T00:00:00+00:00")
        rows.append(row)
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=rows,review_rows=[])
    service=PersonalizedLearningService(lambda:None,FakeArtifacts(),ActiveBankPublications())
    tasks=service.plan_tasks(SimpleNamespace(owner_ref="student-a",course_key="INT1339"),profile)
    targeted=next(item for item in tasks if item["task_type"]=="targeted_quiz")
    assert targeted["topic_id"]=="functions" and targeted["topic"]=="Hàm trong Python"
    assert targeted["assessment_mode"]=="practice" and targeted["quiz_difficulty"]=="mixed"
    assert targeted["source_materials"][0]["document_id"] in {item["document_id"] for item in service.publications.docs}
    assert targeted["source_materials"][0]["pages"] is not None


def test_advanced_topic_error_can_suggest_source_bound_related_parent_without_claiming_prerequisite():
    rows=[]
    for index in range(2):
        row=quiz_rows(count=1)[0]
        row.update(question_id="factorial-repeat",topic="Giai thừa đệ quy",
            assessment_quality="unverified",submitted_at=f"2026-12-{12+index}T00:00:00+00:00")
        rows.append(row)
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",quiz_rows=rows,review_rows=[])
    service=PersonalizedLearningService(lambda:None,FakeArtifacts(),ActiveBankPublications())
    tasks=service.plan_tasks(SimpleNamespace(owner_ref="student-a",course_key="INT1339"),profile)
    related=next(item for item in tasks if item.get("reason_code")=="related_concept_support")
    assert related["topic_id"]=="recursion"
    assert related["source_materials"][0]["pages"] is not None
    assert "không xác nhận quan hệ tiên quyết" in related["recommendation_explanation"]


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


def test_unchanged_evidence_does_not_write_or_churn_the_saved_plan():
    artifacts=FakeArtifacts(); state={}
    scope=SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    service=PersonalizedLearningService(lambda:FakeConnection(state),artifacts,FakePublications())
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",
        quiz_rows=quiz_rows(count=2),review_rows=[],now=datetime(2026,12,14,tzinfo=timezone.utc))
    plan=service.create_plan(scope,profile)
    snapshot=deepcopy(artifacts.get("study_plan",plan["plan_id"])["payload"])
    again=service.evaluate_plan(scope,plan["plan_id"],profile)
    assert again["tasks"]==snapshot["tasks"]
    assert again["plan_id"]==snapshot["plan_id"]
    assert "update" not in state and "committed" not in state


def test_changed_evidence_adapts_plan_and_keeps_completed_task():
    artifacts=FakeArtifacts(); state={}
    scope=SimpleNamespace(owner_ref="student-a",course_key="INT1339")
    service=PersonalizedLearningService(lambda:FakeConnection(state),artifacts,FakePublications())
    profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",
        quiz_rows=quiz_rows(count=2),review_rows=[])
    plan=service.create_plan(scope,profile)
    stored=artifacts.get("study_plan",plan["plan_id"])["payload"]
    stored["tasks"][0]["status"]="completed"
    updated_profile=build_learning_profile(owner_ref="student-a",course_id="INT1339",
        quiz_rows=quiz_rows(count=3),review_rows=[])
    updated=service.evaluate_plan(scope,plan["plan_id"],updated_profile)
    assert updated["tasks"][0]["status"]=="completed"
    assert updated["evidence_fingerprint"]!=plan["evidence_fingerprint"]
    assert state["committed"] is True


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
