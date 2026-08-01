from zotero_lit.llm_advisor import attach_stub_suggestions
from zotero_lit.model import RawRecord
from zotero_lit.normalizer import normalize_record


def test_stub_suggestions_do_not_overwrite_fact_or_topics():
    record = normalize_record(
        RawRecord(
            data={
                "title": "Reinforcement Learning Without Topics",
                "authors": ["Doe, Jane"],
                "doi": "10.5555/example",
                "abstract_note": "A reinforcement learning paper.",
            },
            source_path="inline.yaml",
        )
    )
    before_fact = dict(record.fact)
    before_topics = list(record.management["topics"])

    advised = attach_stub_suggestions([record])[0]

    assert advised.fact == before_fact
    assert advised.management["topics"] == before_topics
    assert any(suggestion["kind"] == "topic_suggestion" for suggestion in advised.ai_suggestions)
    assert all(suggestion["source"] == "local_stub" for suggestion in advised.ai_suggestions)

