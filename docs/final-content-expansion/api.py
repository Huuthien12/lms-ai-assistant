import sys
sys.path.insert(0,'docs/final-quality-enhancement/checks')
from fixture import *
out=Path(__file__).resolve().parent
from collections import defaultdict
read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
baseline={x['id'] for row in read(out/'inventory-before.json') for x in row['items']}
entries=read('DeepTutor_Knowledge_Bank_v1/knowledge_bank.json')['entries']
records=[]
for mode,field in [('question','questions'),('flashcard','flashcards')]:
    groups=defaultdict(dict)
    for item in read('lms-dlu-demo/curated_'+mode+'_bank_v1.json')[field]:
        if item['id'] in baseline:continue
        groups[(item['course_code'],item['source_binding']['document_id'],item['topic'],item['difficulty'])][item['id']]=item
    for (c,doc,topic,d),items in groups.items():
        who='A' if c=='INT1339' else 'B'
        common=dict(topic=topic,count=5,difficulty=dict(basic='easy',intermediate='medium',advanced='hard')[d])
        if mode=='question':
            packet=request(who,'POST','/quizzes',dict(common,scope_mode='chapter',chapter_id=doc))
            qs=packet['questions']
            assert packet['assessment_mode']=='practice' and {x['question_id'] for x in qs}==set(items),(topic,[x['question_id'] for x in qs])
            assert not any(s in json.dumps(qs) for s in ('correct_option','explanation','answer_key'))
            status,a=call(who,'POST','/learning/quizzes/'+packet['quiz_id']+'/attempts')
            assert status==200
            path='/learning/attempts/'+a['attempt_id']
            assert call(who,'GET',path+'/review')[0]==409
            status,grade=call(who,'POST',path+'/submit',dict(answers=[dict(question_id=x['question_id'],selected_option_id='A') for x in qs]))
            assert status==200 and grade['correct_count']==sum(x['correct_option_id']=='A' for x in items.values())
            assert call('B' if who=='A' else 'A','GET',path+'/review')[0]==403
            status,result=call(who,'GET',path+'/review')
            assert status==200 and [x['question'] for x in result['results']]==[x['question'] for x in qs]
            for row in result['results']:
                x=items[row['question_id']]
                assert row['explanation']==x['explanation'] and row['correct_option_id']==x['correct_option_id']
                assert row['sources'][0]['document_id']==doc and row['sources'][0]['page']==x['source']['pdf_page']
                kb=next(k['id'] for k in entries if x['id'] in k['related_quiz_ids'])
                records.append(dict(id=x['id'],key=row['correct_option_id'],entry=kb))
        else:
            deck=request(who,'POST','/flashcard-decks',dict(common,document_id=doc))
            assert {x['curated_card_id'] for x in deck['flashcards']}==set(items),topic
            for card in deck['flashcards']:
                x=items[card['curated_card_id']]
                assert card['source']['document_id']==doc and card['source']['pdf_page']==x['source']['pdf_page']
                assert card['front_text']==x['front'] and card['back_text']==x['back']
                rating=['AGAIN','HARD','GOOD','EASY'][len(records)%4]
                status,r=call(who,'POST','/learning/flashcards/'+card['flashcard_id']+'/reviews',dict(rating=rating,review_id='qa-'+x['id']))
                assert status==200
                assert store.curated_flashcard_review_states(scopes[who])[x['id']]['rating']==rating
                records.append(dict(id=x['id'],rating=rating))
    print(mode,len(groups),len(records),flush=True)
assert len(records)==len(set(r['id'] for r in records))==118 and orch.generate.await_count==0
for who in 'AB':
    profile=request(who,'GET','/agent/profile')
    assert profile['overall_mastery'] is None
    hits={r['id']:r['entry'] for r in records if 'key' in r and r['key']!='A' and scopes[who].course_key in r['id']}
    for error in profile['wrong_answers']:
        qid=error['question_id']
        assert hits[qid] in [k['id'] for k in error['knowledge_entries']],qid
        next(r for r in records if r['id']==qid)['profile']=True
    print(who,len(profile['wrong_answers']),len(hits))
(out/'api.json').write_text(json.dumps(records,indent=2)+'\n','utf8')
