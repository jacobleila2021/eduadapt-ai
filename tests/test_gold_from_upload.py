"""Gold Master compose on every upload — Electricity locked, others via LCE."""

from __future__ import annotations

from engines.lesson_composition_engine.composer import compose_gold_from_upload
from engines.lesson_composition_engine.publisher_style_guide import BANNED_AUTHORING
from engines.lesson_composition_engine.recovery import instructional_text


WATER = (
    "The water cycle moves water between the Earth's surface and the atmosphere. "
    "Evaporation turns liquid water into water vapour when the Sun heats a lake or ocean. "
    "Condensation forms clouds when water vapour cools. "
    "Precipitation returns water as rain or snow. "
    "Collection gathers water in rivers, lakes, and oceans so the cycle can start again."
)

METALS = (
    "Metals are elements that are usually shiny, malleable, ductile, "
    "and good conductors of heat and electricity. "
    "Malleability lets metals be hammered into sheets. "
    "Ductility lets metals be drawn into wires. "
    "Non-metals are often dull and poor conductors."
)


def test_electricity_upload_still_locks_gold_master():
    pkg = compose_gold_from_upload(
        "A torch needs a complete circuit. Ohm's law states V = IR.",
        filename="Grade_8_Electricity.pdf",
    )
    assert pkg is not None
    assert pkg.get("_electricity_gold_master")
    assert pkg["standard"]["sections"][0]["role"] == "introduction"
    assert pkg["visual"]["sections"][0]["role"] == "visual"


def test_water_cycle_upload_composes_gold_without_llm():
    pkg = compose_gold_from_upload(WATER, filename="water_cycle.pdf")
    assert pkg is not None
    assert not pkg.get("_electricity_gold_master")
    assert pkg.get("_gold_master", {}).get("source") == "lce_upload"
    std = pkg["standard"]
    vis = pkg["visual"]
    assert std["sections"][0]["role"] == "introduction"
    assert vis["sections"][0]["role"] == "visual"
    assert (std.get("lce") or {}).get("pedagogy_sequence") == "explanation_then_diagram"
    assert (vis.get("lce") or {}).get("pedagogy_sequence") == "visual_first"
    std_hash = (std.get("lce") or {}).get("canonical_hash")
    vis_hash = (vis.get("lce") or {}).get("canonical_hash")
    assert std_hash and std_hash == vis_hash
    ld = pkg["ld"]
    ell = pkg["ell"]
    assert (ld.get("lce") or {}).get("pedagogy_sequence") == "one_idea_per_card"
    assert (ell.get("lce") or {}).get("pedagogy_sequence") == "oral_then_frame"
    assert instructional_text(ld) != instructional_text(std)
    assert "oral rehearsal" in instructional_text(ell).lower()
    assert pkg.get("_gold_practice", {}).get("items")
    std_text = instructional_text(std).lower()
    vis_text = instructional_text(vis).lower()
    assert "evaporat" in std_text and "evaporat" in vis_text
    assert vis_text != std_text
    blob = (std_text + " " + vis_text).lower()
    for banned in BANNED_AUTHORING:
        assert banned not in blob


FRACTIONS = (
    "A fraction names a part of a whole. "
    "The numerator is the number of equal parts taken. "
    "The denominator is how many equal parts the whole is divided into. "
    "Two fractions are equivalent when they name the same amount, such as 1/2 and 2/4. "
    "To add fractions with the same denominator, add the numerators and keep the denominator."
)

GRAMMAR = (
    "A noun names a person, place, thing, or idea. "
    "A verb tells an action or a state of being. "
    "An adjective describes a noun. "
    "Tense shows when an action happens: past, present, or future. "
    "A sentence needs a subject and a verb to be complete."
)

HISTORY = (
    "The French Revolution began in 1789 when the people of France challenged the monarchy. "
    "The Estates-General met because the king needed money. "
    "The storming of the Bastille became a symbol of the revolution. "
    "Liberty, equality, and fraternity were the ideas that spread across Europe. "
    "The revolution ended the old privileges of the nobility."
)


def test_metals_upload_is_gold_not_electricity():
    pkg = compose_gold_from_upload(METALS, filename="Metals_and_Non-metals.pdf")
    assert pkg is not None
    assert not pkg.get("_electricity_gold_master")
    wall = " ".join(
        str(c.get("title") or "") + " " + str(c.get("idea") or "")
        for c in (pkg.get("_lesson_wall") or [])
    ).lower()
    assert "malleab" in wall
    assert pkg["visual"]["sections"][0]["role"] == "visual"


def test_fractions_upload_is_maths_gold_master():
    pkg = compose_gold_from_upload(FRACTIONS, filename="Class_6_Fractions.pdf")
    assert pkg is not None
    assert not pkg.get("_electricity_gold_master")
    gold = pkg.get("_gold_master") or {}
    assert gold.get("source") == "lce_upload"
    assert gold.get("subject") == "mathematics"
    assert gold.get("claim_board_hash")
    std_text = instructional_text(pkg["standard"]).lower()
    vis_text = instructional_text(pkg["visual"]).lower()
    assert "numerator" in std_text and "denominator" in vis_text
    assert "drawing pin" not in std_text
    assert pkg["visual"]["sections"][0]["role"] == "visual"
    assert pkg["standard"]["sections"][0]["role"] == "introduction"
    assert (pkg["standard"].get("lce") or {}).get("canonical_hash") == (
        pkg["visual"].get("lce") or {}
    ).get("canonical_hash")


def test_grammar_upload_is_english_gold_master():
    pkg = compose_gold_from_upload(GRAMMAR, filename="English_Grammar_Nouns.pdf")
    assert pkg is not None
    gold = pkg.get("_gold_master") or {}
    assert gold.get("subject") == "english"
    blob = instructional_text(pkg["standard"]).lower() + instructional_text(
        pkg["visual"]
    ).lower()
    assert "noun" in blob and "verb" in blob
    assert "the science of" not in blob
    assert pkg["visual"]["sections"][0]["role"] == "visual"


def test_revolution_upload_is_history_gold_master():
    pkg = compose_gold_from_upload(HISTORY, filename="The_French_Revolution.pdf")
    assert pkg is not None
    gold = pkg.get("_gold_master") or {}
    assert gold.get("subject") in {"history", "social_science"}
    blob = instructional_text(pkg["standard"]).lower()
    assert "bastille" in blob or "1789" in blob
    assert gold.get("claim_board_hash")
