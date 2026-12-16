from pathlib import Path
import json,hashlib,sys,subprocess,collections
out=Path('docs/final-content-expansion')
t=Path('tmp/bank-expansion')
old=Path('docs/final-quality-enhancement')
sys.path[:0]=['lms-dlu-demo',str(old/'checks'),'.']
from audit import audit,active,bank,qb,fb,REVIEWED_ITEMS,read
from curated_question_bank import select_curated_questions
from curated_flashcard_bank import eligible_curated_flashcards
def write(path,data):
 path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
paths=list(map(Path,['DeepTutor_Quiz_Bank_v1/question_bank.json','DeepTutor_Flashcard_Bank_v1/flashcard_bank.json','lms-dlu-demo/curated_question_bank_v1.json','lms-dlu-demo/curated_flashcard_bank_v1.json','DeepTutor_Knowledge_Bank_v1/knowledge_bank.json']))
def snapshot(stage):
 git=subprocess.run(['git','status','--short'],capture_output=True,check=True)
 (out/f'git-{stage}.txt').write_bytes(git.stdout)
 files=paths+list(Path('DeepTutor_Quiz_Bank_v1/source_pdfs').glob('*.pdf'))+[Path(x) for x in read(old/'baseline.json')['source']]+list(old.rglob('*'))+list(Path('docs/final-evaluation').rglob('*'))
 write(out/f'hashes-{stage}.json',{p.as_posix():sha(p) for p in files if p.is_file() and '__pycache__' not in str(p)})
def inventory(stage):
 rows=[]
 for doc in bank['documents']:
  h=doc['sha256'];c=doc['course_code'];d=next(a for a in active if a['course_id']==c and a['source_sha256']==h);i=d['document_id']
  assert sha(paths[0].parent/'source_pdfs'/doc['filename'])==h
  qs=select_curated_questions(qb,c,active,None,'mixed',1000,i)
  fs=eligible_curated_flashcards(fb,c,active,None,'mixed',i)
  rows.append(dict(pdf=d['filename'],course=c,document_id=i,version=d['document_version_id'],sha256=h,
    reviewed=sum(x['source_sha256']==h for x in REVIEWED_ITEMS.values()),questions=collections.Counter(x['difficulty'] for x in qs),cards=collections.Counter(x['difficulty'] for x in fs),
    items=[dict(id=x['id'],topic=x['topic'],page=x['source']['pdf_page'],text=x.get('question',x.get('front'))) for x in qs+fs]))
  print(doc['id'],len(qs),len(fs),rows[-1]['reviewed'])
 write(out/f'inventory-{stage}.json',rows)
if __name__=='__main__':
 stage=sys.argv[1]
 if stage=='before':
  t.mkdir(exist_ok=True,parents=True)
  for i,p in enumerate(paths):(t/str(i)).open('xb').write(p.read_bytes())
 snapshot(stage);inventory(stage)
 result=audit(bank,qb,fb,active)
 write(out/f'audit-{stage}.json',result)
 print(len(bank['entries']),result['links'],result['errors'][:4],result['flags'][:3])
 assert not result['errors']
