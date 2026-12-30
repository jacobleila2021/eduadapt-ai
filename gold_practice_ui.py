"""Interactive Gold Master practice — five hidden items, then one transfer."""

from __future__ import annotations

from typing import Any, Mapping

import streamlit as st

from engines.lesson_composition_engine.electricity_gold_master import mark_gold_answer


def _reveal_html(reveal: Mapping[str, Any] | None) -> str:
    row = dict(reveal or {})
    kind = str(row.get("kind") or "paragraph")
    if kind == "figure" and str(row.get("svg") or "").startswith("<svg"):
        caption = str(row.get("caption") or "")
        return str(row.get("svg") or "") + (
            f'<p style="color:#374151;font-size:0.95rem;margin-top:0.4rem;">{caption}</p>'
            if caption
            else ""
        )
    text = str(row.get("text") or "").strip()
    if not text:
        return ""
    safe = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )
    return (
        f'<div style="background:#FFF9EE;border:2px solid #0B3C5D;border-radius:12px;'
        f'padding:0.9rem 1rem;color:#111827;line-height:1.55;">{safe}</div>'
    )


def render_gold_practice(pack: Mapping[str, Any] | None, spec_id: str) -> None:
    """Five items, answers hidden, mark vs verified key, miss opens figure/paragraph, then transfer."""
    data = dict(pack or {})
    items = [row for row in (data.get("items") or []) if isinstance(row, dict)]
    transfer = data.get("transfer") if isinstance(data.get("transfer"), dict) else None
    if len(items) < 1:
        return

    prefix = f"gp_{spec_id}"
    st.markdown("#### Practice")
    st.caption(
        "Write an answer for each item. Answers stay hidden until you mark. "
        "A miss opens the exact figure or paragraph. Then one transfer item."
    )

    for index, item in enumerate(items, 1):
        item_id = str(item.get("id") or index)
        st.markdown(f"**{index}.** {item.get('prompt') or ''}")
        st.text_area(
            f"Answer {index}",
            key=f"{prefix}_{item_id}",
            height=90,
            label_visibility="collapsed",
            placeholder="Write your answer here.",
        )

    if st.button("Mark practice", type="primary", key=f"{prefix}_mark"):
        results: list[dict[str, Any]] = []
        for item in items:
            item_id = str(item.get("id") or "")
            student = str(st.session_state.get(f"{prefix}_{item_id}") or "")
            ok = mark_gold_answer(student, item)
            results.append({"id": item_id, "ok": ok, "item": item, "student": student})
        st.session_state[f"{prefix}_results"] = results

    results = st.session_state.get(f"{prefix}_results") or []
    if not results:
        return

    by_id = {str(row.get("id")): row for row in results if isinstance(row, dict)}
    for index, item in enumerate(items, 1):
        item_id = str(item.get("id") or index)
        row = by_id.get(item_id)
        if not row:
            continue
        if row.get("ok"):
            st.success(f"{index}. Marked correct against the verified key.")
            continue
        st.error(f"{index}. Not yet — open the exact figure or paragraph, then try again.")
        html = _reveal_html(item.get("reveal") if isinstance(item.get("reveal"), dict) else {})
        if html:
            st.markdown(html, unsafe_allow_html=True)
        key = str(item.get("key") or "").strip()
        if key:
            st.caption("Verified key")
            st.markdown(key)

    if not transfer:
        return
    if not all(bool(row.get("ok") is not None) for row in results):
        return

    st.markdown("#### Transfer")
    st.markdown(str(transfer.get("prompt") or ""))
    st.text_area(
        "Transfer answer",
        key=f"{prefix}_transfer",
        height=90,
        label_visibility="collapsed",
        placeholder="Write your transfer answer here.",
    )
    if st.button("Mark transfer", key=f"{prefix}_mark_transfer"):
        student = str(st.session_state.get(f"{prefix}_transfer") or "")
        st.session_state[f"{prefix}_transfer_ok"] = mark_gold_answer(student, transfer)

    if f"{prefix}_transfer_ok" not in st.session_state:
        return
    if st.session_state.get(f"{prefix}_transfer_ok"):
        st.success("Transfer marked correct against the verified key.")
        return
    st.error("Transfer not yet — open the exact figure or paragraph.")
    html = _reveal_html(transfer.get("reveal") if isinstance(transfer.get("reveal"), dict) else {})
    if html:
        st.markdown(html, unsafe_allow_html=True)
    key = str(transfer.get("key") or "").strip()
    if key:
        st.caption("Verified key")
        st.markdown(key)
