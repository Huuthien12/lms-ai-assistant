"""Local QA only. In-process requests, test identities, in-memory persistence, read-only index."""
import json, sys
from pathlib import Path
from fastapi import FastAPI, HTTPException, Header
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, AsyncMock
root=Path.cwd()
sys.path[:0]=[str(root/name) for name in (".","tests","lms-dlu-demo")]
from test_verified_learning_integration import (LearningConnection,LearningEvidenceRepository,QuizRepository,
    VerifiedLearningRepository,create_verified_learning_router,GroundedChatService,RecommendationService,AuthorizedCourseScope)
from deeptutor_integration.config import DeepTutorConfig
from deeptutor_integration.verified_publication import VerifiedPublicationService
out=Path(__file__).resolve().parent.parent
runtime=root/"tmp/ui-backend-test-20261205/runtime"
config=DeepTutorConfig(root,root/"DeepTutor",root/"unused",runtime)
read=lambda p:json.loads(p.read_text(encoding='utf8'))
records=[x for x in read(runtime/"moodle-ingestion-ledger-v2.json")["records"].values() if x["lifecycle"]=="ACTIVE"]
assert len(records)==6
class Index:
    def manifest(self,key):
        record=next(x for x in records if x['provider_publication_ref']==key)
        nodes=read(runtime.parent/"retrieval/data/knowledge_bases"/key/record["index_version"]/"docstore.json")["docstore/data"]
        return dict(provider=record["index_provider"],index_version=record["index_version"],publication_ref=key,
            chunks=[dict(chunk_id=c["chunk_id"],content=nodes[c["chunk_id"]]["__data__"]["text"]) for c in record["chunk_manifest"]])
    def retrieve(self,*a,**kw):
        raise AssertionError("unexpected vector retrieval")
pub=VerifiedPublicationService(config,Index())
state=dict(definitions={},attempts={},answers={},cards={},reviews={},events=[],mastery={},bindings={})
connect=lambda:LearningConnection(state)
ev=LearningEvidenceRepository(connect)
store=VerifiedLearningRepository(connect,QuizRepository(connect,ev),ev)
scopes={w:AuthorizedCourseScope(i,c,k,'fixture-'+w,'http://127.0.0.1:8088')
        for w,i,c,k in [('A',2,'INT1339','int1339-python'),('B',3,'INT2001','lms-int2001')]}
class Access:
    def __init__(self,w):self.own=scopes[w]
    def scope(self,course,kb=None,**kwargs):
        if self.own.course_key!=course or kb and kb!=self.own.kb_name:raise HTTPException(403)
        return self.own
    def reauthorize(self,scope):
        if scope!=self.own:raise HTTPException(403)
        return scope
    def require_owner(self,owner):
        if self.own.owner_ref!=owner:raise HTTPException(403)
def auth(fixture:str=Header()):return Access(fixture)
orch=MagicMock()
orch.generate=AsyncMock(side_effect=AssertionError("unexpected model call"))
app=FastAPI()
app.include_router(create_verified_learning_router(auth,pub,store,orch,GroundedChatService(orch),RecommendationService(orch)))
client=TestClient(app)
from test_verified_learning_integration import reviewed_learning
reviewed_learning.__wrapped__((client,store,state,orch,pub,None))
def call(w,method,url,data=None):
    res=client.request(method,url,json=data,headers={'fixture':w})
    return res.status_code,res.json() if res.content else {}
def request(w,method,path,data=None):
    code,body=call(w,method,'/learning/courses/'+scopes[w].course_key+path,data)
    assert code==200,(path,code,str(body)[:220])
    return body
if __name__=="__main__":
    import traceback
    for line in sys.stdin:
        try:
            args=json.loads(line)
            result=call(*args) if args else [200,dict(attempts=len(state['attempts']),answers=len(state['answers']),reviews=len(state['reviews']),models=orch.generate.await_count)]
        except Exception:
            traceback.print_exc()
            result=[500,{}]
        print("@@"+json.dumps(result),flush=True)
