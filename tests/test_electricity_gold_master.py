"""Electricity Gold Master — locked claim board, Mainstream + Visual forks."""

from __future__ import annotations

from difflib import SequenceMatcher

from engines.lesson_composition_engine.canonical import (
    extract_essential_learning_core,
    validate_curriculum_fidelity,
)
from engines.lesson_composition_engine.composer import compose_adaptations_from_clg
from engines.lesson_composition_engine.electricity_gold_master import (
    GOLD_MASTER_ID,
    LOCKED_CLAIMS,
    applies,
    claim_board_hash,
    circuit_primary_svg,
    circuit_secondary_svg,
    compose_from_upload,
    gold_practice_pack,
    locked_claim_board,
    mark_gold_answer,
    merge_locked_board,
    stamp_dyslexia,
    stamp_ell,
    stamp_mainstream,
    stamp_visual,
)
from engines.lesson_composition_engine.publisher_style_guide import BANNED_AUTHORING
from engines.lesson_composition_engine.recovery import instructional_text
from engines.lesson_composition_engine.vocab_quality import ELECTRICITY_TERMS

ELECTRICITY = {
    "topic": "Electricity",
    "subject_key": "science",
    "source_text": (
        "Electric current is the flow of electric charge through a conductor. "
        "Potential difference is the work done to move a unit charge between two points. "
        "Resistance is the property of a conductor that opposes the flow of electric current. "
        "Ohm's law: V = IR (potential difference equals current times resistance)."
    ),
    "claim_texts": list(LOCKED_CLAIMS[:4]),
    "core_concepts": [{"name": n, "explanation": d} for n, d in ELECTRICITY_TERMS[:6]],
    "facts": [],
    "vocabulary": [],
    "assessment_outcomes": [],
}


def _blob(page: dict) -> str:
    return instructional_text(page).lower()


def test_locked_claim_board_hashes_stably():
    board = locked_claim_board()
    assert board["id"] == GOLD_MASTER_ID
    assert board["topic"] == "Electricity"
    assert board["verified_claims"] == list(LOCKED_CLAIMS)
    assert board["hash"] == claim_board_hash()
    assert board["hash"] == claim_board_hash(list(LOCKED_CLAIMS))
    assert len(board["concepts"]) >= 6
    assert board["formulae"]
    assert board["misconceptions"]
    assert board["exam_items"]


def test_merge_locked_board_keeps_hash_on_electricity_topic():
    merged = merge_locked_board({"topic": "Electricity", "verified_claims": ["extra"]})
    assert merged["verified_claims"][: len(LOCKED_CLAIMS)] == list(LOCKED_CLAIMS)
    assert merged["gold_master_id"] == GOLD_MASTER_ID
    assert applies(merged)


def test_circuit_svgs_are_symbols_not_boxes():
    primary = circuit_primary_svg()
    secondary = circuit_secondary_svg()
    assert primary.startswith("<svg")
    assert secondary.startswith("<svg")
    assert 'fill="#FFF9EE"' in primary
    assert "#0B2E59" in primary and "#008C95" in primary
    assert "ammeter" in primary.lower()
    assert "conventional current" in primary.lower()
    assert "Rₛ" in secondary or "R_s" in secondary or "R₁" in secondary
    assert "Navy = series" in secondary
    assert "Teal = parallel" in secondary
    # Colour means series vs parallel, not decoration.
    assert secondary.count('stroke="#0B2E59"') >= 1
    assert secondary.count('stroke="#008C95"') >= 1
    # Not the old four-box flowchart (Cell → Switch → Bulb → Wire as rounded rects).
    assert primary.count("<rect") <= 2  # canvas fill only
    assert "width=\"90\" height=\"48\"" not in primary


def test_compose_electricity_stamps_gold_master_and_visual_fork():
    out = compose_adaptations_from_clg(ELECTRICITY)
    assert out.get("_electricity_gold_master", {}).get("id") == GOLD_MASTER_ID
    std = out["standard"]
    vis = out["visual"]
    assert (std.get("lce") or {}).get("gold_master") is True
    assert (vis.get("lce") or {}).get("gold_master_fork") is True
    assert (vis.get("lce") or {}).get("pedagogy_sequence") == "visual_first"
    assert (std.get("lce") or {}).get("pedagogy_sequence") == "explanation_then_diagram"

    std_roles = [str(s.get("role")) for s in std["sections"]]
    vis_roles = [str(s.get("role")) for s in vis["sections"]]
    assert std_roles[0] == "introduction"
    assert vis_roles[0] == "visual"
    assert std_roles.count("concept") >= 6
    assert vis_roles.count("concept") >= 6

    std_titles = [str(s.get("title")) for s in std["sections"] if s.get("role") == "concept"]
    vis_titles = [str(s.get("title")) for s in vis["sections"] if s.get("role") == "concept"]
    assert std_titles != vis_titles

    std_blob = _blob(std)
    vis_blob = _blob(vis)
    for claim in LOCKED_CLAIMS:
        assert claim.lower()[:48] in std_blob or all(
            w in std_blob for w in claim.lower().split()[:4]
        )
        assert claim.lower()[:48] in vis_blob or all(
            w in vis_blob for w in claim.lower().split()[:4]
        )

    for term, _ in ELECTRICITY_TERMS[:6]:
        assert term.lower() in std_blob
        assert term.lower() in vis_blob

    banned_hit = [
        phrase
        for phrase in BANNED_AUTHORING
        if phrase in std_blob or phrase in vis_blob
    ]
    assert not banned_hit, banned_hit

    svg = str(std.get("svg_diagram") or "")
    assert svg.startswith("<svg")
    assert "cell" in svg.lower() or "ammeter" in svg.lower()
    assert vis.get("svg_diagram", "").startswith("<svg")


def test_gold_forks_share_core_hash_and_pass_fidelity():
    out = compose_adaptations_from_clg(ELECTRICITY)
    core = out["_canonical"]["core"]
    report = validate_curriculum_fidelity(core, {"standard": out["standard"], "visual": out["visual"]})
    assert report["ok"], report["failures"]
    std_hash = (out["standard"].get("lce") or {}).get("canonical_hash") or (out["standard"].get("lce") or {}).get(
        "claim_board_hash"
    )
    vis_hash = (out["visual"].get("lce") or {}).get("claim_board_hash")
    assert vis_hash == claim_board_hash()
    assert (out["standard"].get("lce") or {}).get("claim_board_hash") == vis_hash
    rebuilt = extract_essential_learning_core(out["standard"], out["_intelligence_board"])
    assert rebuilt["hash"] == core["hash"]
    assert std_hash == core["hash"] or std_hash == claim_board_hash()


def test_visual_is_not_a_simplified_clone():
    out = compose_adaptations_from_clg(ELECTRICITY)
    std_text = instructional_text(out["standard"])
    vis_text = instructional_text(out["visual"])
    ratio = SequenceMatcher(None, std_text, vis_text).ratio()
    assert ratio < 0.72, ratio
    assert "Follow the current around this loop" in vis_text
    assert "A bird sits on a live" in std_text
    assert "Point, then explain" in vis_text
    assert "Follow the current around this loop" not in std_text
    assert "176 Ω" in vis_text or "176" in vis_text
    assert "1100" in std_text
    assert "20 Ω" in std_text or "20 Ω" in std_text.replace(" ", "")
    assert "6.0" in std_text and "0.30" in std_text
    assert "read this evidence" not in std_text.lower()


def test_compose_from_upload_stamps_gold_without_llm():
    pkg = compose_from_upload(
        "A torch needs a complete circuit.",
        filename="NCERT_Class10_Electricity.pdf",
    )
    assert pkg is not None
    assert pkg.get("_electricity_gold_master", {}).get("id") == GOLD_MASTER_ID
    assert pkg["standard"]["sections"][0]["role"] == "introduction"
    assert pkg["visual"]["sections"][0]["role"] == "visual"
    assert compose_from_upload("Rain fills the pond.", filename="water_cycle.pdf") is None


def test_gold_master_does_not_claim_metals_conductors_of_electricity():
    metals = {
        "topic": "Metals and Non-metals",
        "verified_claims": [
            "Metals are usually shiny, malleable, ductile, and good conductors of heat and electricity.",
        ],
        "source_text": (
            "Metals are elements that are usually shiny, malleable, ductile, "
            "and good conductors of heat and electricity."
        ),
    }
    assert not applies(metals)
    out = compose_adaptations_from_clg(
        {
            **metals,
            "subject_key": "science",
            "claim_texts": metals["verified_claims"],
            "core_concepts": [
                {"name": "Malleability", "explanation": "Malleability lets metals be hammered into sheets."},
                {"name": "Ductility", "explanation": "Ductility lets metals be drawn into wires."},
            ],
            "facts": [],
            "vocabulary": [],
            "assessment_outcomes": [],
        }
    )
    assert not out.get("_electricity_gold_master")
    wall = " ".join(
        str(c.get("title") or "") + " " + str(c.get("idea") or "")
        for c in (out.get("_lesson_wall") or [])
    ).lower()
    assert "malleab" in wall


def test_gold_master_does_not_claim_force_and_pressure():
    assert not applies(
        {
            "topic": "Force and Pressure",
            "verified_claims": [
                "Force is a push or a pull.",
                "Pressure equals force divided by area.",
                "Air resistance slows a falling paper.",
            ],
        }
    )


def test_stamp_helpers_match_compose():
    page = stamp_mainstream({"topic": "Electricity"})
    vis = stamp_visual(page, {"concepts": [n for n, _ in ELECTRICITY_TERMS]})
    assert page["sections"][0]["role"] == "introduction"
    assert vis["sections"][0]["role"] == "visual"
    assert page["lce"]["claim_board_hash"] == vis["lce"]["claim_board_hash"]


def test_dyslexia_smart_is_one_idea_per_card_not_grade_three():
    out = compose_adaptations_from_clg(ELECTRICITY)
    ld = out["ld"]
    assert (ld.get("lce") or {}).get("pedagogy_sequence") == "one_idea_per_card"
    assert (ld.get("lce") or {}).get("audio_same_sentences") is True
    blob = _blob(ld)
    assert "v = ir" in blob or "v=ir" in blob.replace(" ", "")
    assert "say it back" in blob
    assert "grade 3" not in blob
    speeches = [
        str(s.get("speech") or "")
        for s in ld["sections"]
        if s.get("role") == "concept" and s.get("speech")
    ]
    assert speeches
    assert all("say it back" not in sp.lower() for sp in speeches)
    concept_titles = [str(s.get("title")) for s in ld["sections"] if s.get("role") == "concept"]
    assert len(concept_titles) >= 6
    std_text = instructional_text(out["standard"])
    assert SequenceMatcher(None, std_text, instructional_text(ld)).ratio() < 0.85


def test_ell_keeps_board_english_and_starts_with_oral_rehearsal():
    out = compose_adaptations_from_clg(ELECTRICITY)
    ell = out["ell"]
    assert (ell.get("lce") or {}).get("pedagogy_sequence") == "oral_then_frame"
    blob = _blob(ell)
    for term in ("current", "resistance", "potential difference"):
        assert term in blob
    assert "oral rehearsal" in blob
    assert "easy word" not in blob
    assert "baby talk" not in blob
    titles = [str(s.get("title")).lower() for s in ell["sections"]]
    assert titles[0] == "introduction"
    assert any("oral" in t for t in titles[:3])
    std_text = instructional_text(out["standard"])
    assert SequenceMatcher(None, std_text, instructional_text(ell)).ratio() < 0.85


def test_gold_practice_five_hidden_then_transfer():
    pack = gold_practice_pack()
    assert pack["schema"] == "alora.gold_practice.v1"
    assert len(pack["items"]) == 5
    assert pack.get("transfer")
    for item in pack["items"]:
        prompt = str(item["prompt"]).lower()
        key = str(item["key"]).lower()
        assert key
        assert key not in prompt
        assert "answer:" not in prompt
    bird = pack["items"][0]
    assert mark_gold_answer(
        "Both feet are at the same potential so there is no potential difference and no current.",
        bird,
    )
    assert not mark_gold_answer("because birds are small", bird)
    out = compose_adaptations_from_clg(ELECTRICITY)
    assert out.get("_gold_practice", {}).get("items")
    assert len(out["standard"]["gold_practice"]["items"]) == 5
    assert out.get("_electricity_gold_master", {}).get("forks") == [
        "standard",
        "visual",
        "ld",
        "ell",
    ]


def test_landing_identity_fields_not_complexity():
    from pathlib import Path

    from analytics_engine import (
        detect_stated_grade,
        enrich_lesson_identity,
        humanize_subject,
        lesson_name_from_source,
    )

    assert detect_stated_grade("Grade_8_Electricity.pdf") == 8
    assert humanize_subject("science") == "Science"
    assert "Electricity" in lesson_name_from_source("Grade_8_Electricity.pdf")
    report = enrich_lesson_identity(
        {"reading_level": "Grade 8"},
        topic="Electricity",
        subject="science",
        filename="Grade_8_Electricity.pdf",
    )
    assert report["subject"] == "Science"
    assert "Electricity" in report["lesson_name"]
    assert report["grade"] == "Grade 8"
    src = Path("ui_helpers.py").read_text(encoding="utf-8")
    assert "Lesson Complexity" not in src
    assert "<h4>Subject</h4>" in src
    assert "<h4>Lesson</h4>" in src
    assert "<h4>Grade</h4>" in src
