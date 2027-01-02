"""
Local analytics for lesson complexity, reading level, and objectives.
Uses text statistics so teachers get instant feedback before AI generation.
Prefers explicit Class/Grade labels from the filename or lesson text over
raw Flesch–Kincaid when a curriculum grade is stated (e.g. Class 8 PDF).
"""

from __future__ import annotations

import re
from pathlib import Path

import textstat

_SUBJECT_LABELS = {
    "science": "Science",
    "physics": "Physics",
    "chemistry": "Chemistry",
    "biology": "Biology",
    "mathematics": "Mathematics",
    "english": "English",
    "history": "History",
    "geography": "Geography",
    "civics": "Civics",
    "social_science": "Social Science",
    "computer_science": "Computer Science",
    "general": "General",
}

# Explicit curriculum labels beat readability estimates for Indian board PDFs.
_GRADE_PATTERNS = (
    # "Grade 6", "Class VI", and lesson-plan style "Grade Level: 6"
    r"(?i)\b(?:class|grade|std\.?|standard)\s*(?:level)?\s*[-–:]?\s*([0-9]{1,2})\b",
    r"(?i)\b(?:class|grade|std\.?|standard)\s*(?:level)?\s*[-–:]?\s*([IVXLC]{1,6})\b",
    r"(?i)\b(?:year|yr\.?)\s*([0-9]{1,2})\b",
)

_ROMAN = {
    "i": 1,
    "ii": 2,
    "iii": 3,
    "iv": 4,
    "v": 5,
    "vi": 6,
    "vii": 7,
    "viii": 8,
    "ix": 9,
    "x": 10,
    "xi": 11,
    "xii": 12,
}


def _roman_or_int(token: str) -> int | None:
    raw = (token or "").strip().lower()
    if not raw:
        return None
    if raw.isdigit():
        n = int(raw)
        return n if 1 <= n <= 12 else None
    return _ROMAN.get(raw)


def detect_stated_grade(*sources: str) -> int | None:
    """Return Class/Grade 1–12 when the upload name or lesson text states it."""
    for source in sources:
        text = (source or "").replace("_", " ").replace("-", " ")
        if not text.strip():
            continue
        # Prefer filename-style hits in the first 400 chars + full name separately
        for pattern in _GRADE_PATTERNS:
            for match in re.finditer(pattern, text):
                grade = _roman_or_int(match.group(1))
                if grade is not None:
                    return grade
    return None


def count_learning_objectives(text: str) -> int:
    """
    Estimate how many learning objectives appear in the lesson.

    Looks for numbered objectives, bullet lists with action verbs,
    and common section headings teachers use.

    Args:
        text: Full lesson text.

    Returns:
        Estimated count of learning objectives (minimum 1 if lesson exists).
    """
    if not text.strip():
        return 0

    patterns = [
        r"(?im)^\s*(?:objective|learning goal|learning outcome|swbat|students will)\b",
        r"(?im)^\s*\d+[\.\)]\s*(?:students will|learners will|i can|we will)\b",
        r"(?im)^\s*[-•*]\s*(?:students will|learners will|understand|explain|analyze|describe)\b",
    ]

    matches = set()
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            matches.add(match.start())

    # Fallback: count sentences with strong instructional verbs
    if not matches:
        verb_pattern = (
            r"\b(explain|describe|identify|compare|analyze|evaluate|"
            r"create|demonstrate|apply|summarize|predict)\b"
        )
        sentences = re.split(r"[.!?]+", text)
        verb_hits = sum(1 for s in sentences if re.search(verb_pattern, s, re.I))
        return max(1, min(verb_hits, 8))

    return max(1, len(matches))


def compute_lesson_complexity_score(text: str) -> int:
    """
    Calculate a 0–100 complexity score using readability and structure.

    Higher scores mean more challenging lessons for typical Grades 3–11.
    Never raises — missing NLTK/cmudict must not block lesson open.
    """
    if not text.strip():
        return 0

    words_list = text.split()
    words = max(len(words_list), 1)
    sentences = max(text.count(".") + text.count("!") + text.count("?"), 1)
    try:
        words = max(textstat.lexicon_count(text, removepunct=True), 1)
        sentences = max(textstat.sentence_count(text), 1)
        syllables = textstat.syllable_count(text)
        fk = textstat.flesch_kincaid_grade(text)
    except Exception:
        syllables = sum(max(1, len(re.findall(r"[aeiouy]+", w, flags=re.I))) for w in words_list)
        fk = words / sentences

    avg_word_length = sum(len(w) for w in words_list) / max(words, 1)
    avg_sentence_length = words / sentences
    syllables_per_word = syllables / max(words, 1)

    raw = (
        min(avg_word_length / 8, 1.0) * 30
        + min(avg_sentence_length / 25, 1.0) * 35
        + min(syllables_per_word / 2, 1.0) * 20
        + min(float(fk) / 12, 1.0) * 15
    )

    return int(round(min(100, max(0, raw))))


def estimate_reading_level(text: str, *, source_name: str = "") -> str:
    """
    Return a teacher-friendly reading level label.

    Prefer an explicit Class/Grade from the filename or lesson text
    (e.g. "Exploring Science Class 8.pdf" → Grade 8). Fall back to
    Flesch–Kincaid only when no curriculum grade is stated.

    Args:
        text: Full lesson text.
        source_name: Original upload filename when available.

    Returns:
        String like "Grade 6" or "College level".
    """
    if not text.strip() and not (source_name or "").strip():
        return "N/A"

    stated = detect_stated_grade(source_name or "", text[:4000] if text else "")
    if stated is not None:
        return f"Grade {stated}"

    if not text.strip():
        return "N/A"

    try:
        grade = textstat.flesch_kincaid_grade(text)
    except Exception:
        words = max(len(text.split()), 1)
        sentences = max(text.count(".") + text.count("!") + text.count("?"), 1)
        grade = words / sentences
    grade_rounded = max(1, round(grade))

    if grade_rounded <= 12:
        return f"Grade {grade_rounded}"
    return "College level"


def humanize_subject(subject_key: str) -> str:
    key = str(subject_key or "").strip().lower()
    if not key:
        return "—"
    return _SUBJECT_LABELS.get(key, key.replace("_", " ").title())


_GENERIC_LESSON_NAME = re.compile(
    r"^(sample|demo|test|untitled|document|copy|placeholder|example)"
    r"(\s+(lesson|file|doc|document))?$",
    re.I,
)
_SMALL_TITLE_WORDS = frozenset({"of", "and", "the", "a", "an", "to", "for", "in", "on", "or"})


def title_case_lesson_name(name: str) -> str:
    """Publisher-style lesson title — never a lowercase filename stem."""
    words = re.sub(r"\s+", " ", str(name or "")).strip(" .,:-").split()
    if not words:
        return "Lesson"
    out: list[str] = []
    for i, word in enumerate(words):
        low = word.lower()
        if i > 0 and low in _SMALL_TITLE_WORDS:
            out.append(low)
        elif word.isupper() and 2 <= len(word) <= 5:
            out.append(word)
        else:
            out.append(word[:1].upper() + word[1:].lower())
    return " ".join(out)


def is_generic_lesson_name(name: str) -> bool:
    raw = re.sub(r"\s+", " ", str(name or "")).strip(" .,:-")
    return (not raw) or bool(_GENERIC_LESSON_NAME.match(raw)) or raw.lower() in {"lesson"}


def lesson_name_from_source(source_name: str) -> str:
    raw = str(source_name or "").strip()
    match = re.search(
        r"([^\s/\\]+?\.(?:pdf|docx|pptx|txt|md|html|htm))\b", raw, flags=re.I
    )
    if match:
        raw = match.group(1)
    stem = Path(raw).stem.replace("_", " ").replace("-", " ")
    stem = re.sub(
        r"\b(ncert|cbse|class|grade|chapter|pdf|docx|pptx|sample|demo)\s*\d*\b",
        " ",
        stem,
        flags=re.I,
    )
    stem = re.sub(r"\s+", " ", stem).strip(" .,:-")
    if is_generic_lesson_name(stem):
        return "Lesson"
    return title_case_lesson_name(stem)


def enrich_lesson_identity(
    analytics: dict,
    *,
    topic: str = "",
    subject: str = "",
    filename: str = "",
) -> dict:
    """Fill landing Subject / Lesson / Grade from Gold Master + upload."""
    out = dict(analytics or {})
    name = str(topic or "").strip()
    if is_generic_lesson_name(name):
        name = lesson_name_from_source(filename)
    if is_generic_lesson_name(name):
        name = str(out.get("lesson_name") or "").strip()
    out["lesson_name"] = title_case_lesson_name(name) if name and not is_generic_lesson_name(name) else (
        title_case_lesson_name(str(out.get("lesson_name") or ""))
        if out.get("lesson_name") and not is_generic_lesson_name(str(out.get("lesson_name")))
        else "Lesson"
    )
    out["subject"] = humanize_subject(subject) if subject else (out.get("subject") or "—")
    out["grade"] = str(out.get("reading_level") or "—")
    return out


def build_analytics_report(text: str, *, source_name: str = "") -> dict:
    """
    Bundle lesson identity for the landing page.

    Args:
        text: Extracted lesson text.
        source_name: Upload filename used to resolve Class/Grade labels.

    Returns:
        Dict with subject, lesson_name, grade (complexity is not shown).
    """
    stated = detect_stated_grade(source_name or "", (text or "")[:4000])
    grade_label = estimate_reading_level(text, source_name=source_name)
    return {
        "complexity_score": compute_lesson_complexity_score(text),
        "reading_level": grade_label,
        "objective_count": count_learning_objectives(text),
        "grade_source": "document_label" if stated is not None else "readability",
        "stated_grade": stated,
        "subject": "—",
        "lesson_name": lesson_name_from_source(source_name),
        "grade": grade_label if grade_label != "N/A" else "—",
    }
