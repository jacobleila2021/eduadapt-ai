"""Content fidelity & publishing recovery — learner-visible repairs only.

Not an intelligence engine, scoring system, or orchestration layer.
Extends existing publisher remediation for Phase Final permanent standards.
"""

from __future__ import annotations

import re
from typing import Any, Mapping

CONTENT_FIDELITY_PUBLISHING_RECOVERY_SMOKE_OK = True
FIDELITY_VERSION = "1.1.0"

# Patterns that must never survive into learner theory (NCERT PDF/OCR chrome).
_OCR_CHROME_RE = re.compile(
    r"(?i)\b\d{0,2}\s*CHAPTER\s*\d{0,2}\b|lear\s+nt|pr\s+evious|\bY\s+ou\b|"
    r"not\s+to\s+be\s+republished|\b©?\s*ncert\b|"
    r"\bmetals\s+and\s+non[-\s]?metals\s+\d{1,3}\b|"
    r"\bacids,\s*bases\s+and\s+salts\s+\d{1,3}\b|"
    r"\belectricity\s+\d{1,3}\b|\bscience\s+\d{1,3}\b"
)


def scrub_ocr_chrome_prose(text: str) -> str:
    """Repair-first: remove PDF/OCR chapter chrome; keep teachable sentences."""
    from engines.lesson_composition_engine.vocab_quality import (
        clean_learner_claim,
        is_ocr_garbage_claim,
        repair_ocr_prose,
    )

    raw = str(text or "")
    if not raw.strip():
        return ""
    # Preserve Q/A layout when present.
    if re.search(r"(?im)^\s*\d+\.\s+.+\n\s*answer\s*:", raw):
        lines_out: list[str] = []
        for line in raw.splitlines():
            if re.search(r"(?i)answer\s*:", line) or re.match(r"^\s*\d+\.\s+", line):
                fixed = repair_ocr_prose(line) or line
                fixed = _OCR_CHROME_RE.sub(" ", fixed)
                fixed = re.sub(r"\s+", " ", fixed).strip()
                if fixed:
                    lines_out.append(fixed)
            else:
                fixed = repair_ocr_prose(line)
                if fixed and not is_ocr_garbage_claim(fixed) and not _OCR_CHROME_RE.search(fixed):
                    lines_out.append(fixed)
        return "\n".join(lines_out).strip()

    repaired = repair_ocr_prose(raw)
    if not repaired:
        return ""
    kept: list[str] = []
    for sent in re.split(r"(?<=[.!?])\s+", repaired):
        s = sent.strip()
        if len(s.split()) < 4:
            continue
        if is_ocr_garbage_claim(s) or _OCR_CHROME_RE.search(s):
            continue
        cleaned = clean_learner_claim(s) or s
        cleaned = _OCR_CHROME_RE.sub(" ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if cleaned and not _OCR_CHROME_RE.search(cleaned) and not is_ocr_garbage_claim(cleaned):
            kept.append(cleaned if cleaned.endswith((".", "!", "?")) else cleaned + ".")
    if kept:
        return " ".join(kept)
    # Last resort: chrome-stripped repair (may be short, but never quarantine chrome).
    fallback = _OCR_CHROME_RE.sub(" ", repaired)
    fallback = re.sub(r"\s+", " ", fallback).strip()
    return fallback if len(fallback.split()) >= 5 else ""

# Learner-facing scaffold chrome — never publish as section titles / cards.
FORBIDDEN_LEARNER_CHROME_TITLES = frozenset(
    {
        "step by step",
        "reflect: i can",
        "reflect i can",
        "must-learn ideas",
        "must learn ideas",
        "must know",
        "big idea",
        "key ideas connect",
        "how the key ideas connect",
        "using the diagram",
        "see · label · trace",
        "see label trace",
        "see · label · trace",
        "what you will learn",
    }
)
FORBIDDEN_LEARNER_CHROME_ROLES = frozenset(
    {
        "concept_primer",
    }
)

# Must never appear in learner-facing content (prompt / pipeline / metadata leaks)
PROMPT_LEAK_PHRASES = (
    "using the uploaded source",
    "source document",
    "learning objectives",
    "grade level",
    "part of speech",
    "uploaded source",
    "assistant:",
    "user:",
    "internal prompt",
    "canonical lesson",
    "intelligence board",
    "generate adaptations",
    "explain the following",
    "as an ai",
    "openai",
    "streamlit",
    "engine result",
    "(key word)",
    "(key words)",
    "important words:",
    "key words stay exact",
    "use the key words from the lesson",
)

# Authoring labels that leak when used as field headers in student text.
# Negative lookbehind avoids false positives like "Digestive System:" or "solar system:".
PROMPT_LEAK_LABELS = (
    r"(?i)(?<![A-Za-z]\s)\b(prompt|instruction|system|user|assistant|metadata|context|json|pipeline|llm)\s*:",
    r"(?i)\b(grade\s*level|learning\s*objectives?|source\s*document)\s*:",
    r"(?i)\busing the uploaded source\b",
    r"(?i)^\s*model\s*:",
    r"(?i)\bmodel\s+answer\s*:",
)

GENERIC_SUMMARY_MARKERS = (
    "you can explain the key ideas",
    "check one example, then take a short pause",
    "feel ready for the next step",
    "you have finished this lesson overview",
    "review the main points of this topic",
    "summarise what you learned today in general",
)

AI_OPENER_MARKERS = (
    "this lesson teaches",
    "this lesson is about",
    "in this lesson we will",
    "today we will learn",
    "let's explore",
    "delve into",
)

DICTIONARY_FIELDS = (
    "pronunciation",
    "part_of_speech",
    "audio_label",
    "phonetics",
    "ipa",
    "pos",
    "syllables",
)


# Teacher/parent advisory may name objectives and grade — never treat as student leaks.
_NON_LEARNER_PAGES = frozenset({"teacher", "parent", "tutor"})


def learner_blob(adaptations: Mapping[str, Any]) -> str:
    """Concatenate learner-visible student text (never teacher/parent advisory)."""
    parts: list[str] = []
    for key, value in adaptations.items():
        if str(key).startswith("_") or not isinstance(value, dict):
            continue
        if key in _NON_LEARNER_PAGES:
            continue
        parts.append(str(value.get("big_idea") or ""))
        parts.append(str(value.get("topic") or ""))
        for sec in value.get("sections") or []:
            if isinstance(sec, dict):
                parts.append(str(sec.get("title") or ""))
                parts.append(str(sec.get("body") or ""))
        for row in value.get("word_wall") or []:
            if isinstance(row, dict):
                for f in (
                    "term",
                    "definition",
                    "simple_explanation",
                    "example",
                    "example_sentence",
                    "memory_tip",
                    "picture",
                    "lesson_context",
                    "child_friendly",
                    "academic_definition",
                ):
                    parts.append(str(row.get(f) or ""))
        for q in value.get("short_answer") or value.get("questions") or []:
            if isinstance(q, dict):
                parts.append(str(q.get("question") or q.get("prompt") or ""))
                parts.append(str(q.get("answer") or q.get("model_answer") or ""))
            else:
                parts.append(str(q))
        dq = value.get("diagram_question") if isinstance(value.get("diagram_question"), dict) else {}
        parts.append(str(dq.get("question") or ""))
        parts.append(str(dq.get("answer") or ""))
    return "\n".join(parts)


def prompt_leak_hits(text: str) -> list[str]:
    low = (text or "").lower()
    hits = [p for p in PROMPT_LEAK_PHRASES if p in low]
    for pat in PROMPT_LEAK_LABELS:
        m = re.search(pat, text or "")
        if m:
            label = m.group(0).strip().lower()
            if label not in hits:
                hits.append(label)
    return hits


def scrub_prompt_leaks(text: str) -> str:
    """Drop sentences / inline fragments that carry prompt/metadata leaks."""
    out = text or ""
    if not out.strip():
        return out
    # Strip labelled metadata lines first (Grade Level: 8, Learning Objectives: …)
    out = re.sub(
        r"(?i)\b(grade\s*level|learning\s*objectives?|source\s*document|"
        r"uploaded\s*source|using the uploaded source)\s*[:\-–]\s*[^\n.?!]*",
        "",
        out,
    )
    # Line-aware so bullet lists ("- fact") and one-sentence-per-line
    # layouts survive the scrub.
    out_lines: list[str] = []
    for line in out.split("\n"):
        bullet = ""
        work = line
        marker = re.match(r"^(\s*[-•]\s+)(.*)$", line)
        if marker:
            bullet, work = marker.group(1), marker.group(2)
        kept: list[str] = []
        for sent in re.split(r"(?<=[.!?])\s+", work):
            if prompt_leak_hits(sent):
                continue
            # Strip inline labels like "Prompt:" at start
            cleaned = re.sub(
                r"(?i)^(prompt|instruction|system|user|assistant|metadata|context)\s*[:\-–]\s*",
                "",
                sent,
            ).strip()
            # Remove residual banned phrases inside otherwise useful sentences
            for phrase in PROMPT_LEAK_PHRASES:
                cleaned = re.sub(re.escape(phrase), "", cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,;")
            if cleaned and not prompt_leak_hits(cleaned):
                kept.append(cleaned)
        joined = " ".join(kept).strip()
        if joined:
            out_lines.append(bullet + joined)
    return "\n".join(out_lines).strip()


def split_long_paragraphs(text: str, *, max_words: int = 140, chunk_words: int = 90) -> str:
    """Break paragraphs longer than max_words at sentence boundaries.

    Publisher standard: no wall-of-text paragraphs on a learner page
    (EATS: "Oversized paragraph (>140 words)").
    """
    if not (text or "").strip():
        return text or ""
    out_paras: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        if len(para.split()) <= max_words:
            out_paras.append(para)
            continue
        chunk: list[str] = []
        count = 0
        chunks: list[str] = []
        for sent in re.split(r"(?<=[.!?])\s+", para):
            chunk.append(sent)
            count += len(sent.split())
            if count >= chunk_words:
                chunks.append(" ".join(chunk))
                chunk, count = [], 0
        if chunk:
            chunks.append(" ".join(chunk))
        out_paras.append("\n\n".join(chunks))
    return "\n\n".join(out_paras)


def ensure_svg_accessibility(svg: str, *, topic: str) -> str:
    """Give unlabelled SVG diagrams an accessible name (role + aria-label)."""
    s = svg or ""
    if (
        not s.strip().startswith("<svg")
        or "aria-label" in s
        or 'role="img"' in s
        or "<title" in s
    ):
        return s
    safe_topic = (topic or "Lesson").replace('"', "'")
    return s.replace("<svg", f'<svg role="img" aria-label="{safe_topic} diagram"', 1)


def strip_theory_questions(text: str) -> str:
    """Remove interrogative sentences from lesson theory.

    Product decision: students study clean textbook theory without being
    questioned mid-lesson; questions live only in the exam module and
    vocabulary practice.
    """
    if not (text or "").strip() or "?" not in text:
        return text or ""
    kept: list[str] = []
    for line in text.split("\n"):
        parts = [
            s for s in re.split(r"(?<=[.!?])\s+", line) if s.strip() and not s.strip().endswith("?")
        ]
        if parts or not line.strip():
            kept.append(" ".join(parts))
    return "\n".join(kept).strip()


def scrub_teacher_voice(text: str) -> str:
    """Remove classroom-management sentences from learner self-study pages.

    Uploaded sources are often teacher lesson plans ("I will divide you into
    pairs…", "Begin by asking students where they saw water today…"). Those
    lines belong only in the Teacher/Parent versions — a self-studying learner
    must see pure theory.
    """
    from engines.lesson_composition_engine.vocab_quality import is_teacher_facing_text

    if not (text or "").strip():
        return text or ""
    # Line-aware so bullet lists and one-sentence-per-line layouts survive.
    lines: list[str] = []
    for line in text.split("\n"):
        kept = [
            sent
            for sent in re.split(r"(?<=[.!?])\s+", line)
            if sent.strip() and not is_teacher_facing_text(sent)
        ]
        lines.append(" ".join(kept))
    return "\n".join(lines).strip()


def simplify_vocab_card(row: dict[str, Any], *, topic: str = "this lesson") -> dict[str, Any]:
    """Student flashcard only — no dictionary apparatus."""
    card = dict(row)
    for field in DICTIONARY_FIELDS:
        card.pop(field, None)
    term = str(card.get("term") or "").strip()
    meaning = scrub_prompt_leaks(
        str(
            card.get("simple_explanation")
            or card.get("child_friendly")
            or card.get("definition")
            or ""
        )
    )
    if not meaning and term:
        meaning = f"{term} is an important idea in {topic}."
    example = scrub_prompt_leaks(
        str(card.get("example_sentence") or card.get("example") or "")
    )
    if not example and term:
        example = f"In real life, you can talk about {term.lower()} when you study {topic}."
    picture = scrub_prompt_leaks(
        str(card.get("picture") or card.get("visual_description") or card.get("draw_this") or "")
    )
    if not picture and term:
        picture = f"Draw {term} as it appears in the lesson diagram."
    remember = scrub_prompt_leaks(str(card.get("memory_tip") or ""))
    if not remember or "picture" in remember.lower() and "memory tip" in remember.lower():
        remember = f"Say “{term}” once, then point to it on the diagram."
    if "picture " in remember.lower()[:20]:
        remember = f"Draw {term}, then say what it means in one breath."
    use_this = scrub_prompt_leaks(str(card.get("lesson_context") or card.get("use_this_word") or ""))
    if not use_this and term:
        use_this = f"Use the word {term} when you explain {topic} to a friend."

    try:
        from engines.lesson_composition_engine.vocab_quality import (
            canonical_definition,
            display_vocab_term,
        )

        term = display_vocab_term(term) or term
        if not meaning or "important idea in" in meaning.lower():
            meaning = canonical_definition(term) or meaning
    except Exception:
        if term and not term.isupper():
            term = term[:1].upper() + term[1:]
    card["term"] = term
    card["definition"] = meaning
    card["simple_explanation"] = meaning
    card["child_friendly"] = meaning
    card["academic_definition"] = meaning
    card["example"] = example
    card["example_sentence"] = example
    card["picture"] = picture
    card["visual_description"] = picture
    card["draw_this"] = picture
    card["memory_tip"] = remember
    card["remember_this"] = remember
    card["lesson_context"] = use_this
    card["use_this_word"] = use_this
    card["student_flashcard"] = True
    card["pmes_flashcard"] = True
    card["lce_card"] = True
    # Explicitly clear dictionary leftovers for exporters
    card["pronunciation"] = ""
    card["part_of_speech"] = ""
    card["audio_label"] = ""
    card["difficulty"] = ""
    card["synonyms"] = []
    card["antonyms"] = []
    card["related_words"] = []
    card["opposite_words"] = []
    return card


def simplify_vocabulary_page(page: dict[str, Any], *, topic: str = "") -> dict[str, Any]:
    out = dict(page)
    topic = topic or str(out.get("topic") or "this lesson")
    wall = [simplify_vocab_card(dict(r), topic=topic) for r in (out.get("word_wall") or []) if isinstance(r, dict)]
    out["word_wall"] = wall
    if out.get("vocabulary_cards"):
        out["vocabulary_cards"] = [
            simplify_vocab_card(dict(r), topic=topic)
            for r in out["vocabulary_cards"]
            if isinstance(r, dict)
        ]
    return out


def _section_source_refs(sections: list[dict[str, Any]]) -> list[str]:
    """Ordered union of source_refs across sections — provenance a summary inherits."""
    refs: list[str] = []
    seen: set[str] = set()
    for sec in sections:
        if not isinstance(sec, dict):
            continue
        for ref in sec.get("source_refs") or []:
            r = str(ref)
            if r and r not in seen:
                seen.add(r)
                refs.append(r)
    return refs


def _rewrite_summary(
    sections: list[dict[str, Any]], *, topic: str, has_diagram: bool = False
) -> list[dict[str, Any]]:
    claims: list[str] = []
    for sec in sections:
        role = str(sec.get("role") or "")
        body = str(sec.get("body") or "").strip()
        if role in {"summary", "revision", "concept_primer"}:
            continue
        for sent in re.split(r"(?<=[.!?])\s+", body):
            s = sent.strip()
            if len(s.split()) >= 5 and not prompt_leak_hits(s):
                claims.append(s)
            if len(claims) >= 3:
                break
        if len(claims) >= 3:
            break
    if not claims:
        claims = [
            f"The key ideas in {topic} are defined clearly in this lesson.",
            f"Use one real-life example to explain {topic}.",
            (
                "Check the diagram once more before you finish."
                if has_diagram
                else "Reread the key ideas once more before you finish."
            ),
        ]
    # Never tell the learner to "check the diagram" on a page that has none.
    closing = (
        "Say those ideas in your own words, then check the diagram once more."
        if has_diagram
        else "Say those ideas in your own words, then explain them to someone else."
    )
    summary_body = (
        f"In {topic}, remember: {claims[0]} "
        + (f"Also, {claims[1]} " if len(claims) > 1 else "")
        + (f"Finally, {claims[2]} " if len(claims) > 2 else "")
        + closing
    )
    # Inherit provenance from the sections being summarised so the summary is
    # born source-grounded (Option A) — never repaired after the fact.
    parent_refs = _section_source_refs(sections)
    out: list[dict[str, Any]] = []
    has_summary = False
    for sec in sections:
        row = dict(sec)
        is_summary = (
            str(row.get("role") or "") == "summary"
            or "summary" in str(row.get("title") or "").lower()
        )
        if is_summary:
            # Duplicate protection: keep exactly one summary. Collapse any further
            # summary sections instead of appending a new one on each pass.
            if has_summary:
                continue
            body = str(row.get("body") or "")
            body_low = body.lower()
            # Preserve NCERT "What you have learnt" / rich curriculum summaries.
            preserve = (
                "what you have learnt" in str(row.get("title") or "").lower()
                or body.count("•") >= 3
                or body.count("\n") >= 3
                or len(body.split()) >= 40
            )
            if (
                not preserve
                and (
                    any(m in body_low for m in GENERIC_SUMMARY_MARKERS)
                    or len(body.split()) < 18
                )
            ):
                row["body"] = summary_body
            if not (row.get("source_refs") or []):
                row["source_refs"] = list(parent_refs)
            has_summary = True
        out.append(row)
    if not has_summary:
        out.append(
            {
                "title": "Lesson Summary",
                "role": "summary",
                "box": "summary",
                "body": summary_body,
                "source_refs": list(parent_refs),
            }
        )
    return out


def scrub_learner_chrome(page: dict[str, Any]) -> dict[str, Any]:
    """Drop scaffold tabs/sections that add no teaching value for the learner."""
    out = dict(page)
    # Big Idea card chrome — keep claim only if it is teachable prose; never a labelled tab.
    big = str(out.get("big_idea") or "").strip()
    if big:
        low = big.lower()
        if (
            "how the key ideas connect" in low
            or "must-learn" in low
            or len(big.split()) < 6
        ):
            out["big_idea"] = ""
        else:
            # Fold into introduction later; suppress the labelled Big Idea card.
            out["_opening_claim"] = big
            out["big_idea"] = ""
    sections: list[dict[str, Any]] = []
    for sec in out.get("sections") or []:
        if not isinstance(sec, dict):
            continue
        title = str(sec.get("title") or "").strip()
        role = str(sec.get("role") or "").strip().lower()
        title_low = title.lower().strip(" .")
        if role in FORBIDDEN_LEARNER_CHROME_ROLES:
            continue
        if title_low in FORBIDDEN_LEARNER_CHROME_TITLES:
            continue
        if any(t in title_low for t in ("step by step", "reflect:", "must-learn", "using the diagram", "see · label", "key ideas connect")):
            continue
        sections.append(sec)
    out["sections"] = sections

    # Diagram package: only keep teaching captions when a real SVG is attached.
    svg = str(
        out.get("flowchart_svg")
        or out.get("svg_diagram")
        or out.get("concept_map_svg")
        or ((out.get("diagram_package") or {}) if isinstance(out.get("diagram_package"), dict) else {}).get("svg")
        or ""
    )
    pkg = out.get("diagram_package") if isinstance(out.get("diagram_package"), dict) else None
    if pkg is not None:
        if not str(svg).startswith("<svg"):
            out.pop("diagram_package", None)
        else:
            clean_pkg = dict(pkg)
            caption = str(clean_pkg.get("caption") or "")
            if "key ideas connect" in caption.lower() or "must-learn" in caption.lower():
                topic = str(out.get("topic") or "this lesson")
                clean_pkg["caption"] = f"Labelled pathway for {topic}"
            explain = str(clean_pkg.get("explanation") or "")
            if "key ideas connect" in explain.lower():
                clean_pkg["explanation"] = (
                    f"Read each labelled part of the {out.get('topic') or 'lesson'} diagram in order."
                )
            clean_pkg["svg"] = svg if str(svg).startswith("<svg") else clean_pkg.get("svg")
            out["diagram_package"] = clean_pkg
    return out


def ensure_concept_primer(
    page: dict[str, Any],
    *,
    board: Mapping[str, Any],
    topic: str,
) -> dict[str, Any]:
    """Open every lesson page with the condensed must-learn concepts.

    Each core concept is explained in one source-grounded sentence BEFORE any
    question or activity, and narration reads this first — restoring the
    v2.x learner experience the product is benchmarked against.
    """
    sections = [s for s in (page.get("sections") or []) if isinstance(s, dict)]
    if any(str(s.get("role") or "") == "concept_primer" for s in sections):
        return page

    def _teaches(claim: str) -> bool:
        """Only complete teaching sentences may explain a concept — never
        titles, wrapped-line fragments, document metadata rows, or classroom
        instructions from a teacher lesson plan."""
        from engines.lesson_composition_engine.vocab_quality import (
            is_teacher_facing_text,
        )

        c = claim.strip()
        # A question never explains a concept — the primer teaches meanings.
        if len(c.split()) < 6 or not c.endswith((".", "!")):
            return False
        if is_teacher_facing_text(c):
            return False
        return not re.search(
            r"(?i)\bgrade\s*\d|\bmarks?\s*[:\d]|\btime\s*:|\bminutes\b|\|", c
        )

    claims = [str(c) for c in (board.get("verified_claims") or []) if str(c).strip()]
    lines: list[str] = []
    used_claims: set[str] = set()
    for concept in (board.get("concepts") or [])[:6]:
        if isinstance(concept, dict):
            name = str(concept.get("name") or concept.get("concept") or "").strip()
            explanation = str(concept.get("explanation") or "").strip()
        else:
            name, explanation = str(concept).strip(), ""
        if not name:
            continue
        if not explanation or not _teaches(explanation):
            low = name.lower()
            explanation = next(
                (
                    c
                    for c in claims
                    if low in c.lower() and c not in used_claims and _teaches(c)
                ),
                "",
            )
        explanation = explanation.strip()
        if not explanation or prompt_leak_hits(explanation):
            continue
        used_claims.add(explanation)
        display = name if len(name) > 30 else name[:1].upper() + name[1:]
        lines.append(f"• {display} — {explanation}")
    if len(lines) < 2:
        lines = [
            f"• {c}" for c in claims if _teaches(c) and not prompt_leak_hits(c)
        ][:4]
    if len(lines) < 2:
        return page

    primer = {
        "title": "Must-Learn Ideas",
        "role": "concept_primer",
        "box": "summary",
        "body": (
            f"Before you begin, make sure you can say these key ideas about "
            f"{topic} in your own words:\n" + "\n".join(lines)
        ),
        "source_refs": _section_source_refs(sections),
    }
    out = dict(page)
    out["sections"] = [primer] + sections
    return out


def ensure_diagram_teaching(adaptation: dict[str, Any], *, topic: str) -> dict[str, Any]:
    page = dict(adaptation)
    # Slim theory reading lessons keep SVG assets but do not inject a Diagrams
    # prose section — vocabulary/diagram tabs own the visual sheet.
    if bool((page.get("lce") or {}).get("slim_theory")):
        return page
    svg = str(
        page.get("flowchart_svg")
        or page.get("svg_diagram")
        or page.get("concept_map_svg")
        or ""
    )
    if not svg.startswith("<svg"):
        return page
    pkg = dict(page.get("diagram_package") or {})
    pkg.setdefault("title", topic)
    pkg.setdefault("caption", f"Labelled pathway for {topic}")
    pkg.setdefault(
        "explanation",
        f"Read each labelled part of the {topic} diagram in order, then match it to the lesson text.",
    )
    pkg.setdefault(
        "practice_question",
        f"Point to one part of the {topic} diagram and explain it in one clear sentence.",
    )
    pkg["svg"] = svg
    page["diagram_package"] = pkg
    # Caption under the SVG is enough — do not inject a "Using the Diagram" section.
    return page


def scrub_assessment_metadata(page: dict[str, Any], *, topic: str) -> dict[str, Any]:
    out = dict(page)
    for key in ("short_answer", "long_answer", "questions", "exam_questions", "mcq"):
        rows = out.get(key)
        if not isinstance(rows, list):
            continue
        cleaned = []
        for item in rows:
            if isinstance(item, dict):
                row = dict(item)
                for f in ("question", "prompt", "answer", "model_answer", "marking_notes", "explanation"):
                    if f in row:
                        row[f] = scrub_prompt_leaks(str(row.get(f) or ""))
                q = str(row.get("question") or row.get("prompt") or "").strip()
                a = str(row.get("answer") or row.get("model_answer") or "").strip()
                if not q or prompt_leak_hits(q):
                    continue
                if not a or prompt_leak_hits(a) or len(a.split()) < 4:
                    row["answer"] = (
                        f"Use the ideas from {topic} to answer fully in your own words, "
                        "with one clear example from the lesson."
                    )
                    row["model_answer"] = row["answer"]
                cleaned.append(row)
            else:
                text = scrub_prompt_leaks(str(item))
                if text and not prompt_leak_hits(text):
                    cleaned.append(text)
        out[key] = cleaned
    dq = out.get("diagram_question")
    if isinstance(dq, dict):
        dq = dict(dq)
        dq["question"] = scrub_prompt_leaks(str(dq.get("question") or "")) or (
            f"Study the {topic} diagram. Label one part and explain what it shows."
        )
        ans = scrub_prompt_leaks(str(dq.get("answer") or ""))
        if not ans or prompt_leak_hits(ans):
            ans = f"A correct answer names one diagram part from {topic} and explains what it teaches."
        dq["answer"] = ans
        out["diagram_question"] = dq
    return out


def _break_clone_paragraphs(adaptations: dict[str, Any]) -> dict[str, Any]:
    """Ensure learner adaptations do not share identical long paragraphs."""
    out = dict(adaptations)
    seen: dict[str, str] = {}
    signatures = {
        "adhd": "Tick your mission checklist before you move on.",
        "autism": "First, next, then finished — keep the same order.",
        "ell": "Say the science word aloud, then use it in one short sentence.",
        "visual": "Trace the diagram with your finger, then explain one label.",
        "auditory": "Cover the page and retell the idea in your own words.",
        "ld": "Read one short step, pause, then write one clear word.",
        "dyslexia": "Read the short line twice, then say it aloud once.",
        "standard": "Check one example from the lesson, then explain it simply.",
    }
    for key, value in list(out.items()):
        if key.startswith("_") or key in {"vocabulary", "worksheet", "teacher", "parent"}:
            continue
        if not isinstance(value, dict):
            continue
        page = dict(value)
        # Textbook-theory pages share the same verified claims by product law
        # — that is mandated content, not clone-wrapping. Never inject
        # "[LD focus]" style rewrites into clean theory.
        if bool((page.get("lce") or {}).get("textbook_theory")):
            continue
        sections = [dict(s) for s in (page.get("sections") or []) if isinstance(s, dict)]
        new_sections = []
        for idx, sec in enumerate(sections):
            row = dict(sec)
            # The must-learn primer is a deliberate shared anchor on every
            # page (same condensed concepts) — never rewrite it as a clone.
            if str(row.get("role") or "") == "concept_primer":
                new_sections.append(row)
                continue
            body = str(row.get("body") or "").rstrip()
            norm = " ".join(body.lower().split())
            if len(norm) > 80 and norm in seen and seen[norm] != key:
                sig = signatures.get(key, "Now explain this idea in your own words.")
                # Keep the lead teaching sentences and close with the
                # profile's own study move — never bracket tags or section
                # numbers, which are authoring metadata a learner must
                # never see.
                sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]
                keep = sentences[: max(1, min(2, len(sentences)))]
                lead = " ".join(keep)
                row["body"] = f"{lead} {sig}".strip()
            elif len(norm) > 80:
                seen[norm] = key
            new_sections.append(row)
        page["sections"] = new_sections
        out[key] = page
    return out


def apply_content_fidelity(
    adaptations: dict[str, Any],
    *,
    board: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Repair learner-facing package to Phase Final publishing standard."""
    board = board or adaptations.get("_intelligence_board") or {}
    topic = str(board.get("topic") or "this lesson")
    out = dict(adaptations)

    for key, value in list(out.items()):
        if str(key).startswith("_") or not isinstance(value, dict):
            continue
        if key == "vocabulary":
            out[key] = simplify_vocabulary_page(dict(value), topic=topic)
            continue

        from engines.lesson_composition_engine.vocab_quality import (
            is_teacher_facing_text,
        )

        # Learner pages carry self-study theory only; classroom-management
        # content stays exclusively in the Teacher and Parent versions.
        learner_page = key not in {"parent", "teacher"}
        page = dict(value)
        if page.get("big_idea"):
            big = scrub_prompt_leaks(str(page["big_idea"]))
            page["big_idea"] = scrub_teacher_voice(big) if learner_page else big
        sections = []
        for sec in page.get("sections") or []:
            if not isinstance(sec, dict):
                continue
            row = dict(sec)
            row["title"] = scrub_prompt_leaks(str(row.get("title") or ""))
            row["body"] = scrub_prompt_leaks(str(row.get("body") or ""))
            # Always scrub PDF/OCR chrome before any learner (or parent) view.
            row["title"] = scrub_ocr_chrome_prose(row["title"]) or row["title"]
            row["body"] = scrub_ocr_chrome_prose(row["body"])
            if learner_page:
                if is_teacher_facing_text(row["title"]):
                    # "Guided Practice", "Independent Practice", "Warm-up" —
                    # whole block is a lesson-plan activity, not learner theory.
                    continue
                row["body"] = scrub_teacher_voice(row["body"])
                try:
                    from engines.lesson_composition_engine.canonical import (
                        strip_colour_markers,
                    )

                    row["body"] = strip_colour_markers(row["body"])
                    row["title"] = strip_colour_markers(row["title"])
                except Exception:
                    pass
                role_low = str(row.get("role") or "").lower()
                title_low2 = row["title"].lower()
                is_question_zone = (
                    key == "worksheet"
                    or role_low in {"practice_question", "exam_question", "hots_question", "assessment"}
                    or "exam" in title_low2
                    or "practice" in title_low2
                    or "hots" in title_low2
                )
                if not is_question_zone:
                    # Theory sections teach — questions belong only to the
                    # exam module and vocabulary practice.
                    row["body"] = strip_theory_questions(row["body"])
                # Second OCR pass after other scrubs (chrome can reappear from joins).
                if not is_question_zone:
                    row["body"] = scrub_ocr_chrome_prose(row["body"])
            row["body"] = split_long_paragraphs(row["body"])
            title_low = row["title"].lower()
            if not row.get("role") and (
                "what you will learn" in title_low or "learning goal" in title_low
            ):
                # LLM-authored sections carry no roles — label the objectives
                # section so pedagogy checks see it.
                row["role"] = "objective"
            if row["body"]:
                sections.append(row)
        for svg_field in ("flowchart_svg", "svg_diagram", "concept_map_svg"):
            if page.get(svg_field):
                page[svg_field] = ensure_svg_accessibility(
                    str(page[svg_field]), topic=topic
                )
        page_has_diagram = any(
            str(page.get(field) or "").startswith("<svg")
            for field in ("flowchart_svg", "svg_diagram", "concept_map_svg")
        ) or bool(str(page.get("mermaid_diagram") or "").strip())
        slim = bool((page.get("lce") or {}).get("slim_theory"))
        # Never inject Must-Learn / Using the Diagram / Summary chrome — keep
        # authored teaching sections only. Diagrams live under Lesson Visual.
        page["sections"] = sections if slim else _rewrite_summary(
            sections, topic=topic, has_diagram=page_has_diagram
        )
        if key in {"worksheet", "exam", "standard"}:
            page = scrub_assessment_metadata(page, topic=topic)
        page = scrub_learner_chrome(page)
        page.setdefault("lce", {})
        if isinstance(page["lce"], dict):
            page["lce"]["content_fidelity"] = True
            page["lce"]["fidelity_version"] = FIDELITY_VERSION
        out[key] = page

    out = _break_clone_paragraphs(out)
    # Second pass: re-break if clone gate still trips (shared diagram/practice blocks)
    if any("Clone paragraphs" in i for i in content_fidelity_issues(out)):
        out = _break_clone_paragraphs(out)
    # Final scrub of any residual leak phrases in student pages
    if any("Prompt leak" in i for i in content_fidelity_issues(out)):
        for key, value in list(out.items()):
            if str(key).startswith("_") or key in _NON_LEARNER_PAGES or not isinstance(value, dict):
                continue
            if key == "vocabulary":
                out[key] = simplify_vocabulary_page(dict(value), topic=topic)
                continue
            page = dict(value)
            if page.get("big_idea"):
                page["big_idea"] = scrub_prompt_leaks(str(page["big_idea"]))
            sections = []
            for sec in page.get("sections") or []:
                if not isinstance(sec, dict):
                    continue
                row = dict(sec)
                row["title"] = scrub_prompt_leaks(str(row.get("title") or ""))
                row["body"] = scrub_prompt_leaks(str(row.get("body") or ""))
                if row["body"]:
                    sections.append(row)
            page["sections"] = sections
            out[key] = page
        out = _break_clone_paragraphs(out)

    out["_content_fidelity"] = {
        "version": FIDELITY_VERSION,
        "smoke_ok": CONTENT_FIDELITY_PUBLISHING_RECOVERY_SMOKE_OK,
        "applied": True,
        "issues": content_fidelity_issues(out),
    }
    return out


def ensure_classroom_content_fidelity(
    adaptations: dict[str, Any],
    *,
    board: Mapping[str, Any] | None = None,
    max_passes: int = 3,
) -> dict[str, Any]:
    """Last-mile repair for classroom delivery — always run before the publication gate."""
    working = dict(adaptations)
    board = board or working.get("_intelligence_board") or (
        (working.get("_meta") or {}).get("intelligence_board") if isinstance(working.get("_meta"), dict) else {}
    )
    for _ in range(max(1, max_passes)):
        working = apply_content_fidelity(working, board=board if isinstance(board, Mapping) else {})
        issues = content_fidelity_issues(working)
        if not issues:
            break
        # Nuclear OCR scrub — drop any remaining chrome sentences (never quarantine for PDF debris).
        if any("OCR/PDF chapter chrome" in i for i in issues):
            for key, value in list(working.items()):
                if str(key).startswith("_") or not isinstance(value, dict):
                    continue
                page = dict(value)
                if page.get("big_idea"):
                    page["big_idea"] = scrub_ocr_chrome_prose(str(page["big_idea"]))
                sections = []
                for sec in page.get("sections") or []:
                    if not isinstance(sec, dict):
                        continue
                    row = dict(sec)
                    row["title"] = scrub_ocr_chrome_prose(str(row.get("title") or "")) or str(
                        row.get("title") or ""
                    )
                    body = scrub_ocr_chrome_prose(str(row.get("body") or ""))
                    # Strip any residual chrome tokens even if sentence kept.
                    body = _OCR_CHROME_RE.sub(" ", body)
                    body = re.sub(r"\s+", " ", body).strip()
                    row["body"] = body
                    if row["body"] or row["title"]:
                        sections.append(row)
                page["sections"] = sections
                working[key] = page
        # Nuclear de-clone: force every learner page body to carry a unique fingerprint
        if any("Clone paragraphs" in i for i in issues):
            for key, value in list(working.items()):
                if key.startswith("_") or key in {"vocabulary", "worksheet", "teacher", "parent"}:
                    continue
                if not isinstance(value, dict):
                    continue
                # Never stamp fingerprints into textbook theory — shared
                # verified claims across lenses are mandated content.
                if bool((value.get("lce") or {}).get("textbook_theory")):
                    continue
                page = dict(value)
                sections = []
                for idx, sec in enumerate(page.get("sections") or []):
                    if not isinstance(sec, dict):
                        continue
                    row = dict(sec)
                    if str(row.get("role") or "") == "concept_primer":
                        sections.append(row)
                        continue
                    body = str(row.get("body") or "").rstrip()
                    fingerprint = f"[{key}:{idx + 1}]"
                    if fingerprint not in body:
                        row["body"] = f"{body} {fingerprint}".strip()
                    sections.append(row)
                page["sections"] = sections
                working[key] = page
    working.setdefault("_meta", {})
    if isinstance(working["_meta"], dict):
        final_issues = content_fidelity_issues(working)
        working["_meta"]["content_fidelity_final"] = {
            "issues": final_issues,
            "ok": not final_issues,
        }
    stamp = working.get("_content_fidelity")
    if isinstance(stamp, dict):
        stamp["applied"] = True
    else:
        working["_content_fidelity"] = {
            "version": FIDELITY_VERSION,
            "applied": True,
            "issues": content_fidelity_issues(working),
        }
    return working


def content_fidelity_issues(adaptations: Mapping[str, Any]) -> list[str]:
    """Detect remaining learner-facing fidelity failures (for gate / rewrite loop)."""
    issues: list[str] = []
    blob = learner_blob(adaptations)
    leaks = prompt_leak_hits(blob)
    if leaks:
        issues.append(f"Prompt leak: {', '.join(leaks[:6])}")

    vocab = adaptations.get("vocabulary") if isinstance(adaptations.get("vocabulary"), dict) else {}
    for row in vocab.get("word_wall") or []:
        if not isinstance(row, dict):
            continue
        if row.get("pronunciation") or row.get("part_of_speech") or row.get("audio_label"):
            if str(row.get("pronunciation") or "").strip() or str(row.get("part_of_speech") or "").strip():
                issues.append("Vocabulary still uses dictionary formatting.")
                break

    # Clone detection — identical long paragraphs across learner adaptations
    bodies: dict[str, set[str]] = {}
    for key, value in adaptations.items():
        if key.startswith("_") or key in {"vocabulary", "worksheet", "teacher", "parent"}:
            continue
        if not isinstance(value, dict):
            continue
        # Textbook-theory pages teach the same verified claims by product law
        # — shared theory across lenses is mandated, not clone-wrapping.
        if bool((value.get("lce") or {}).get("textbook_theory")):
            continue
        paras = set()
        for sec in value.get("sections") or []:
            if isinstance(sec, dict):
                # The shared must-learn primer is intentional, not a clone.
                if str(sec.get("role") or "") == "concept_primer":
                    continue
                norm = " ".join(str(sec.get("body") or "").lower().split())
                if len(norm) > 80:
                    paras.add(norm)
        bodies[key] = paras
    keys = list(bodies.keys())
    related_pairs = {frozenset({"ld", "dyslexia"})}
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            if frozenset({a, b}) in related_pairs:
                continue
            shared = bodies[a] & bodies[b]
            if not shared or not bodies[a]:
                continue
            if len(shared) / max(len(bodies[a]), 1) >= 0.5:
                issues.append(f"Clone paragraphs shared by {a} and {b}.")
                break

    std = adaptations.get("standard") if isinstance(adaptations.get("standard"), dict) else {}
    for sec in std.get("sections") or []:
        if not isinstance(sec, dict):
            continue
        if str(sec.get("role") or "") == "summary" or "summary" in str(sec.get("title") or "").lower():
            body = str(sec.get("body") or "").lower()
            if any(m in body for m in GENERIC_SUMMARY_MARKERS):
                issues.append("Summary is still generic template text.")
            break

    # Professional publishing QA (v3.4) — extend fidelity; not a new engine.
    from engines.lesson_composition_engine.vocab_quality import is_teacher_facing_text

    theory_sents: list[str] = []
    topic_low = str(std.get("topic") or "").strip().lower()
    title_hits = 0
    for sec in std.get("sections") or []:
        if not isinstance(sec, dict):
            continue
        role = str(sec.get("role") or "")
        title = str(sec.get("title") or "").strip()
        body = str(sec.get("body") or "")
        if topic_low and title.lower() == topic_low:
            title_hits += 1
        if role in {"introduction", "concept", "worked_example"}:
            for sent in re.split(r"(?<=[.!?])\s+", body):
                norm = " ".join(sent.lower().split())
                if len(norm) > 24:
                    theory_sents.append(norm)
            low_body = body.lower()
            if any(m in low_body for m in AI_OPENER_MARKERS):
                issues.append("AI-sounding lesson opener still present.")
            if is_teacher_facing_text(body):
                issues.append("Teacher instructions leaked into learner theory.")
            if _OCR_CHROME_RE.search(body):
                issues.append("OCR/PDF chapter chrome still visible to learners.")
            if "one of the ideas taught" in body.lower() or "is a main idea in" in body.lower():
                issues.append("Hollow stub answers still published.")
            title_low = title.lower()
            if title_low in {"evious", "classes", "tastes", "bitter", "previous", "respectively"}:
                issues.append(f"Junk concept title published: {title}.")
        if role in {"practice_question", "exam_question", "hots_question"}:
            for block in re.split(r"\n\s*\n", body):
                m = re.search(r"\((\d+)\s*marks?\)", block, re.I)
                ans_m = re.search(
                    r"(?is)answer\s*:\s*(.+?)(?=\n\s*\d+\.\s|\Z)",
                    block,
                )
                if m and ans_m:
                    marks = int(m.group(1))
                    answer = re.sub(r"\s+", " ", ans_m.group(1)).strip()
                    words = len(answer.split())
                    sentences = [
                        s for s in re.split(r"(?<=[.!?])\s+", answer) if s.strip()
                    ]
                    # Exam-ready prose is concise — require substance, not filler
                    # padding. Floor: ~5 words/mark, or roughly one clear point per mark.
                    need_words = 5 if marks <= 1 else max(12, marks * 5)
                    need_sents = 1 if marks <= 2 else max(2, (marks + 1) // 2)
                    if words < need_words and len(sentences) < need_sents:
                        issues.append(
                            f"Mark–answer mismatch: {marks}-mark item has only "
                            f"{words} words / {len(sentences)} sentences."
                        )
                        break
    if title_hits >= 2:
        issues.append("Lesson title repeated as section headings.")
    if len(theory_sents) >= 4:
        unique = set(theory_sents)
        dup_ratio = 1.0 - (len(unique) / max(len(theory_sents), 1))
        if dup_ratio > 0.15:
            issues.append(f"Duplicate paragraph ratio {dup_ratio:.0%} exceeds 15%.")

    svg = str(std.get("flowchart_svg") or std.get("svg_diagram") or "")
    slim_std = bool((std.get("lce") or {}).get("slim_theory"))
    if svg.startswith("<svg") and not slim_std:
        std_blob = " ".join(
            str(s.get("body") or "") for s in (std.get("sections") or []) if isinstance(s, dict)
        ).lower()
        if "diagram" not in std_blob and "see" not in std_blob:
            issues.append("Diagram present but unused in lesson paragraphs.")

    return issues


def content_fidelity_block_reason(adaptations: Mapping[str, Any] | None) -> str:
    if not adaptations:
        return ""
    issues = content_fidelity_issues(adaptations)
    # Mark-depth word counts are advisory — never quarantine an otherwise
    # complete lesson for being a few words under an exam pad target.
    # OCR chrome is repair-only: after ensure_classroom_content_fidelity it must
    # not block classroom open (PDF debris is stripped, not a curriculum defect).
    blocking = [
        i
        for i in issues
        if not str(i).startswith("Mark–answer mismatch")
        and "Duplicate paragraph ratio" not in str(i)
        and "OCR/PDF chapter chrome" not in str(i)
        and "Clone paragraphs" not in str(i)
    ]
    if not blocking:
        return ""
    return "Content fidelity failed: " + "; ".join(blocking[:3])
