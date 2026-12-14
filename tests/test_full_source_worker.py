import sys
import hashlib
import json
from dataclasses import asdict,dataclass
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock
from deeptutor_integration.full_source_worker import execute,_stored_local_ollama_config


@dataclass(frozen=True)
class Signature:
    binding:str
    model:str
    dimension:int
    base_url:str
    api_version:str
    def hash(self):
        return hashlib.sha256(json.dumps(asdict(self),sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]


def test_bridge_returns_complete_nodes_and_uses_plain_retrieval(tmp_path,monkeypatch):
    base=tmp_path/"data"/"knowledge_bases"; kb="vl-"+"a"*32; storage=base/kb/"version-test"; storage.mkdir(parents=True)
    node=SimpleNamespace(node_id="real",ref_doc_id="document",text="full text "*60,metadata={"page":2})
    index=MagicMock(); index.docstore.docs={"real":node}
    index.as_retriever.return_value.retrieve.return_value=[SimpleNamespace(node=node,score=0.8)]
    modules={
        "deeptutor.services.path_service":{"get_path_service":lambda:SimpleNamespace(project_root=tmp_path)},
        "deeptutor.services.rag.provider_binding":{"resolve_bound_provider":lambda *a:"llamaindex"},
        "deeptutor.services.rag.pipelines.llamaindex.pipeline":{"LlamaIndexPipeline":lambda *a:SimpleNamespace(_current_signature=lambda:None)},
        "deeptutor.services.rag.pipelines.llamaindex.vector_store":{"load_index":lambda *a:index},
        "deeptutor.services.rag.index_versioning":{"resolve_storage_dir_for_read":lambda *a:storage},
    }
    for name,attributes in modules.items():
        parts=name.split(".")
        for i in range(1,len(parts)+1):
            module_name=".".join(parts[:i])
            if module_name not in sys.modules:
                module=ModuleType(module_name); module.__path__=[]; monkeypatch.setitem(sys.modules,module_name,module)
        module=ModuleType(name)
        for key,value in attributes.items(): setattr(module,key,value)
        monkeypatch.setitem(sys.modules,name,module)
    manifest=execute("manifest",kb)
    raw=execute("search",kb,"question")
    assert manifest["chunks"][0]["content"]==node.text==raw["chunks"][0]["content"]
    assert len(raw["chunks"][0]["content"])>200
    index.as_retriever.assert_called_once_with(similarity_top_k=5)
    index.as_query_engine.assert_not_called()


def test_worker_uses_existing_local_ollama_model_for_pinned_index_without_mutating_active_config(tmp_path,monkeypatch):
    base=tmp_path/"data"/"knowledge_bases"; kb="vl-"+"b"*32
    storage=base/kb/"version-1"; storage.mkdir(parents=True)
    endpoint="http://127.0.0.1:11434/api/embed"
    stored=Signature("ollama","embeddinggemma",768,endpoint,"")
    version={**asdict(stored),"signature":stored.hash(),"ready":True,"storage_path":str(storage)}
    active=Signature("ollama","nomic-embed-text:latest",768,endpoint,"")
    active_config=SimpleNamespace(binding="ollama",provider_mode="local",model=active.model,
        dim=768,base_url=endpoint,effective_url=endpoint,api_version="",api_key="")
    node=SimpleNamespace(node_id="chunk",ref_doc_id="document",text="grounded chunk",metadata={})
    index=MagicMock(); index.as_retriever.return_value.retrieve.return_value=[SimpleNamespace(node=node,score=.9)]
    signature_lookups=[]; loaded=[]; settings=SimpleNamespace(embed_model=None)

    def resolve(_kb_dir,signature):
        signature_lookups.append(signature.model)
        return storage if signature.model==stored.model else None
    class CapturingEmbedding:
        def __init__(self,*,embedding_config): self.config=embedding_config
    def install(name,attributes):
        parts=name.split(".")
        for i in range(1,len(parts)):
            parent=".".join(parts[:i])
            if parent not in sys.modules:
                module=ModuleType(parent); module.__path__=[]; monkeypatch.setitem(sys.modules,parent,module)
        module=ModuleType(name)
        for key,value in attributes.items(): setattr(module,key,value)
        monkeypatch.setitem(sys.modules,name,module)
    install("deeptutor.services.path_service",{"get_path_service":lambda:SimpleNamespace(project_root=tmp_path)})
    install("deeptutor.services.rag.provider_binding",{"resolve_bound_provider":lambda *_args:"llamaindex"})
    install("deeptutor.services.rag.pipelines.llamaindex.pipeline",
        {"LlamaIndexPipeline":lambda *_args:SimpleNamespace(_current_signature=lambda:active)})
    install("deeptutor.services.rag.pipelines.llamaindex.vector_store",
        {"load_index":lambda path:(loaded.append((path,settings.embed_model)) or index)})
    install("deeptutor.services.rag.index_versioning",{
        "EmbeddingSignature":Signature,"list_kb_versions":lambda _path:[version],
        "resolve_storage_dir_for_read":resolve})
    install("deeptutor.services.embedding",{"get_embedding_config":lambda:active_config})
    install("deeptutor.services.rag.pipelines.llamaindex.embedding_adapter",
        {"CustomEmbedding":CapturingEmbedding})
    install("llama_index.core",{"Settings":settings})

    result=execute("search",kb,"REST methods")

    assert result["provider"]=="llamaindex" and result["chunks"][0]["content"]=="grounded chunk"
    assert signature_lookups==[active.model,stored.model]
    assert loaded[0][0]==storage and loaded[0][1].config.model==stored.model
    assert active_config.model==active.model  # the shared active model setting was not mutated


def test_worker_rejects_non_loopback_stored_embedding_endpoint():
    signature=Signature("ollama","embeddinggemma",768,"https://embedding.example/api/embed","")
    metadata={**asdict(signature),"signature":signature.hash()}
    active=SimpleNamespace(binding="ollama",provider_mode="local",model="nomic-embed-text:latest",
        dim=768,base_url="http://127.0.0.1:11434/api/embed",
        effective_url="http://127.0.0.1:11434/api/embed",api_version="")
    assert _stored_local_ollama_config(metadata,active,Signature) is None
