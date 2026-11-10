"""Offline coordinator-only recovery; matches exact question text, never row order."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; PACKET=ROOT/'private-evaluation/evaluator-b/chatgpt-blind-packet'; OUT=ROOT/'private-evaluation/coordinator/question-id-mapping-v1.jsonl'
def rows(path): return [json.loads(x) for x in path.read_text(encoding='utf-8-sig').splitlines() if x.strip()]
def main():
 m=json.loads((PACKET/'manifest.json').read_text(encoding='utf-8')); packet=[]
 for f in sorted(PACKET.glob('part-*.jsonl')): packet+=rows(f)
 dataset=rows(ROOT/'benchmark/questions-30-v2.jsonl'); by_text={}
 for q in dataset: by_text.setdefault(q['question'],[]).append(q)
 official=[]
 for f in (ROOT/'benchmark/runs-v2/official-verified-28-r1').rglob('*.jsonl'):
  if not f.name.endswith('.groups.jsonl'): official+=rows(f)
 output=[]
 for item in packet:
  candidates=[q for q in by_text.get(item['question_text'],[]) if q['question_id'].startswith(('int1339-v2-0','int2001-v2-0'))]
  official_ids={r['question_id'] for r in official if r.get('status')=='success' and r.get('question')==item['question_text']}
  candidates=[q for q in candidates if q['question_id'] in official_ids]
  if len(candidates)!=1: raise ValueError(f"{item['blind_id']}: ambiguous question mapping")
  q=candidates[0]; output.append({'blind_id':item['blind_id'],'question_id':q['question_id'],'input_record_sha256':m['record_hashes'][item['blind_id']],'mapping_basis':'exact packet question_text equals dataset question and successful official record question','dataset_question_sha256':hashlib.sha256(q['question'].encode()).hexdigest()})
 OUT.parent.mkdir(exist_ok=True); OUT.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in output),encoding='utf-8')
 print(json.dumps({'verified':len(output),'providers_called':0}))
if __name__=='__main__':main()
