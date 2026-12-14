"""DeepTutor-venv bridge: existing LlamaIndex nodes, no synthesis/query-fusion LLM."""
import contextlib
import copy
import io
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit


def execute(operation, physical_kb, query=""):
    if not re.fullmatch(r"vl-[0-9a-f]{32}", physical_kb):
        raise ValueError("invalid publication")
    from deeptutor.services.path_service import get_path_service
    from deeptutor.services.rag.provider_binding import resolve_bound_provider
    from deeptutor.services.rag.pipelines.llamaindex.pipeline import LlamaIndexPipeline
    from deeptutor.services.rag.pipelines.llamaindex.vector_store import load_index
    from deeptutor.services.rag.index_versioning import resolve_storage_dir_for_read
    base = (get_path_service().project_root / "data" / "knowledge_bases").resolve()
    if resolve_bound_provider(str(base), physical_kb) != "llamaindex":
        return {"error": "raw_provider_unsupported", "status_code":503}
    kb_dir = (base / physical_kb).resolve()
    if not kb_dir.is_relative_to(base): raise ValueError("invalid publication path")
    pipeline=LlamaIndexPipeline(str(base))
    active_signature=pipeline._current_signature()
    storage=resolve_storage_dir_for_read(kb_dir, active_signature)
    if storage is None:
        # Publications are immutable and may have been indexed with a different
        # already-configured local Ollama model. Use that version's recorded
        # model for this one worker process instead of rebuilding its index or
        # changing the shared active embedding setting.
        from deeptutor.services.embedding import get_embedding_config
        from deeptutor.services.rag.index_versioning import EmbeddingSignature, list_kb_versions

        active_config=get_embedding_config()
        for version in list_kb_versions(kb_dir):
            if not version.get("ready"):
                continue
            stored=_stored_local_ollama_config(version,active_config,EmbeddingSignature)
            if stored is None:
                continue
            stored_signature,stored_config=stored
            candidate=resolve_storage_dir_for_read(kb_dir,stored_signature)
            if candidate is None:
                continue
            from deeptutor.services.rag.pipelines.llamaindex.embedding_adapter import CustomEmbedding
            from llama_index.core import Settings
            Settings.embed_model=CustomEmbedding(embedding_config=stored_config)
            storage=candidate
            break
    if storage is None: return {"needs_reindex":True, "status_code":409}
    storage=Path(storage).resolve()
    if not storage.is_relative_to(kb_dir): raise ValueError("invalid index path")
    index=load_index(storage)
    if operation == "manifest":
        nodes=[(node,None) for node in index.docstore.docs.values()
               if getattr(node,"ref_doc_id",None) is not None]
    elif operation == "search":
        # A plain vector retriever uses embeddings only, never query-fusion/synthesis.
        nodes=[(item.node,item.score) for item in index.as_retriever(similarity_top_k=5).retrieve(query)]
    else: raise ValueError("invalid operation")
    chunks=[]
    for node,score in nodes:
        text=getattr(node,"text",None); identifier=getattr(node,"node_id",None)
        if not isinstance(text,str) or not text.strip() or not isinstance(identifier,str) or not identifier:
            raise ValueError("invalid raw chunk")
        metadata=getattr(node,"metadata",{}) or {}
        chunks.append({"chunk_id":identifier,"content":text,"score":score,
                       "page":metadata.get("page_label",metadata.get("page"))})
    if operation=="manifest" and not chunks: raise ValueError("empty publication")
    return {"provider":"llamaindex","index_version":storage.name,
            "publication_ref":physical_kb,"chunks":chunks}


def _stored_local_ollama_config(version,active_config,signature_type):
    """Return a validated existing local Ollama version and its query config."""
    binding=str(version.get("binding") or "").strip().lower()
    model=str(version.get("model") or "").strip()
    endpoint=str(version.get("base_url") or "").strip()
    api_version=str(version.get("api_version") or "").strip()
    try:
        parsed=urlsplit(endpoint)
        dimension=int(version.get("dimension") or 0)
        signature=signature_type(binding,model,dimension,endpoint,api_version)
        active_endpoint=(getattr(active_config,"effective_url",None)
                         or getattr(active_config,"base_url",None) or "").strip()
        if (binding!="ollama" or getattr(active_config,"binding","").strip().lower()!="ollama"
                or getattr(active_config,"provider_mode","").strip().lower()!="local"
                or active_endpoint!=endpoint or parsed.scheme!="http"
                or parsed.hostname not in {"127.0.0.1","localhost","::1"}
                or parsed.port!=11434 or parsed.path!="/api/embed"
                or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}",model)
                or not 1<=dimension<=8192
                or version.get("signature")!=signature.hash()):
            return None
        config=copy.copy(active_config)
        config.model=model
        config.dim=dimension
        config.binding=binding
        config.base_url=endpoint
        config.effective_url=endpoint
        config.api_version=api_version
        return signature,config
    except (TypeError,ValueError,AttributeError):
        return None


if __name__=="__main__":
    try:
        # Engine initialization may print status text; stdout is strictly our JSON protocol.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result=execute(*sys.argv[1:])
        encoded=json.dumps(result,ensure_ascii=False,allow_nan=False)
    except Exception:
        encoded=json.dumps({"error":"raw_retrieval_unavailable","status_code":502})
    print(encoded)
