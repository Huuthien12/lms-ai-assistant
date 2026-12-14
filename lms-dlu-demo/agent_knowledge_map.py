"""Inspectable topic links and source coverage for Agent V2 recommendations."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from agent_evidence_policy import course_catalog, resolve_topic
from curated_flashcard_bank import load_curated_flashcard_bank
from curated_question_bank import load_curated_question_bank


def build_course_knowledge_map(course_id: str) -> dict[str, Any]:
    """Build source-bound topic coverage; catalog parentage is not an official prerequisite."""
    catalog=course_catalog(course_id)
    topic_sources: dict[str,dict[tuple[str,int],dict[str,Any]]]=defaultdict(dict)
    topic_labels={}
    banks=[]
    for loader in (load_curated_question_bank,load_curated_flashcard_bank):
        try: banks.append(loader())
        except (OSError,ValueError,TypeError): continue
    for bank in banks:
        items=bank.get("questions",bank.get("flashcards",[]))
        for item in items:
            if item.get("course_code")!=course_id: continue
            resolved=resolve_topic(course_id,item.get("topic",""))
            binding=item.get("source_binding") or {}
            if not resolved or not binding.get("document_id"): continue
            topic_id,label,_=resolved
            topic_labels[topic_id]=label
            page=binding.get("pdf_page")
            key=(binding["document_id"],page)
            topic_sources[topic_id][key]={"document_id":binding["document_id"],
                "page":page,"source_ids":binding.get("indexed_source_ids",[]),
                "document_version_id":binding.get("document_version_id"),
                "source_sha256":binding.get("source_sha256")}
    nodes=[]
    for topic_id,(label,parent,_aliases) in catalog.items():
        sources=list(topic_sources.get(topic_id,{}).values())
        nodes.append({"topic_id":topic_id,"topic":label,"parent_topic_id":parent,
            "source_coverage":"source_bound" if sources else "no_curated_source",
            "sources":sources})
    for topic_id,label in topic_labels.items():
        if topic_id not in catalog:
            nodes.append({"topic_id":topic_id,"topic":label,"parent_topic_id":None,
                "source_coverage":"source_bound","sources":list(topic_sources[topic_id].values())})
    edges=[]
    for topic_id,(label,parent,_aliases) in catalog.items():
        if parent and parent in catalog:
            edges.append({"from_topic_id":topic_id,"to_topic_id":parent,
                "relation":"related_concept","basis":"existing_topic_catalog_parent",
                "formal_prerequisite":False})
    return {"course_id":course_id,"nodes":nodes,"relationships":edges,
        "relationship_policy":"Catalog parent links are navigation/related-concept links only; no official prerequisite is inferred."}
