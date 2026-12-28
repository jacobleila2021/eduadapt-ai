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
    std_text = instructional_text(std).lower()
    vis_text = instructional_text(vis).lower()
    assert "evaporat" in std_text and "evaporat" in vis_text
    assert vis_text != std_text
    blob = (std_text + " " + vis_text).lower()
    for banned in BANNED_AUTHORING:
        assert banned not in blob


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
