import sys
sys.path.insert(0,'docs/final-quality-enhancement/checks')
from fixture import *
out=Path(__file__).resolve().parent
from curated_knowledge_bank import load_knowledge_bank
from test_verified_learning_integration import REVIEWED_ITEMS
bank=load_knowledge_bank()
samples=[x for x in read(out/'browser.json') if 'quiz' in x]
cases=[(x['who'],x['quiz'],x['topic'],x['card']) for x in samples]
report=[]
def submit(w,quiz,pick):
    assert not any(k in json.dumps(quiz['questions']) for k in ('correct_option','explanation','answer_key'))
    code,a=call(w,'POST','/learning/quizzes/'+quiz['quiz_id']+'/attempts')
    assert code==200,a
    path='/learning/attempts/'+a['attempt_id']
    assert call(w,'GET',path+'/review')[0]==409
    code,grade=call(w,'POST',path+'/submit',dict(answers=[dict(question_id=x['question_id'],selected_option_id=pick) for x in quiz['questions']]))
    assert code==200,grade
    assert call('B' if w=='A' else 'A','GET',path+'/review')[0]==403
    code,re=call(w,'GET',path+'/review')
    assert code==200,re
    assert [x['question'] for x in re['results']]==[x['question'] for x in quiz['questions']]
    assert [x['question_number'] for x in re['results']]==list(range(1,len(quiz['questions'])+1))
    assert all(x['explanation'] and x['sources'][0]['page'] for x in re['results'])
    assert grade['correct_count']==sum(r['correct_option_id']==pick for r in re['results'])
    return grade['correct_count']
for w,qid,topic,card_id in cases:
    scope=scopes[w]
    k=next(x for x in bank['entries'] if qid in x['related_quiz_ids'])
    key=k['id'][-6:]
    pick='B' if key[:2] in ('01','02','05') else 'A'
    doc=next(x['document_id'] for x in pub.documents(scope) if x['source_sha256']==k['source']['sha256'])
    params=dict(scope_mode='chapter',chapter_id=doc,count=1,topic=topic,difficulty='easy')
    quiz=request(w,'POST','/quizzes',params)
    assert quiz['questions'][0]['question_id']==qid,quiz['questions'][0]['question_id']
    assert submit(w,quiz,pick)==0
    prof=request(w,'GET','/agent/profile')
    mistake=next(m for m in prof['wrong_answers'] if m['question_id']==qid)
    assert mistake['selected_option_id']==pick and mistake['knowledge_entries'][0]['id']==k['id']
    plan=request(w,'GET','/agent/plan')['plan']
    if plan:
        plan=request(w,'POST','/agent/plans/'+plan['plan_id']+'/evaluate')
    else:plan=request(w,'POST','/agent/plan')
    task={t['task_type']:t for t in plan['tasks'] if t.get('knowledge_id')==k['id']}
    assert len(task)==4,(key,task.keys())
    assert qid in task['targeted_quiz']['activity_ids'] and card_id in task['generate_flashcard']['activity_ids']
    refs=task['review_material']['source_materials'][0]
    assert refs['pages']==k['source']['pdf_pages'][0] and refs['document_id']==doc
    assert request(w,'POST','/chat',dict(question='Giải thích '+k['title']+'.',document_id=doc))['knowledge_id']==k['id']
    path='/agent/plans/'+plan['plan_id']
    marked=task['review_material']['task_id']
    request(w,'POST',path+'/tasks/'+marked+'/reviewed')
    assert request(w,'GET','/agent/profile')['overall_mastery'] is None
    opts=dict(count=1,knowledge_id=k['id'],topic=k['title'],difficulty='mixed')
    deck=request(w,'POST','/flashcard-decks',dict(**opts,document_id=doc))
    card=deck['flashcards'][0]
    assert card['curated_card_id'] in task['generate_flashcard']['activity_ids']
    for rating in ['HARD','GOOD']:
        status,r=call(w,'POST','/learning/flashcards/'+card['flashcard_id']+'/reviews',dict(rating=rating,review_id='qa-'+key+rating))
        assert status==200,r
        assert store.curated_flashcard_review_states(scope)[card['curated_card_id']]['rating']==rating
        current=request(w,'POST',path+'/evaluate')
        s=next(t['status'] for t in current['tasks'] if t['task_id']==task['generate_flashcard']['task_id'])
        assert s==('pending' if rating=='HARD' else 'completed'),s
    retry=request(w,'POST','/quizzes',dict(**opts,scope_mode='chapter',chapter_id=doc))
    assert retry['questions'][0]['question_id'] in task['targeted_quiz']['activity_ids']
    submit(w,retry,'B')
    request(w,'POST',path+'/evaluate')
    saved=request(w,'GET','/agent/plan')['plan']
    for kind in ['targeted_quiz','review_material','generate_flashcard']:
        assert next(t['status'] for t in saved['tasks'] if t['task_id']==task[kind]['task_id'])=='completed',kind
    assert request(w,'GET','/agent/profile')['overall_mastery'] is None
    report.append(dict(mistake=qid,entry=k['id'],page=refs['pages'],file=refs['title'],card=card['curated_card_id'],
                       retry=retry['questions'][0]['question_id'],actions=list(task),completed=3,mastery=None))
    print(key,'OK')
assert len(state['attempts'])==len(state['answers'])==len(state['reviews'])==12
assert orch.generate.await_count==0
assert call('A','GET','/learning/courses/INT2001/history')[0]==403
(out/'new-journey.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
