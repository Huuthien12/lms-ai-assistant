"""Run at repository root. Validate authoring files, approved fixtures and the scoped demo ledger."""
import ast, json, re, sys, hashlib
from pathlib import Path
from copy import deepcopy
from collections import Counter
from difflib import SequenceMatcher
sys.path.insert(0,'lms-dlu-demo')
from curated_knowledge_bank import load_knowledge_bank, select_knowledge_entries, related_active_items, activity_bank
from curated_question_bank import load_curated_question_bank, select_curated_questions
from curated_flashcard_bank import load_curated_flashcard_bank, eligible_curated_flashcards
from agent_evidence_policy import REVIEWED_ITEMS, resolve_topic, label_key
from knowledge_first_tutor import match_knowledge_entry
out=Path(__file__).resolve().parent.parent
read=lambda p:json.loads(Path(p).read_text('utf8'))
ledger=read('tmp/ui-backend-test-20261205/runtime/moodle-ingestion-ledger-v2.json')
active=[dict(x,status=x['lifecycle'],filename=x['original_filename']) for x in ledger['records'].values()
        if x['lifecycle']=='ACTIVE' and x['source_namespace']=='http://127.0.0.1:8088']
bank=load_knowledge_bank()
qb=load_curated_question_bank()
fb=load_curated_flashcard_bank()
# Independent specific concepts for the high risk paths, including same-document swaps.
specific={'02-024':('append','append'),'03-009':('while','while|break.*else'),'01-008':('đệ quy|f\\(1\\)|f\\(n[+-]1\\)','đệ quy|giai thừa'),
          '05-020':('delete','delete'),'06-010':('v1','version|v1')}
def audit(b,q,f,docs,full=True):
    errors=[];warnings=[];inventory=[];codes=[];eligible={};ids=set();keys={};links=Counter()
    def issue(why,key):errors.append([why,key])
    authors=[read('DeepTutor_Quiz_Bank_v1/question_bank.json')['questions'],
             read('DeepTutor_Flashcard_Bank_v1/flashcard_bank.json')['flashcards']]
    docmap={d['sha256']:d for d in b['documents']}
    if len(docmap)!=6:issue('pdf_inventory','documents')
    for course in ('INT1339','INT2001'):
        pubs=[d for d in docs if d['course_id']==course and d['status']=='ACTIVE']
        if len(pubs)!=3:issue('active_count',course)
        selected=[select_knowledge_entries(b,course,pubs),
                  select_curated_questions(q,course,pubs,None,'mixed',1000),
                  eligible_curated_flashcards(f,course,pubs)]
        for group in selected:
            eligible.update({x['id']:x for x in group})
    for group,items,field,answer in [('kb',b['entries'],'title','explanation'),('quiz',q['questions'],'question','explanation'),('card',f['flashcards'],'front','back')]:
        seen={}
        for x in items:
            key=x.get('id','')
            if not key or key in ids:issue('identity',key)
            ids.add(key)
            if key not in eligible:issue('inactive_or_unreachable',key)
            if x.get('assessment_eligible') is not False or x.get('review_status')!='pending_instructor_review':issue('unsupported_trust',key)
            source=x.get('source',{});doc=docmap.get(source.get('sha256'),{})
            if (x.get('course_code')!=doc.get('course_code') or x['course_code'] not in key
                or key[-6:-4]!=doc.get('id','')[-2:]):issue('course_or_pdf',key)
            pages=source.get('pdf_pages',[source.get('pdf_page')])
            if not pages or any(type(n)!=int or not 1<=n<=doc.get('page_count',0) for n in pages):issue('page',key)
            if not x.get('topic','').strip() or not resolve_topic(x['course_code'],x['topic']):issue('topic',key)
            if not x.get(answer,'').strip():issue('explanation',key)
            content=' '.join(x.get(field,'').lower().split())
            if not content or content in seen:issue('duplicate_or_blank',key)
            if full:
                for prior,prev in seen.items():
                    if SequenceMatcher(None,prior,content).ratio()>=.89:warnings.append(['similar_text',prev,key])
            seen[content]=key
            if group!='kb':
                binding=x['source_binding']
                pub=next((d for d in docs if d['document_id']==binding['document_id']),{})
                refs={c['source_ref'] for c in pub.get('chunk_manifest',[])}
                if (binding.get('source_sha256')!=source['sha256'] or binding.get('pdf_page')!=pages[0]
                    or binding.get('course_id')!=x['course_code'] or binding['publication_status']!='ACTIVE'
                    or not binding['indexed_source_ids'] or not set(binding['indexed_source_ids'])<=refs
                    or not re.fullmatch('[a-f0-9]{64}',binding.get('pdf_page_text_sha256',''))):issue('metadata',key)
                author=next((y for y in authors[int(group=='card')] if y['id']==key),{})
                if not author or any(x.get(k)!=v for k,v in author.items()):issue('author_manifest',key)
                if group=='quiz':
                    choices=x.get('options',[])
                    if len({o['id'] for o in choices})!=4 or len({o['text'].strip() for o in choices})!=4 or sum(o['id']==x.get('correct_option_id') for o in choices)!=1:issue('options',key)
                continue
            if key not in eligible:continue
            item=eligible[key];origin=item['authorized_source']
            pubs=[d for d in docs if d['course_id']==x['course_code']]
            scoped=select_knowledge_entries(b,x['course_code'],pubs,origin['document_id'])
            if (match_knowledge_entry('Giải thích '+x['title']+'.',scoped) or {}).get('id')!=key:issue('tutor_shortcut',key)
            example=(x.get('example') or {}).get('text','')
            if example.startswith('```'):
                lang=example.splitlines()[0][3:]
                if lang=='python':ast.parse('\n'.join(example.splitlines()[1:-1]))
                codes.append([key,lang])
            related=related_active_items(item,x['course_code'],pubs)
            for idx,(kind,category) in enumerate([('quiz_ids','questions'),('flashcard_ids','flashcards')]):
                wanted=x.get('related_'+kind,[])
                if full and wanted:
                    narrowed=activity_bank(q if not idx else f,category,x['course_code'],pubs,origin['document_id'],x['title'],key)
                    if {t['id'] for t in narrowed[category]}!=set(wanted):issue('action',key)
                for target in wanted:
                    y=eligible.get(target)
                    if not y:issue('missing_id',target);continue
                    if target not in related[kind] or y['source']['sha256']!=source['sha256']:issue('broken_link',target)
                    if key[-6:] in specific and not re.search(specific[key[-6:]][idx],y.get('front',y.get('question',''))+' '+y.get('back',y.get('explanation','')),re.I):issue('semantic',target)
                    if y['source']['pdf_page'] not in pages:warnings.append(['adjacent_or_other_page',key,target])
                    links[kind]+=1
                    keys.setdefault(target,[]).append(key)
            for qid in x.get('reviewed_question_ids',[]):
                y=REVIEWED_ITEMS.get(qid,{})
                if (y.get('source_sha256')!=source['sha256'] or y.get('page') not in pages
                    or y.get('active_source_version')!=origin['document_version_id']):issue('reviewed_link',qid)
                links['approved']+=1
            inventory.append(dict(id=key,course=x['course_code'],topic_id=resolve_topic(x['course_code'],x['topic'])[0],
                topic=x['topic'],concept=x['title'],pdf=doc['display_name'],pages=pages,**related,
                approved=x.get('reviewed_question_ids',[]),example=bool(example),phrases=x.get('concept_phrases',[])))
    for x in q['questions']+f['flashcards']:
        if x['id'] not in keys:issue('unlinked',x['id'])
    for manifest in (q,f):
        if manifest['assessment_eligible'] or manifest['instructor_approved']:issue('unsupported_trust',manifest['schema_version'])
    return dict(errors=errors,flags=warnings,links=links,inventory=inventory,code=codes,
                coverage={c:[sum(y['course_code']==c for y in rows) for rows in [b['entries'],q['questions'],f['flashcards']]] for c in ('INT1339','INT2001')},
                reconciliation=[dict(z,now=keys.get(z['question'],[])) for z in read(out/'links-before.json')])
if __name__=='__main__':
    a=audit(bank,qb,fb,active)
    print(a['coverage'],a['links'],len(a['errors']),a['errors'][:8],len(a['flags']))
    (out/'audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n','utf8')
    assert not a['errors']
    bad=deepcopy(bank);x=bad['entries'][0]
    x['related_quiz_ids'].append('missing');x['source']['pdf_pages']=[999];x['topic']=''
    x['assessment_eligible']=True;x['explanation']=''
    bad['entries'][1]['title']=x['title']
    next(v for v in bad['entries'] if v['id'].endswith('02-024'))['related_quiz_ids'].append('DT-INT1339-02-003')
    damaged=deepcopy(qb);damaged['questions'][0]['course_code']='INT2001'
    damaged['questions'][1]['source_binding']['pdf_page']=301
    results=audit(bad,damaged,fb,active,False)
    found={x[0] for x in results['errors']}
    assert {'missing_id','page','topic','unsupported_trust','explanation','semantic','duplicate_or_blank','course_or_pdf','metadata','broken_link'}<=found,found
    assert any(z[0]=='inactive_or_unreachable' for z in audit(bank,qb,fb,active[1:],False)['errors'])
    print('Negative controls OK')
