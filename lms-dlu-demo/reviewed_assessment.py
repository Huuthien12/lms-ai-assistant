"""Select reviewed items against the learner's current verified retrieval."""

from agent_evidence_policy import REVIEWED_ITEMS, assess_question, course_catalog, resolve_topic


def select_reviewed_questions(definitions, context, topic, count, difficulty, exclude_question_ids=()):
    course_id = context.scope.course_id
    requested = resolve_topic(course_id, topic) if isinstance(topic,str) and topic.strip() else None
    if topic and (not requested or requested[0] not in course_catalog(course_id)):
        return []

    def source_key(source):
        return source.document_id, source.version, source.content_hash, source.page
    current = {}
    for source in context.sources:
        key = source_key(source)
        if (source.provenance_status == "verified" and all(key[:3])
                and source.content_hash):
            current.setdefault(key, []).append(source)
    selected = {}
    attempted=set(exclude_question_ids or ())
    fallback=[]
    for definition in definitions:
        if definition["course_id"] != course_id or definition["difficulty"] != difficulty:
            continue
        stored_topic = resolve_topic(course_id, definition["topic"])
        if not stored_topic or (requested and stored_topic[0] != requested[0]):
            continue
        for question in definition["questions"]:
            reviewed=REVIEWED_ITEMS.get(question.get("question_id"))
            if reviewed:
                key=(reviewed.get("active_document_id"),reviewed.get("active_source_version"),
                     reviewed.get("active_source_content_hash"),reviewed.get("page"))
                sources=current.get(key,[])
                if len(sources)!=1 or sources[0].source_id!=reviewed.get("active_source_id"):
                    continue
            else:
                old=definition.get("learning_context")
                old_sources={source.source_id:source for source in old.sources} if old else {}
                sources=[old_sources.get(item.get("source_id")) for item in question.get("source_metadata",[])]
                if not sources or any(source is None or source.provenance_status!="verified"
                                      or source_key(source) not in current for source in sources):
                    continue
                sources=[current[source_key(source)][0] for source in sources]
            if not str(question.get("explanation") or "").strip():
                continue
            quality, _, fingerprint = assess_question(
                course_id, definition["topic"], question,
                [source.model_dump() for source in sources],
            )
            if quality != "reliable":
                continue
            candidate={
                **question,
                "source_metadata": [{"source_id": source.source_id} for source in sources],
            }
            if reviewed and reviewed.get("topic_id") in course_catalog(course_id):
                candidate["assessment_topic_id"]=reviewed["topic_id"]
            fallback.append((fingerprint,candidate,question.get("question_id")))
    fresh=[item for item in fallback if item[2] not in attempted]
    for fingerprint,candidate,_ in (fresh or fallback):
        selected.setdefault(fingerprint,candidate)
        if len(selected)==count:
            break
    return list(selected.values())
