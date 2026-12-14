from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lms-dlu-demo"))
from agent_knowledge_map import build_course_knowledge_map


def test_int1339_map_uses_source_bound_practice_and_explicit_catalog_links():
    mapping=build_course_knowledge_map("INT1339")
    nodes={item["topic_id"]:item for item in mapping["nodes"]}
    assert nodes["while-else"]["source_coverage"]=="source_bound"
    assert nodes["while-else"]["sources"]
    edge=next(item for item in mapping["relationships"] if item["from_topic_id"]=="while-else")
    assert edge=={"from_topic_id":"while-else","to_topic_id":"while",
        "relation":"related_concept","basis":"existing_topic_catalog_parent",
        "formal_prerequisite":False}


def test_int2001_uses_source_topics_without_inventing_prerequisites():
    mapping=build_course_knowledge_map("INT2001")
    assert mapping["nodes"]
    assert all(node["source_coverage"]=="source_bound" for node in mapping["nodes"])
    assert mapping["relationships"]==[]
