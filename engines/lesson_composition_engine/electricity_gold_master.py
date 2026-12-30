"""Electricity Gold Master — locked claim board + distinct learner forks.

Not a new intelligence engine. Hand-authored educational content that LCE
composes when the topic is Electricity (Class 8–10 CBSE Science). Facts stay
locked across Mainstream, Visual, Dyslexia Smart, and ELL; only sequence,
examples, load, and representation change.

Cream / navy / teal circuit diagrams use the existing publisher look.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from typing import Any, Mapping

from engines.lesson_composition_engine.publisher_style_guide import CREAM, TEAL
from engines.lesson_composition_engine.vocab_quality import (
    ELECTRICITY_TERMS,
    is_magnetism_topic,
)

# Body markers for the Electricity chapter — not a lone "electricity"
# (Metals are "conductors of electricity") or "resistance" (Force and Pressure).
_CHAPTER_MARKERS = (
    "ohm",
    "electric circuit",
    "electric current",
    "potential difference",
    "kilowatt",
    "heating effect",
    "ammeter",
    "voltmeter",
    "series combination",
    "parallel combination",
)
_TOPIC_MARKERS = (
    "electricity",
    "ohm",
    "electric circuit",
    "electric current",
)
_NOT_THIS_CHAPTER = (
    "malleab",
    "ductil",
    "non-metal",
    "nonmetal",
    "lustre",
    "luster",
    "sonorous",
)

# Existing golden-SVG ink (matches water-cycle / circuit exemplars).
NAVY = "#0B2E59"
INK = "#111827"
MUTED = "#374151"
CREAM_CARD = "#FFFDF6"
TEAL_SOFT = "#e6f7f8"

GOLD_MASTER_ID = "electricity.cbse.8-10"
GOLD_MASTER_TOPIC = "Electricity"

# --------------------------------------------------------------------------
# Locked Essential Learning Core (facts never change between forks)
# --------------------------------------------------------------------------

LOCKED_CLAIMS: tuple[str, ...] = (
    "Electric current is the rate of flow of electric charge through a conductor.",
    "An electric circuit is a closed path that allows electric current to flow.",
    "Potential difference between two points is the work done to move a unit charge from one point to the other.",
    "Resistance is the property of a conductor that opposes the flow of electric current.",
    "Ohm's law states that V = IR at constant temperature.",
    "In a series combination, resistors are joined end to end so the same current flows through each.",
    "In a parallel combination, resistors share the same potential difference.",
    "Electric power is the rate of consumption of electrical energy.",
    "The heating effect of electric current is used in devices such as the electric iron, toaster, and fuse.",
    "The commercial unit of electrical energy is the kilowatt hour.",
)

LOCKED_FORMULAE: tuple[dict[str, str], ...] = (
    {"name": "Ohm's law", "statement": "V = IR (constant temperature)"},
    {"name": "Series resistance", "statement": "R_s = R_1 + R_2 + R_3 + …"},
    {"name": "Parallel resistance", "statement": "1/R_p = 1/R_1 + 1/R_2 + 1/R_3 + …"},
    {"name": "Electric power", "statement": "P = VI = I²R = V²/R"},
    {"name": "Electrical energy", "statement": "1 kWh = 3.6 × 10^6 J"},
)

LOCKED_MISCONCEPTIONS: tuple[dict[str, str], ...] = (
    {
        "label": "Current is used up in the bulb.",
        "correction": (
            "The same current leaves the cell and returns to it. The bulb converts "
            "electrical energy into light and heat; it does not consume charge."
        ),
    },
    {
        "label": "A thicker wire has more resistance because there is more material.",
        "correction": (
            "Resistance falls when the cross-section area rises. A thick wire of the "
            "same material and length lets current pass more easily than a thin wire."
        ),
    },
    {
        "label": "Household lamps are wired in series like cheap fairy lights.",
        "correction": (
            "Home appliances are wired in parallel so each receives the same voltage "
            "and can be switched independently."
        ),
    },
    {
        "label": "A fuse in parallel still protects the circuit.",
        "correction": (
            "A fuse must be in series with the load. Only then does the whole current "
            "pass through it, so it can melt and break the path."
        ),
    },
)

LOCKED_EXAM_ITEMS: tuple[dict[str, str], ...] = (
    {
        "kind": "practice",
        "question": "Why does a torch stay dark when its switch is open?",
        "answer": (
            "An open switch breaks the closed path. Electric current needs a complete "
            "circuit from the cell, through the bulb, and back. No closed path means "
            "no current, so the filament stays cold and dark."
        ),
    },
    {
        "kind": "practice",
        "question": "A 3 V cell drives 0.50 A through a bulb. Find the resistance of the bulb.",
        "answer": (
            "Ohm's law: R = V/I = 3.0 / 0.50 = 6.0 Ω. The filament opposes current "
            "with 6 ohm of resistance at that temperature."
        ),
    },
    {
        "kind": "practice",
        "question": "Two 4 Ω resistors are joined in series. What is the equivalent resistance?",
        "answer": (
            "In series the same current flows through each resistor, so "
            "R_s = 4 + 4 = 8 Ω."
        ),
    },
    {
        "kind": "exam",
        "question": "On what factors does the resistance of a conductor depend?",
        "answer": (
            "Resistance of a conductor depends on its length (R increases with length), "
            "area of cross-section (R decreases when area increases), and the material "
            "(resistivity). Temperature also changes resistance for most metals."
        ),
    },
    {
        "kind": "exam",
        "question": (
            "Will current flow more easily through a thick wire or a thin wire of the "
            "same material and length? Give the reason."
        ),
        "answer": (
            "Current flows more easily through the thick wire. A larger cross-section "
            "area lowers resistance, so for the same potential difference the current "
            "I = V/R is larger."
        ),
    },
    {
        "kind": "exam",
        "question": "An electric motor takes 5 A from a 220 V line. Determine the power of the motor.",
        "answer": (
            "P = VI = 220 × 5 = 1100 W. The motor converts 1100 joules of electrical "
            "energy each second."
        ),
    },
    {
        "kind": "hots",
        "question": (
            "Why is a fuse always connected in series in a household circuit? What "
            "would happen if it were connected in parallel with the appliance?"
        ),
        "answer": (
            "The fuse must carry the full current of the load so that an overload "
            "melts it and opens the path. In parallel, most of the current would "
            "bypass the fuse through the appliance, so the fuse would not blow and "
            "the wiring could overheat."
        ),
    },
    {
        "kind": "hots",
        "question": (
            "Cheap fairy lights often go dark when one bulb fails, but a ceiling fan "
            "and a lamp in the same room can still work if one is off. Explain using "
            "series and parallel combination."
        ),
        "answer": (
            "Fairy lights are usually a series string: one broken filament opens the "
            "only path, so current stops everywhere. The fan and lamp are in parallel: "
            "each has its own path from the supply, so switching one off does not "
            "break the other path."
        ),
    },
)

LOCKED_VISUALS: tuple[dict[str, str], ...] = (
    {
        "caption": "Closed series circuit: cell, switch, bulb and ammeter.",
        "kind": "circuit",
        "visual_id": "electricity.series_loop",
    },
    {
        "caption": "Series resistors versus parallel resistors.",
        "kind": "circuit",
        "visual_id": "electricity.series_parallel",
    },
)


def claim_board_hash(claims: list[str] | None = None) -> str:
    payload = list(claims if claims is not None else LOCKED_CLAIMS)
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]


def locked_claim_board() -> dict[str, Any]:
    """The hashed Essential Learning Core for Electricity — facts only."""
    concepts = [{"name": name, "explanation": expl} for name, expl in ELECTRICITY_TERMS]
    board = {
        "schema": "alora.electricity_claim_board.v1",
        "id": GOLD_MASTER_ID,
        "topic": GOLD_MASTER_TOPIC,
        "subject": "physics",
        "subject_key": "science",
        "verified_claims": list(LOCKED_CLAIMS),
        "concepts": concepts,
        "concept_hierarchy": [name for name, _ in ELECTRICITY_TERMS],
        "teaching_sequence": [name for name, _ in ELECTRICITY_TERMS],
        "formulae": [dict(row) for row in LOCKED_FORMULAE],
        "misconceptions": [dict(row) for row in LOCKED_MISCONCEPTIONS],
        "exam_items": [dict(row) for row in LOCKED_EXAM_ITEMS],
        "visual_opportunities": [dict(row) for row in LOCKED_VISUALS],
        "vocabulary": [name for name, _ in ELECTRICITY_TERMS],
        "learning_goals": [
            "Explain current, potential difference, resistance, Ohm's law, series and parallel combination, and electric power.",
        ],
    }
    board["hash"] = claim_board_hash(list(board["verified_claims"]))
    return board


def applies(board: Mapping[str, Any] | None = None, clg: Mapping[str, Any] | None = None) -> bool:
    board = dict(board or {})
    clg = dict(clg or {})
    topic = str(board.get("topic") or clg.get("topic") or "")
    blob = " ".join(
        [
            " ".join(str(c) for c in (board.get("verified_claims") or [])),
            str(board.get("source_text") or ""),
            str(clg.get("source_text") or ""),
            " ".join(str(c) for c in (clg.get("claim_texts") or [])),
            str(board.get("source_filename") or clg.get("source_filename") or ""),
            str(board.get("filename") or clg.get("filename") or ""),
        ]
    )
    if is_magnetism_topic(topic, blob):
        return False
    packed = f"{topic} {blob}".lower()
    if any(k in packed for k in _NOT_THIS_CHAPTER) and not any(
        k in packed for k in ("ohm", "electric circuit", "potential difference")
    ):
        return False
    heading = " ".join(
        [
            topic,
            str(board.get("source_filename") or ""),
            str(clg.get("source_filename") or ""),
            str(board.get("filename") or ""),
            str(clg.get("filename") or ""),
        ]
    ).lower()
    if any(k in heading for k in _TOPIC_MARKERS):
        return True
    return any(marker in packed for marker in _CHAPTER_MARKERS)


def _dedupe_texts(items: list[str], *, limit: int = 24) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = " ".join(str(item or "").lower().split())
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(str(item).strip())
        if len(out) >= limit:
            break
    return out


def merge_locked_board(board: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Inject the locked Electricity core into an intelligence board."""
    out = dict(board or {})
    locked = locked_claim_board()
    existing_claims = [str(c).strip() for c in (out.get("verified_claims") or []) if str(c).strip()]
    out["verified_claims"] = _dedupe_texts(list(LOCKED_CLAIMS) + existing_claims, limit=16)
    have = {
        str(c.get("name") or "").strip().lower()
        for c in (out.get("concepts") or [])
        if isinstance(c, dict)
    }
    concepts = [dict(c) for c in (out.get("concepts") or []) if isinstance(c, dict)]
    for row in locked["concepts"]:
        name = str(row.get("name") or "").strip()
        if not name or name.lower() in have:
            continue
        concepts.insert(len([c for c in concepts if str(c.get("name") or "").strip()]), row)
        have.add(name.lower())
    # Locked concept names lead the teaching sequence.
    lead = [dict(row) for row in locked["concepts"]]
    rest = [
        c
        for c in concepts
        if str(c.get("name") or "").strip().lower()
        not in {str(r.get("name") or "").lower() for r in lead}
    ]
    out["concepts"] = (lead + rest)[:12]
    out["concept_hierarchy"] = [str(c.get("name") or "") for c in out["concepts"]]
    out["teaching_sequence"] = list(out["concept_hierarchy"])
    existing_misc = [dict(m) for m in (out.get("misconceptions") or []) if isinstance(m, dict)]
    labels = {str(m.get("label") or "").lower() for m in existing_misc}
    for row in LOCKED_MISCONCEPTIONS:
        if str(row["label"]).lower() not in labels:
            existing_misc.append(dict(row))
    out["misconceptions"] = existing_misc[:8]
    visuals = [dict(v) for v in (out.get("visual_opportunities") or []) if isinstance(v, dict)]
    captions = {str(v.get("caption") or "").lower() for v in visuals}
    for row in LOCKED_VISUALS:
        if str(row["caption"]).lower() not in captions:
            visuals.insert(0, dict(row))
    out["visual_opportunities"] = visuals[:8]
    vocab = _dedupe_texts(
        [name for name, _ in ELECTRICITY_TERMS] + [str(v) for v in (out.get("vocabulary") or [])],
        limit=12,
    )
    out["vocabulary"] = vocab
    out["topic"] = GOLD_MASTER_TOPIC
    out["gold_master_id"] = GOLD_MASTER_ID
    out["claim_board_hash"] = claim_board_hash(list(out["verified_claims"])[: len(LOCKED_CLAIMS)])
    out["locked_formulae"] = [dict(row) for row in LOCKED_FORMULAE]
    out["ready_to_author"] = True
    return out


def merge_locked_board_if_electricity(board: Mapping[str, Any] | None = None) -> dict[str, Any]:
    out = dict(board or {})
    if applies(out):
        return merge_locked_board(out)
    return out


# --------------------------------------------------------------------------
# Publisher-look circuit diagrams (symbols, not labelled boxes)
# --------------------------------------------------------------------------

def _svg(width: int, height: int, title: str, aria: str, inner: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{aria}">'
        f'<rect width="100%" height="100%" fill="{CREAM}"/>'
        f'<text x="{width // 2}" y="22" text-anchor="middle" font-family="Georgia, serif" '
        f'font-size="15" fill="{NAVY}">{title}</text>'
        f"{inner}</svg>"
    )


def circuit_primary_svg() -> str:
    """Closed series loop: cell, closed switch, bulb, ammeter — conventional current."""
    inner = f"""
<g fill="none" stroke="{NAVY}" stroke-width="2.2" stroke-linecap="round">
  <!-- outer loop -->
  <path d="M88 86 H 470 V 210 H 88 V 86"/>
  <!-- cell: long positive, short negative -->
  <line x1="88" y1="118" x2="88" y2="178" stroke-width="4"/>
  <line x1="100" y1="128" x2="100" y2="168" stroke-width="2.4"/>
  <!-- closed switch on top rail -->
  <line x1="230" y1="86" x2="268" y2="86"/>
  <circle cx="230" cy="86" r="3.5" fill="{NAVY}"/>
  <circle cx="268" cy="86" r="3.5" fill="{NAVY}"/>
  <!-- bulb: circle with filament cross -->
  <circle cx="470" cy="148" r="22"/>
  <path d="M456 134 L 484 162 M 484 134 L 456 162"/>
  <!-- ammeter -->
  <circle cx="278" cy="210" r="18"/>
</g>
<text x="64" y="152" font-family="Georgia, serif" font-size="13" fill="{NAVY}">+</text>
<text x="108" y="152" font-family="Georgia, serif" font-size="13" fill="{NAVY}">−</text>
<text x="70" y="202" font-family="Georgia, serif" font-size="12" fill="{MUTED}">cell</text>
<text x="236" y="72" font-family="Georgia, serif" font-size="12" fill="{MUTED}">switch (closed)</text>
<text x="488" y="152" font-family="Georgia, serif" font-size="12" fill="{MUTED}">bulb</text>
<text x="270" y="216" text-anchor="middle" font-family="Georgia, serif" font-size="13" fill="{NAVY}">A</text>
<text x="278" y="246" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{MUTED}">ammeter</text>
<!-- conventional current arrows -->
<g fill="{TEAL}" stroke="{TEAL}">
  <path d="M150 86 l10 -5 v10 z"/>
  <path d="M360 86 l10 -5 v10 z"/>
  <path d="M470 190 l-5 10 h10 z"/>
  <path d="M160 210 l-10 5 v-10 z"/>
</g>
<text x="320" y="58" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{TEAL}">conventional current I</text>
<text x="280" y="268" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{INK}">Closed path: charge leaves the cell, lights the bulb, and returns.</text>
"""
    return _svg(560, 280, "A closed series circuit", "Series circuit with cell, closed switch, bulb and ammeter", inner)


def circuit_secondary_svg() -> str:
    """Series versus parallel — navy = one path, teal = two paths (meaning, not decoration)."""
    inner = f"""
<text x="140" y="40" text-anchor="middle" font-family="Georgia, serif" font-size="13" fill="{NAVY}">Navy = series — one path</text>
<text x="420" y="40" text-anchor="middle" font-family="Georgia, serif" font-size="13" fill="{TEAL}">Teal = parallel — two paths</text>
<g fill="none" stroke="{NAVY}" stroke-width="2.2" stroke-linecap="round">
  <line x1="48" y1="90" x2="48" y2="150" stroke-width="4"/>
  <line x1="58" y1="100" x2="58" y2="140"/>
  <path d="M58 120 H 90"/>
  <path d="M90 120 l8 -10 8 20 8 -20 8 20 8 -10"/>
  <path d="M130 120 H 150"/>
  <path d="M150 120 l8 -10 8 20 8 -20 8 20 8 -10"/>
  <path d="M190 120 H 232 V 170 H 48 V 150"/>
</g>
<g fill="none" stroke="{TEAL}" stroke-width="2.2" stroke-linecap="round">
  <line x1="328" y1="90" x2="328" y2="150" stroke-width="4"/>
  <line x1="338" y1="100" x2="338" y2="140"/>
  <path d="M338 120 H 368"/>
  <path d="M368 88 H 500 V 120"/>
  <path d="M368 152 H 500 V 120"/>
  <path d="M400 88 l8 -10 8 20 8 -20 8 20 8 -10"/>
  <path d="M400 152 l8 -10 8 20 8 -20 8 20 8 -10"/>
  <path d="M500 120 H 532 V 170 H 328 V 150"/>
</g>
<text x="110" y="96" font-family="Georgia, serif" font-size="12" fill="{NAVY}">R₁</text>
<text x="170" y="96" font-family="Georgia, serif" font-size="12" fill="{NAVY}">R₂</text>
<text x="140" y="196" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{INK}">Rₛ = R₁ + R₂</text>
<text x="428" y="74" font-family="Georgia, serif" font-size="12" fill="{TEAL}">R₁</text>
<text x="428" y="186" font-family="Georgia, serif" font-size="12" fill="{TEAL}">R₂</text>
<text x="420" y="216" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{INK}">1/Rₚ = 1/R₁ + 1/R₂</text>
<text x="280" y="248" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{MUTED}">Navy: same current. Teal: same potential difference.</text>
"""
    return _svg(560, 268, "Series and parallel resistors", "Navy series path versus teal parallel paths", inner)


def circuit_open_closed_svg() -> str:
    """Two panels: open switch (dark bulb) vs closed switch (lit bulb)."""
    inner = f"""
<text x="150" y="48" text-anchor="middle" font-family="Georgia, serif" font-size="13" fill="{NAVY}">Open switch — dark</text>
<text x="410" y="48" text-anchor="middle" font-family="Georgia, serif" font-size="13" fill="{NAVY}">Closed switch — lit</text>
<g fill="none" stroke="{NAVY}" stroke-width="2.1">
  <rect x="40" y="62" width="220" height="150" rx="10" fill="{CREAM_CARD}" stroke="{TEAL}"/>
  <rect x="300" y="62" width="220" height="150" rx="10" fill="{TEAL_SOFT}" stroke="{NAVY}"/>
  <path d="M70 90 H 230 V 170 H 70 V 90"/>
  <line x1="70" y1="110" x2="70" y2="150" stroke-width="3.5"/>
  <line x1="78" y1="118" x2="78" y2="142"/>
  <circle cx="140" cy="90" r="3" fill="{NAVY}"/>
  <line x1="140" y1="90" x2="168" y2="74"/>
  <circle cx="230" cy="130" r="16"/>
  <path d="M220 120 L 240 140 M 240 120 L 220 140"/>
  <path d="M330 90 H 490 V 170 H 330 V 90"/>
  <line x1="330" y1="110" x2="330" y2="150" stroke-width="3.5"/>
  <line x1="338" y1="118" x2="338" y2="142"/>
  <circle cx="400" cy="90" r="3" fill="{NAVY}"/>
  <line x1="400" y1="90" x2="430" y2="90"/>
  <circle cx="490" cy="130" r="16" fill="#fff4c4" stroke="{NAVY}"/>
  <path d="M480 120 L 500 140 M 500 120 L 480 140"/>
</g>
<text x="150" y="198" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{MUTED}">break in the path</text>
<text x="410" y="198" text-anchor="middle" font-family="Georgia, serif" font-size="12" fill="{MUTED}">complete loop</text>
"""
    return _svg(560, 230, "Open circuit and closed circuit", "Open switch leaves the bulb dark; closed switch completes the loop", inner)


# --------------------------------------------------------------------------
# Hand-authored Mainstream (explanation → diagram) and Visual (diagram → explanation)
# --------------------------------------------------------------------------

def _qa_block(kind: str) -> str:
    items = [row for row in LOCKED_EXAM_ITEMS if row["kind"] == kind]
    blocks: list[str] = []
    for i, row in enumerate(items, 1):
        blocks.append(f"{i}. {row['question']}\nAnswer: {row['answer']}\n")
    return "\n".join(blocks).rstrip() + "\n"


def _sec(title: str, role: str, body: str, **extra: Any) -> dict[str, Any]:
    row: dict[str, Any] = {"title": title, "role": role, "body": body.strip()}
    row.update(extra)
    return row


MAINSTREAM_BIG_IDEA = (
    "Electric current is charge moving around a complete circuit. Potential difference "
    "drives that flow, resistance opposes it, and Ohm's law ties the three together: V = IR."
)

VISUAL_BIG_IDEA = (
    "Read the circuit first. A closed loop lights the bulb; an open switch stops the flow. "
    "Series is one path, parallel is two, and the meters on the diagram are Ohm's law in action."
)


def mainstream_sections() -> list[dict[str, Any]]:
    """Textbook path: story and definitions, then the labelled circuit."""
    return [
        _sec(
            "Introduction",
            "introduction",
            "A bird sits on a live overhead wire and does not get a shock. A person who "
            "touches the same wire while standing on the ground can be killed. Why is the bird safe? "
            "Both of the bird's feet are on one wire, so they are at the same potential. "
            "Potential difference between two points is the work done to move a unit charge from one point to the other. "
            "With no potential difference across the bird, no current flows through its body. "
            "The person on the ground completes a path from the wire, through the body, to earth — "
            "a large potential difference, so a large current. "
            "Electric current is the rate of flow of electric charge through a conductor, and it needs "
            "that closed path. This lesson is the physics of that discrepancy.",
        ),
        _sec(
            "Electric current",
            "concept",
            "Electric current is the rate of flow of electric charge through a conductor. "
            "If one coulomb of charge passes a point each second, the current is one ampere. "
            "In diagrams, arrows of conventional current leave the positive terminal of the cell "
            "and travel toward the negative terminal — opposite to the motion of electrons. "
            "A current exists only while the path stays closed.",
        ),
        _sec(
            "Electric circuit",
            "concept",
            "An electric circuit is a closed path that allows electric current to flow. "
            "The cell supplies energy, wires carry charge, the switch opens or closes the path, "
            "and the bulb converts electrical energy into light. A loose connection anywhere "
            "is an open circuit: the current falls to zero and the bulb stays dark. "
            "The labelled series circuit in this lesson is that closed path drawn with standard symbols.",
        ),
        _sec(
            "Potential difference",
            "concept",
            "Potential difference between two points is the work done to move a unit charge from one point to the other. "
            "Its SI unit is the volt (V). A 1.5 V cell does 1.5 joules of work on each coulomb that leaves it. "
            "A voltmeter is connected in parallel across the component whose potential difference you need. "
            "Without a potential difference, charge has no reason to move around the loop.",
        ),
        _sec(
            "Resistance",
            "concept",
            "Resistance is the property of a conductor that opposes the flow of electric current. "
            "The SI unit is the ohm (Ω). A longer wire, a thinner wire, or a material with high "
            "resistivity all raise resistance. Current flows more easily through a thick wire than "
            "through a thin wire of the same material and length, because the larger area lowers R. "
            "In circuit symbols, a resistor is the zigzag on the series–parallel diagram.",
        ),
        _sec(
            "Ohm's law",
            "concept",
            "Ohm's law states that V = IR at constant temperature. "
            "V is potential difference, I is current, R is resistance. "
            "Double V across a metallic conductor at the same temperature and I doubles. "
            "Heating a filament changes R, so the law is stated at constant temperature. "
            "The next board work uses the law as a calculation, not as a sentence to reread.",
        ),
        _sec(
            "Series combination",
            "concept",
            "In a series combination, resistors are joined end to end so the same current flows through each. "
            "There is only one path, so equivalent resistance is the sum: R_s = R_1 + R_2 + R_3 + …. "
            "Two 4 Ω resistors in series behave as 8 Ω. If one filament in a series string breaks, "
            "the single path opens and every lamp goes dark — the cheap-fairy-light failure.",
        ),
        _sec(
            "Parallel combination",
            "concept",
            "In a parallel combination, resistors share the same potential difference. "
            "Each branch is its own path: 1/R_p = 1/R_1 + 1/R_2 + 1/R_3 + …. "
            "Household lamps, fans and sockets are wired this way so one switch does not "
            "darken the whole room. Adding a parallel branch lowers the equivalent resistance "
            "and draws a larger total current from the supply.",
        ),
        _sec(
            "Electric power and heating",
            "concept",
            "Electric power is the rate of consumption of electrical energy. "
            "P = VI = I²R = V²/R, and the SI unit is the watt. "
            "The heating effect of electric current is used in devices such as the electric iron, toaster, and fuse. "
            "A fuse is a short wire of low melting point placed in series; too large a current melts it and opens the path. "
            "The commercial unit of electrical energy is the kilowatt hour: 1 kWh = 3.6 × 10^6 J.",
        ),
        _sec(
            "Worked example",
            "worked_example",
            "A nichrome wire is joined to a 6.0 V cell. The ammeter in series reads 0.30 A. "
            "Find the resistance of the wire.\n"
            "Given: V = 6.0 V, I = 0.30 A. Temperature is constant.\n"
            "Ohm's law: V = IR, so R = V/I.\n"
            "R = 6.0 / 0.30 = 20 Ω.\n"
            "Check: I = V/R = 6.0 / 20 = 0.30 A — the ammeter reading matches. "
            "A 220 V motor that draws 5 A has power P = VI = 220 × 5 = 1100 W; that is a later use of the same three letters, not a substitute for this Ohm's law board work.",
        ),
        _sec(
            "Practice Questions",
            "practice_question",
            "Five items wait at the end of this lesson. Write each answer, then mark against "
            "the verified key. A miss opens the exact figure or paragraph, then one transfer item.",
        ),
        _sec("Exam Questions", "exam_question", _qa_block("exam")),
        _sec("HOTS Questions", "hots_question", _qa_block("hots")),
        _sec(
            "What you have learnt",
            "summary",
            "• Electric current is a flow of charge; its SI unit is the ampere.\n"
            "• An electric circuit must be a closed path.\n"
            "• Potential difference is measured in volts; resistance in ohms.\n"
            "• Ohm's law: V is proportional to I at constant temperature, V = IR.\n"
            "• Series: R_s = R_1 + R_2 + R_3. Parallel: 1/R_p = 1/R_1 + 1/R_2 + 1/R_3.\n"
            "• Electric power P = VI = I²R = V²/R. 1 kWh = 3.6 × 10^6 J.\n"
            "• A fuse in series uses the heating effect as a safety break.",
        ),
        _sec(
            "If the torch stays dark",
            "reflection",
            "Name the first symbol you would check on the series circuit — cell, switch, bulb, or wire — and say whether that fault would open the loop or only dim the glow.",
        ),
        _sec(
            "A labelled series circuit",
            "visual",
            "The cream diagram shows a cell, a closed switch, a bulb and an ammeter in one loop. "
            "Start at the long line of the cell (positive) and follow the teal arrows of conventional current "
            "around to the bulb and back. The second diagram compares two zigzags on one path (series) "
            "with two zigzags on two paths (parallel). Point to each symbol and name its job before you leave the page.",
            svg=circuit_primary_svg(),
        ),
        _sec(
            "Common misconceptions",
            "common_misconception",
            "Current is not used up in the bulb — the same current returns to the cell. "
            "A thicker wire has less resistance, not more. Home wiring is parallel, not a series string. "
            "A fuse protects only when it sits in series with the load.",
        ),
    ]


def visual_sections() -> list[dict[str, Any]]:
    """Diagram-first path: read the loop, then name the science in it."""
    return [
        _sec(
            "Follow the current around this loop",
            "visual",
            "Begin with the labelled series circuit, not with a definition. "
            "The long line of the cell is positive; the short line is negative. "
            "Teal arrows mark conventional current. Trace: cell → closed switch → bulb → ammeter → cell. "
            "If you can point to each symbol, you already hold the lesson. "
            "The second diagram splits the story: one path (series) versus two paths (parallel).",
            svg=circuit_primary_svg(),
        ),
        _sec(
            "Introduction",
            "introduction",
            "The labelled loop is a working torch drawn as symbols. Charge leaves the cell only because "
            "the switch is closed and the wires complete the loop. Keep that drawing in view. "
            "Every idea below is a name for something you can already see: the flow, the break, "
            "the zigzag, the two-path drawing, and the meters that make Ohm's law visible.",
        ),
        _sec(
            "Current in the loop",
            "concept",
            "The teal arrows are electric current: Electric current is the rate of flow of electric charge through a conductor. "
            "At the ammeter the same current that left the cell is still there — the bulb did not use it up. "
            "One ampere means one coulomb passing that ammeter each second. "
            "If the loop broke, the arrows would stop; current is not a substance stored in the wires.",
        ),
        _sec(
            "Open and closed paths",
            "concept",
            "An electric circuit is a closed path that allows electric current to flow. "
            "Look at the open-and-closed pair: the left panel lifts the switch, the path breaks, the bulb stays dark. "
            "The right panel lays the switch bar across the gap, the loop is complete, the filament can glow. "
            "A torch with a loose battery spring is the left panel in your hand.",
        ),
        _sec(
            "Two paths instead of one",
            "concept",
            "The right-hand resistor diagram is the household pattern. "
            "In a parallel combination, resistors share the same potential difference. "
            "Each zigzag has its own route back to the cell, so 1/R_p = 1/R_1 + 1/R_2 + 1/R_3 + …. "
            "Switch one branch off and the other branch still runs — unlike a series fairy-light string. "
            "Adding a branch lowers equivalent resistance and draws more total current.",
        ),
        _sec(
            "One path, several zigzags",
            "concept",
            "The left-hand resistor diagram is a single road. "
            "In a series combination, resistors are joined end to end so the same current flows through each. "
            "Equivalent resistance adds: R_s = R_1 + R_2 + R_3 + …. "
            "Two 4 Ω zigzags in that line behave as 8 Ω. Break one zigzag and the whole road closes.",
        ),
        _sec(
            "Energy given by the cell",
            "concept",
            "The cell's long and short lines are not decoration. "
            "Potential difference between two points is the work done to move a unit charge from one point to the other. "
            "A 1.5 V cell does 1.5 J of work on each coulomb that leaves the positive terminal. "
            "A voltmeter would sit across the bulb, in parallel with it, not in the main loop like the ammeter.",
        ),
        _sec(
            "The zigzag that resists",
            "concept",
            "Each zigzag is resistance. Resistance is the property of a conductor that opposes the flow of electric current. "
            "The SI unit is the ohm. Stretch the zigzag (longer wire) or squeeze it (thinner wire) and R rises. "
            "A thick copper wire is a short, wide zigzag: current flows more easily than through a thin wire "
            "of the same material and length.",
        ),
        _sec(
            "Reading Ohm's law from the meters",
            "concept",
            "If the cell is 3 V and the ammeter reads 0.50 A, Ohm's law states that V = IR at constant temperature, "
            "so R = 3.0 / 0.50 = 6.0 Ω. The meters are the law: potential difference across the filament, "
            "current through it, resistance of it. Heat the filament and R changes, which is why the law "
            "is quoted at constant temperature. Double V on the same cold resistor and I doubles.",
        ),
        _sec(
            "Why the bulb glows",
            "concept",
            "The filament is thin and has high resistance, so I²R heating lights it. "
            "Electric power is the rate of consumption of electrical energy: P = VI = I²R = V²/R. "
            "The heating effect of electric current is used in devices such as the electric iron, toaster, and fuse. "
            "The commercial unit of electrical energy is the kilowatt hour. 1 kWh = 3.6 × 10^6 J.",
        ),
        _sec(
            "Worked example",
            "worked_example",
            "How many 176 Ω resistors in parallel are needed to carry 5 A on a 220 V line?\n"
            "Step 1. The combination must have R = V/I = 220 / 5 = 44 Ω.\n"
            "Step 2. For n equal resistors in parallel, 1/R_p = n/176, so R_p = 176/n.\n"
            "Step 3. 176/n = 44 ⇒ n = 176/44 = 4.\n"
            "Four 176 Ω resistors in parallel share the 220 V and together pass 5 A. "
            "That is the two-path diagram with four branches instead of two.",
        ),
        _sec(
            "Point, then explain",
            "practice_question",
            "Point to the navy path. That is series: one road, the same current through each zigzag, "
            "R_s = R_1 + R_2. Navy means series, not decoration.\n"
            "Point to the teal branches. That is parallel: two roads, the same potential difference "
            "on each zigzag, 1/R_p = 1/R_1 + 1/R_2. Teal means parallel.\n"
            "Point to the ammeter on the series circuit. It measures electric current and must sit "
            "in the loop, not across the bulb. Now write one sentence that uses the colour you pointed to.",
        ),
        _sec("Exam Questions", "exam_question", _qa_block("exam")),
        _sec("HOTS Questions", "hots_question", _qa_block("hots")),
        _sec(
            "What you have learnt",
            "summary",
            "• The labelled loop is a closed circuit; an open switch stops current.\n"
            "• Electric current is the rate of flow of charge; the ammeter reads it.\n"
            "• Potential difference is work per unit charge; the cell provides it.\n"
            "• Resistance is the zigzag that opposes current; Ohm's law is V = IR.\n"
            "• Series is one path (resistances add). Parallel is two paths (voltages equal).\n"
            "• Power P = VI lights the bulb; 1 kWh = 3.6 × 10^6 J.\n"
            "• A fuse in series uses heating as a safety break.",
        ),
        _sec(
            "If the torch stays dark",
            "reflection",
            "On the open-and-closed diagram, point to the lifted switch. Say in one sentence why the left bulb is dark and the right bulb can glow.",
        ),
        _sec(
            "Common misconceptions",
            "common_misconception",
            "The ammeter on the return wire reads the same current as the leaving wire — charge is not used up. "
            "Thicker is easier, not harder. Parallel keeps other branches alive. "
            "A fuse drawn as a side branch (parallel) would not carry the fault current.",
        ),
    ]


def _diagram_package(primary: str, secondary: str) -> dict[str, Any]:
    return {
        "title": "Electricity",
        "caption": "Closed series circuit, then series versus parallel resistors.",
        "explanation": (
            "The loop diagram teaches current as a complete path. The resistor diagram "
            "teaches why series strings fail together and household branches do not."
        ),
        "practice_question": (
            "Point to the switch on the series circuit and say what happens to the bulb when it opens."
        ),
        "callouts": ["cell", "switch", "bulb", "ammeter", "series", "parallel"],
        "svg": primary,
        "secondary_svg": secondary,
    }


def _stamp_common(page: Mapping[str, Any], *, lens: str) -> dict[str, Any]:
    out = copy.deepcopy(dict(page))
    primary = circuit_primary_svg()
    secondary = circuit_secondary_svg()
    out["topic"] = GOLD_MASTER_TOPIC
    out["svg_diagram"] = primary
    out["flowchart_svg"] = primary
    out["concept_map_svg"] = secondary
    out["open_closed_svg"] = circuit_open_closed_svg()
    out["diagram_package"] = _diagram_package(primary, secondary)
    lce = dict(out.get("lce") or {})
    lce["gold_master"] = True
    lce["gold_master_id"] = GOLD_MASTER_ID
    lce["claim_board_hash"] = claim_board_hash()
    lce["textbook_theory"] = True
    lce["version_id"] = lens
    lce["composed_from_clg"] = True
    lce["not_a_clone"] = True
    out["lce"] = lce
    titles = {
        "standard": GOLD_MASTER_TOPIC,
        "visual": f"{GOLD_MASTER_TOPIC} — Visual",
        "ld": f"{GOLD_MASTER_TOPIC} — Dyslexia Smart",
        "ell": f"{GOLD_MASTER_TOPIC} — ELL",
    }
    out["title"] = titles.get(lens, GOLD_MASTER_TOPIC)
    out["gold_practice"] = gold_practice_pack()
    return out


def stamp_mainstream(page: Mapping[str, Any] | None = None) -> dict[str, Any]:
    out = _stamp_common(page or {}, lens="standard")
    out["big_idea"] = MAINSTREAM_BIG_IDEA
    out["sections"] = mainstream_sections()
    lce = dict(out.get("lce") or {})
    lce["canonical"] = True
    lce["gold_standard"] = True
    lce["pedagogy_sequence"] = "explanation_then_diagram"
    lce["concepts"] = [name for name, _ in ELECTRICITY_TERMS]
    out["lce"] = lce
    return out


def stamp_visual(page: Mapping[str, Any] | None = None, core: Mapping[str, Any] | None = None) -> dict[str, Any]:
    out = _stamp_common(page or {}, lens="visual")
    out["big_idea"] = VISUAL_BIG_IDEA
    out["sections"] = visual_sections()
    lce = dict(out.get("lce") or {})
    lce["gold_master_fork"] = True
    lce["pedagogy_sequence"] = "visual_first"
    lce["derived_from_canonical"] = True
    lce["presentation_only"] = True  # locked claims; sequence and representation may differ
    lce["master_lesson_inherited"] = True
    lce["learner_theory_only"] = True
    lce["concepts"] = list((core or {}).get("concepts") or [name for name, _ in ELECTRICITY_TERMS])
    out["lce"] = lce
    out["presentation"] = {"visual_first": True, "colour_coding": True, "icons": True}
    return out


def _card(title: str, body: str, *, retrieve: str = "") -> dict[str, Any]:
    text = body.strip()
    speech = text
    if retrieve:
        text = f"{text}\n{retrieve.strip()}"
    return _sec(title, "concept", text, speech=speech)


def dyslexia_sections() -> list[dict[str, Any]]:
    """One idea per card, same formulae and board words, extra retrieval. Not Grade 3."""
    cards = [
        _card(
            "Electric current",
            "Electric current is the rate of flow of electric charge through a conductor. "
            "If one coulomb of charge passes a point each second, the current is one ampere. "
            "In diagrams, arrows of conventional current leave the positive terminal of the cell "
            "and travel toward the negative terminal — opposite to the motion of electrons. "
            "A current exists only while the path stays closed. V = IR still uses this I.",
            retrieve="Say it back: Electric current is the rate of ______.",
        ),
        _card(
            "Electric circuit",
            "An electric circuit is a closed path that allows electric current to flow. "
            "The cell supplies energy, wires carry charge, the switch opens or closes the path, "
            "and the bulb converts electrical energy into light. A loose connection anywhere "
            "is an open circuit: the current falls to zero and the bulb stays dark.",
            retrieve="Say it back: A circuit must be a ______ path.",
        ),
        _card(
            "Potential difference",
            "Potential difference between two points is the work done to move a unit charge from one point to the other. "
            "Its SI unit is the volt (V). A 1.5 V cell does 1.5 joules of work on each coulomb that leaves it. "
            "A voltmeter is connected in parallel across the component whose potential difference you need. "
            "This is the V in V = IR.",
            retrieve="Say it back: Potential difference is work done on a ______ charge.",
        ),
        _card(
            "Resistance",
            "Resistance is the property of a conductor that opposes the flow of electric current. "
            "The SI unit is the ohm (Ω). A longer wire, a thinner wire, or a material with high "
            "resistivity all raise resistance. Current flows more easily through a thick wire than "
            "through a thin wire of the same material and length. This is the R in V = IR.",
            retrieve="Say it back: Resistance opposes ______.",
        ),
        _card(
            "Ohm's law",
            "Ohm's law states that V = IR at constant temperature. "
            "V is potential difference, I is current, R is resistance. "
            "Given V = 6.0 V and I = 0.30 A, R = V/I = 6.0 / 0.30 = 20 Ω. "
            "Heating a filament changes R, so the law is stated at constant temperature.",
            retrieve="Write: R = V/I. Find R when V = 6.0 V and I = 0.30 A.",
        ),
        _card(
            "Series combination",
            "In a series combination, resistors are joined end to end so the same current flows through each. "
            "There is only one path, so equivalent resistance is the sum: R_s = R_1 + R_2 + R_3 + …. "
            "Two 4 Ω resistors in series behave as 8 Ω. If one filament in a series string breaks, "
            "the single path opens and every lamp goes dark.",
            retrieve="Write R_s for 4 Ω and 4 Ω in series.",
        ),
        _card(
            "Parallel combination",
            "In a parallel combination, resistors share the same potential difference. "
            "Each branch is its own path: 1/R_p = 1/R_1 + 1/R_2 + 1/R_3 + …. "
            "Household lamps, fans and sockets are wired this way so one switch does not "
            "darken the whole room. Adding a parallel branch lowers the equivalent resistance.",
            retrieve="Name what stays the same on every parallel branch.",
        ),
        _card(
            "Electric power",
            "Electric power is the rate of consumption of electrical energy. "
            "P = VI = I²R = V²/R, and the SI unit is the watt. "
            "A 220 V motor that draws 5 A has power P = VI = 220 × 5 = 1100 W. "
            "The heating effect of electric current is used in devices such as the electric iron, toaster, and fuse. "
            "The commercial unit of electrical energy is the kilowatt hour: 1 kWh = 3.6 × 10^6 J.",
            retrieve="Write P = VI. Find P when V = 220 V and I = 5 A.",
        ),
    ]
    return [
        _sec(
            "Introduction",
            "introduction",
            "Same board words as Mainstream: current, potential difference, resistance, Ohm's law. "
            "One idea on each card. Listen to the same sentence the card shows. Then retrieve it.",
            speech=(
                "Same board words as Mainstream: current, potential difference, resistance, Ohm's law. "
                "One idea on each card. Listen to the same sentence the card shows. Then retrieve it."
            ),
        ),
        *cards,
        _sec(
            "Worked example",
            "worked_example",
            "A nichrome wire is joined to a 6.0 V cell. The ammeter in series reads 0.30 A. "
            "Find the resistance of the wire.\n"
            "Given: V = 6.0 V, I = 0.30 A. Temperature is constant.\n"
            "Ohm's law: V = IR, so R = V/I.\n"
            "R = 6.0 / 0.30 = 20 Ω.\n"
            "Check: I = V/R = 6.0 / 20 = 0.30 A.",
            speech=(
                "A nichrome wire is joined to a 6.0 V cell. The ammeter in series reads 0.30 A. "
                "Ohm's law: V = IR, so R = V/I. R = 6.0 / 0.30 = 20 ohms."
            ),
        ),
        _sec(
            "Practice Questions",
            "practice_question",
            "Five items wait at the end of this lesson. Answers stay hidden until you mark. "
            "A miss opens the exact figure or paragraph, then one transfer item.",
        ),
        _sec("Exam Questions", "exam_question", _qa_block("exam")),
        _sec("HOTS Questions", "hots_question", _qa_block("hots")),
        _sec(
            "What you have learnt",
            "summary",
            "• Electric current — ampere. Potential difference — volt. Resistance — ohm.\n"
            "• Ohm's law: V = IR at constant temperature.\n"
            "• Series: R_s = R_1 + R_2 + R_3. Parallel: 1/R_p = 1/R_1 + 1/R_2 + 1/R_3.\n"
            "• P = VI. 1 kWh = 3.6 × 10^6 J.",
        ),
    ]


def ell_sections() -> list[dict[str, Any]]:
    """Board terms stay English. Meaning frames and oral rehearsal first. Not baby words."""
    return [
        _sec(
            "Introduction",
            "introduction",
            "Say these English words aloud before you read: current. resistance. potential difference. "
            "Do not replace them with easier words. This lesson keeps the board English. "
            "After you can say each word, fill the meaning frame under it.",
        ),
        _sec(
            "Oral rehearsal",
            "concept",
            "Say: current. Say: resistance. Say: potential difference. "
            "Say the frame: Current is the rate of ______. "
            "Say the frame: Resistance is the property that ______. "
            "Say the frame: Potential difference is the work done to ______.",
        ),
        _sec(
            "Frame: current",
            "concept",
            "Keep the word current. Electric current is the rate of flow of electric charge through a conductor. "
            "If one coulomb of charge passes a point each second, the current is one ampere. "
            "Frame: Current is the rate of flow of electric charge through a conductor.",
        ),
        _sec(
            "Frame: electric circuit",
            "concept",
            "Keep the words electric circuit. "
            "An electric circuit is a closed path that allows electric current to flow. "
            "Open the path and the current falls to zero. "
            "Frame: An electric circuit is a closed path that allows electric current to flow.",
        ),
        _sec(
            "Frame: potential difference",
            "concept",
            "Keep the words potential difference. "
            "Potential difference between two points is the work done to move a unit charge from one point to the other. "
            "Its SI unit is the volt (V). This is V in V = IR. "
            "Frame: Potential difference is the work done to move a unit charge from one point to the other.",
        ),
        _sec(
            "Frame: resistance",
            "concept",
            "Keep the word resistance. "
            "Resistance is the property of a conductor that opposes the flow of electric current. "
            "The SI unit is the ohm (Ω). This is R in V = IR. "
            "Current flows more easily through a thick wire than through a thin wire of the same material and length. "
            "Frame: Resistance is the property of a conductor that opposes the flow of electric current.",
        ),
        _sec(
            "Frame: Ohm's law",
            "concept",
            "Keep Ohm's law in English. Ohm's law states that V = IR at constant temperature. "
            "Say: V equals I times R. "
            "A 6.0 V cell and 0.30 A give R = 6.0 / 0.30 = 20 Ω.",
        ),
        _sec(
            "Frame: series and parallel",
            "concept",
            "Keep series combination and parallel combination in English. "
            "In a series combination, resistors are joined end to end so the same current flows through each. "
            "R_s = R_1 + R_2 + R_3 + …. "
            "In a parallel combination, resistors share the same potential difference. "
            "1/R_p = 1/R_1 + 1/R_2 + 1/R_3 + ….",
        ),
        _sec(
            "Frame: power",
            "concept",
            "Keep electric power in English. "
            "Electric power is the rate of consumption of electrical energy. P = VI = I²R = V²/R. "
            "A 220 V motor at 5 A has P = 220 × 5 = 1100 W. "
            "The heating effect of electric current is used in devices such as the electric iron, toaster, and fuse. "
            "The commercial unit of electrical energy is the kilowatt hour. 1 kWh = 3.6 × 10^6 J.",
        ),
        _sec(
            "Worked example",
            "worked_example",
            "A nichrome wire is joined to a 6.0 V cell. The ammeter reads 0.30 A. "
            "Ohm's law states that V = IR, so R = V/I = 6.0 / 0.30 = 20 Ω.",
        ),
        _sec(
            "Practice Questions",
            "practice_question",
            "Five items wait at the end of this lesson. Answers stay hidden until you mark. "
            "A miss opens the exact figure or paragraph, then one transfer item.",
        ),
        _sec("Exam Questions", "exam_question", _qa_block("exam")),
        _sec("HOTS Questions", "hots_question", _qa_block("hots")),
        _sec(
            "What you have learnt",
            "summary",
            "• Keep current, resistance, and potential difference in English.\n"
            "• Ohm's law: V = IR.\n"
            "• Series adds resistance. Parallel shares potential difference.\n"
            "• P = VI. 1 kWh = 3.6 × 10^6 J.",
        ),
    ]


def gold_practice_pack() -> dict[str, Any]:
    """Five hidden-answer items, then one transfer. Keys are the locked claims."""
    series_svg = circuit_secondary_svg()
    loop_svg = circuit_primary_svg()
    return {
        "schema": "alora.gold_practice.v1",
        "title": "Electricity practice",
        "items": [
            {
                "id": "p1",
                "prompt": (
                    "A bird sits on a live wire and is not shocked. Why? Use potential difference."
                ),
                "key": (
                    "Both feet are at the same potential, so there is no potential difference "
                    "through the bird and no current."
                ),
                "key_tokens": ["potential difference", "same", "current"],
                "reveal": {
                    "kind": "paragraph",
                    "text": (
                        "Both of the bird's feet are on one wire, so they are at the same potential. "
                        "Potential difference between two points is the work done to move a unit charge "
                        "from one point to the other. With no potential difference across the bird, "
                        "no current flows through its body."
                    ),
                },
            },
            {
                "id": "p2",
                "prompt": "Why does a torch stay dark when its switch is open?",
                "key": (
                    "An open switch breaks the closed path. Electric current needs a complete "
                    "circuit. No closed path means no current."
                ),
                "key_tokens": ["closed", "path", "current"],
                "reveal": {
                    "kind": "figure",
                    "svg": circuit_open_closed_svg(),
                    "caption": "Open switch — dark. Closed switch — lit.",
                },
            },
            {
                "id": "p3",
                "prompt": "A 6.0 V cell drives 0.30 A through a wire. Find R using Ohm's law.",
                "key": "R = V/I = 6.0 / 0.30 = 20 Ω.",
                "key_tokens": ["20", "ohm", "v = ir"],
                "reveal": {
                    "kind": "paragraph",
                    "text": (
                        "Ohm's law states that V = IR at constant temperature. "
                        "R = V/I = 6.0 / 0.30 = 20 Ω."
                    ),
                },
            },
            {
                "id": "p4",
                "prompt": (
                    "Point to the navy path and the teal path. Which colour is series, "
                    "and which is parallel? Explain using current and potential difference."
                ),
                "key": (
                    "Navy is series: one path, the same current. Teal is parallel: two paths, "
                    "the same potential difference."
                ),
                "key_tokens": ["navy", "series", "teal", "parallel"],
                "reveal": {
                    "kind": "figure",
                    "svg": series_svg,
                    "caption": "Navy = series. Teal = parallel.",
                },
            },
            {
                "id": "p5",
                "prompt": (
                    "Will current flow more easily through a thick wire or a thin wire of the "
                    "same material and length? Give the reason."
                ),
                "key": (
                    "Through the thick wire. A larger cross-section area lowers resistance, "
                    "so I = V/R is larger."
                ),
                "key_tokens": ["thick", "resistance", "area"],
                "reveal": {
                    "kind": "paragraph",
                    "text": (
                        "Resistance is the property of a conductor that opposes the flow of electric current. "
                        "Resistance falls when the cross-section area rises. A thick wire of the same "
                        "material and length lets current pass more easily than a thin wire."
                    ),
                },
            },
        ],
        "transfer": {
            "id": "transfer",
            "prompt": (
                "A fuse must protect a heater. Should the fuse be in series with the heater "
                "or in parallel with it? What happens in the wrong arrangement?"
            ),
            "key": (
                "The fuse must be in series so the whole current passes through it. "
                "In parallel the current would bypass the fuse and the wiring could overheat."
            ),
            "key_tokens": ["series", "current", "parallel"],
            "reveal": {
                "kind": "paragraph",
                "text": (
                    "A fuse must be in series with the load. Only then does the whole current "
                    "pass through it, so it can melt and break the path. In parallel, most of "
                    "the current would bypass the fuse."
                ),
            },
        },
        "loop_svg": loop_svg,
    }


def mark_gold_answer(student: str, item: Mapping[str, Any] | None = None) -> bool:
    """Mark a hidden practice item against the verified key tokens."""
    blob = " ".join(str(student or "").lower().split())
    row = dict(item or {})
    tokens = [str(t).lower() for t in (row.get("key_tokens") or []) if str(t).strip()]
    if not tokens:
        key = str(row.get("key") or "").lower()
        tokens = [w for w in re.findall(r"[a-z0-9]+", key) if len(w) > 2][:8]
    if not blob or not tokens:
        return False
    hits = sum(1 for token in tokens if token in blob)
    need = max(1, (len(tokens) + 1) // 2)
    return hits >= need


def stamp_dyslexia(page: Mapping[str, Any] | None = None) -> dict[str, Any]:
    out = _stamp_common(page or {}, lens="ld")
    out["big_idea"] = (
        "One idea on each card. The words are the board words: current, potential difference, "
        "resistance, V = IR. Listen to the same sentence, then retrieve it."
    )
    out["sections"] = dyslexia_sections()
    out["title"] = f"{GOLD_MASTER_TOPIC} — Dyslexia Smart"
    lce = dict(out.get("lce") or {})
    lce["gold_master_fork"] = True
    lce["pedagogy_sequence"] = "one_idea_per_card"
    lce["audio_same_sentences"] = True
    lce["not_grade_three"] = True
    out["lce"] = lce
    return out


def stamp_ell(page: Mapping[str, Any] | None = None) -> dict[str, Any]:
    out = _stamp_common(page or {}, lens="ell")
    out["big_idea"] = (
        "Say current, resistance, and potential difference in English first. "
        "Then fill the meaning frames. Do not swap those words for easier words."
    )
    out["sections"] = ell_sections()
    out["title"] = f"{GOLD_MASTER_TOPIC} — ELL"
    lce = dict(out.get("lce") or {})
    lce["gold_master_fork"] = True
    lce["pedagogy_sequence"] = "oral_then_frame"
    lce["keep_board_english"] = True
    out["lce"] = lce
    return out


def _keep_wall(source: Mapping[str, Any] | None, dest: dict[str, Any]) -> dict[str, Any]:
    src = source if isinstance(source, dict) else {}
    if src.get("lesson_wall"):
        dest["lesson_wall"] = src["lesson_wall"]
    if src.get("teaching_bank"):
        dest["teaching_bank"] = src["teaching_bank"]
    return dest


def apply_electricity_gold_master(
    adaptations: dict[str, Any],
    intelligence: Mapping[str, Any] | None = None,
    core: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Replace student forks with the gold Electricity experience when the topic matches."""
    std = adaptations.get("standard") if isinstance(adaptations.get("standard"), dict) else {}
    if not applies(intelligence, std):
        return adaptations
    pack = gold_practice_pack()
    if isinstance(adaptations.get("standard"), dict):
        prev = adaptations["standard"]
        adaptations["standard"] = _keep_wall(prev, stamp_mainstream(prev))
    base = adaptations.get("standard") or {}
    if isinstance(adaptations.get("visual"), dict) or "visual" in adaptations:
        prev = adaptations.get("visual") if isinstance(adaptations.get("visual"), dict) else {}
        adaptations["visual"] = _keep_wall(prev or base, stamp_visual(base, core))
    if isinstance(adaptations.get("ld"), dict) or "ld" in adaptations:
        prev = adaptations.get("ld") if isinstance(adaptations.get("ld"), dict) else {}
        adaptations["ld"] = _keep_wall(prev or base, stamp_dyslexia(base))
    if isinstance(adaptations.get("ell"), dict) or "ell" in adaptations:
        prev = adaptations.get("ell") if isinstance(adaptations.get("ell"), dict) else {}
        adaptations["ell"] = _keep_wall(prev or base, stamp_ell(base))
    adaptations["_gold_practice"] = pack
    adaptations["_electricity_gold_master"] = {
        "id": GOLD_MASTER_ID,
        "claim_board_hash": claim_board_hash(),
        "forks": ["standard", "visual", "ld", "ell"],
    }
    return adaptations


def compose_from_upload(
    lesson_text: str = "",
    *,
    topic: str = "",
    filename: str = "",
) -> dict[str, Any] | None:
    """Compose the locked Electricity Gold Master from an upload, without an LLM.

    Returns None when the file is not the Electricity chapter.
    """
    probe = {
        "topic": topic or filename,
        "source_text": lesson_text,
        "source_filename": filename,
    }
    if not applies(probe):
        return None
    from engines.lesson_composition_engine.composer import compose_adaptations_from_clg

    clg = {
        "topic": GOLD_MASTER_TOPIC,
        "subject_key": "science",
        "source_text": lesson_text or "\n".join(LOCKED_CLAIMS),
        "source_filename": filename,
        "claim_texts": list(LOCKED_CLAIMS),
        "facts": [{"text": c} for c in LOCKED_CLAIMS],
        "core_concepts": [{"name": n, "explanation": d} for n, d in ELECTRICITY_TERMS],
        "vocabulary": [{"term": n, "definition": d} for n, d in ELECTRICITY_TERMS],
    }
    return compose_adaptations_from_clg(clg)
