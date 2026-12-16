from fixture import *
from personalized_learning import PersonalizedLearningService, build_learning_profile
from curated_knowledge_bank import select_knowledge_entries,load_knowledge_bank
from unittest.mock import patch
from copy import deepcopy
w='A'
scope=scopes[w]
service=PersonalizedLearningService(connect,store,pub)
entries=select_knowledge_entries(load_knowledge_bank(),scope.course_key,pub.documents(scope))
entry=next(x for x in entries if x['id'].endswith('02-024'))
row=dict(attempt_id="a",topic="List append",question_id="DT-INT1339-02-016",
         selected_option_id="A",correct=False,submitted_at='2026-12-16T12:00:00+00:00',question="Thêm một list",
         options=[],sources=[],assessment_quality="unverified")
def tasks(rows,knowledge=True):
    profile=build_learning_profile(owner_ref=scope.owner_ref,course_id=scope.course_key,quiz_rows=rows,review_rows=[])
    assert profile["overall_mastery"] is None
    if knowledge:
        for m in profile['wrong_answers']:m['knowledge_entries']=[entry]
    return [x for x in service.plan_tasks(scope,profile) if x.get('knowledge_id')]
assert tasks([row],False)==[]
repeat=dict(row,attempt_id='b',submitted_at='2026-12-16T12:01:00+00:00')
assert not tasks([row,dict(repeat,correct=True)])
plan=tasks([row,repeat])
assert len(plan)==len(set(t['task_type'] for t in plan))==4
for kind in ('quiz_ids','flashcard_ids'):
    links={'quiz_ids':entry['related_quiz_ids'],'flashcard_ids':entry['related_flashcard_ids'],kind:[]}
    with patch('personalized_learning.related_active_items',return_value=links):
        remaining=tasks([row])
        kept='generate_flashcard' if kind=='quiz_ids' else 'targeted_quiz'
        assert {x['task_type'] for x in remaining}=={'review_material','tutor_review',kept}
    target=next(t for t in plan if t['task_type']==('targeted_quiz' if kind=='quiz_ids' else 'generate_flashcard'))
    changed=deepcopy(target)
    changed['activity_ids']=['unknown']
    assert not service.visible_plan(scope,dict(tasks=[changed]))['tasks'][0]['source_materials']
with patch.object(pub,'documents',return_value=[]):
    assert not tasks([row])
    assert not any(t['source_materials'] for t in service.visible_plan(scope,dict(tasks=plan))['tasks'])
assert call('B','GET','/learning/courses/INT1339/agent/profile')[0]==403
assert call('A','POST','/learning/courses/INT2001/chat',dict(question='Web'))[0]==403
for w in scopes:
    foreign='A' if w=='B' else 'B'
    doc=pub.documents(scopes[foreign])[0]
    assert call(w,'POST','/learning/courses/'+scopes[w].course_key+'/flashcard-decks',dict(document_id=doc['document_id']))[0]==409
assert not state['cards'] and not state['attempts'] and not state['reviews']
print("No entry, later correction, repeated mistakes, missing cards and quiz, stale activities, revoked documents and foreign scope OK")
