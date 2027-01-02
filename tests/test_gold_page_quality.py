"""Gold Master pages: identity, vocabulary correctness, stable open, theory."""

from __future__ import annotations

from analytics_engine import (
    build_analytics_report,
    enrich_lesson_identity,
    lesson_name_from_source,
    title_case_lesson_name,
)
from engines.lesson_composition_engine.composer import compose_gold_from_upload
from engines.lesson_composition_engine.vocab_quality import display_vocab_term
from publication_gate import publication_block_reason
from structured_renderers import _fill_blank_for_word, _prepare_self_test, _student_safe_wall


WATER = (
    "The Water Cycle: How Earth's Water Moves\n"
    "Grade Level: 6 | Subject: Earth Science\n"
    "The water cycle moves water between the Earth's surface and the atmosphere. "
    "Evaporation turns liquid water into water vapour when the Sun heats a lake or ocean. "
    "Condensation forms clouds when water vapour cools. "
    "Precipitation returns water as rain or snow. "
    "Collection gathers water in rivers, lakes, and oceans so the cycle can start again. "
    "Transpiration adds water vapour from plants."
)


def test_sample_filename_is_not_the_lesson_title():
    assert lesson_name_from_source("sample_lesson.docx") == "Lesson"
    assert title_case_lesson_name("the water cycle") == "The Water Cycle"
    report = build_analytics_report(WATER, source_name="sample_lesson.docx")
    assert "sample" not in str(report.get("lesson_name") or "").lower()
    gold = compose_gold_from_upload(WATER, filename="sample_lesson.docx")
    assert gold is not None
    topic = str((gold.get("_gold_master") or {}).get("topic") or "")
    assert "sample" not in topic.lower()
    assert "water cycle" in topic.lower()
    identity = enrich_lesson_identity(
        report,
        topic=topic,
        subject=str((gold.get("_gold_master") or {}).get("subject") or ""),
        filename="sample_lesson.docx",
    )
    assert identity["lesson_name"] == "The Water Cycle"
    assert identity["subject"] in {"Science", "Biology", "Earth Science"}
    assert "6" in str(identity.get("grade") or identity.get("reading_level") or "")


def test_every_classroom_page_opens_with_theory():
    pkg = compose_gold_from_upload(WATER, filename="sample_lesson.docx")
    assert pkg is not None
    for key in ("standard", "visual", "ld", "ell", "auditory", "parent"):
        page = pkg[key]
        assert (page.get("sections") or []), key
        titles = " ".join(str(s.get("title") or "") for s in page["sections"]).lower()
        bodies = " ".join(str(s.get("body") or "") for s in page["sections"]).lower()
        assert "evaporat" in titles or "evaporat" in bodies, key
    assert pkg["vocabulary"].get("word_wall")
    assert pkg["worksheet"].get("short_answer")
    std_titles = [str(s.get("title") or "") for s in pkg["standard"]["sections"]]
    assert any("evaporat" in t.lower() for t in std_titles)
    assert any(s.get("svg_diagram") or s.get("flowchart_svg") or pkg["standard"].get("svg_diagram") for s in [pkg["standard"]])
    assert str(pkg["standard"].get("svg_diagram") or pkg["visual"].get("svg_diagram") or "").startswith("<svg")


def test_vocabulary_answers_match_the_term():
    pkg = compose_gold_from_upload(WATER, filename="Grade_6_Water_Cycle.pdf")
    wall = (pkg.get("vocabulary") or {}).get("word_wall") or []
    terms = [str(w.get("term") or "") for w in wall]
    lowered = {t.lower() for t in terms}
    assert "evaporation" in lowered
    assert "condensation" in lowered
    assert "lake" not in lowered
    assert "ocean" not in lowered
    assert "liquid" not in lowered
    assert "returns" not in lowered
    assert not any("water cycle evaporation" in t.lower() for t in terms)
    assert not any(" is " in t.lower() for t in terms)
    assert not any(t.isupper() and len(t) > 5 for t in terms)
    evap = next(w for w in wall if str(w.get("term")).lower() == "evaporation")
    meaning = str(evap.get("definition") or "").lower()
    assert "vapour" in meaning or "vapor" in meaning
    assert "how earth's water moves" not in meaning
    prepared = _prepare_self_test({}, wall, topic="The Water Cycle")
    for sentence, answer in zip(prepared["fill_blanks"], prepared["fill_blank_answers"]):
        assert answer
        assert answer.lower() in {t.lower() for t in terms}
        assert answer.lower() not in sentence.lower()
        assert "mineral" not in answer.lower()
        assert "divide" not in (answer.lower(),)


def test_publication_gate_does_not_rewrite_vocab_on_second_open():
    pkg = compose_gold_from_upload(WATER, filename="Grade_6_Water_Cycle.pdf")
    publication_block_reason(pkg)
    first = [str(w.get("term")) for w in (pkg.get("vocabulary") or {}).get("word_wall") or []]
    first_q = [
        str(s.get("body") or "")
        for s in (pkg.get("standard") or {}).get("sections") or []
        if "practice" in str(s.get("title") or "").lower()
    ]
    publication_block_reason(pkg)
    second = [str(w.get("term")) for w in (pkg.get("vocabulary") or {}).get("word_wall") or []]
    second_q = [
        str(s.get("body") or "")
        for s in (pkg.get("standard") or {}).get("sections") or []
        if "practice" in str(s.get("title") or "").lower()
    ]
    assert first == second
    assert first_q == second_q
    assert all(not (t.isupper() and len(t) > 5) for t in second)


def test_fill_blank_never_uses_biology_templates():
    sentence, answer = _fill_blank_for_word(
        {
            "term": "Xylem",
            "definition": "Xylem is the tissue that can divide and carry water in plants.",
        }
    )
    assert answer == "Xylem"
    assert "minerals" not in sentence.lower()
    assert display_vocab_term("EVAPORATION") == "Evaporation"


def test_student_safe_wall_keeps_process_terms():
    wall = _student_safe_wall(
        [
            {"term": "Evaporation", "definition": "Evaporation is when liquid water turns into water vapour."},
            {"term": "Lake", "definition": "A lake is a body of water."},
        ],
        topic="The Water Cycle",
    )
    terms = {str(w.get("term") or "").lower() for w in wall}
    assert "evaporation" in terms
    assert "lake" not in terms
