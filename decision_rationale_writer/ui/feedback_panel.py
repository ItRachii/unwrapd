"""
Phase 2 feedback panel.

Replaces the inline feedback block that was in rationale_panel.py.
Handles: confidence-after slider, delta metric, three action buttons,
and the regeneration loop (up to 2 rewrites before showing a hard stop).

Returns one of: "accepted" / "tweaked" / "changed_direction" / None
"""

import streamlit as st
from engine.context_builder import RecipientContext
from engine.rationale_generator import generate_rationale

# Variant badge styles ─ (label, background, text colour, border)
_VARIANT_BADGES: dict[str, tuple[str, str, str, str]] = {
    "conviction":  ("conviction style",  "#EEF0FE", "#3B35A5", "#C5C2F5"),
    "emotional":   ("emotional style",   "#FEF3F2", "#C0392B", "#FBBCB8"),
    "reassurance": ("reassurance style", "#FFFBEA", "#92640E", "#F8D978"),
    "brief":       ("brief style",       "#F0FDF4", "#166534", "#BBF7D0"),
}


def _variant_badge_html(variant: str) -> str:
    label, bg, color, border = _VARIANT_BADGES.get(
        variant, ("conviction style", "#EEF0FE", "#3B35A5", "#C5C2F5")
    )
    return (
        f'<span style="'
        f"background:{bg}; color:{color}; border:1px solid {border}; "
        f"border-radius:20px; padding:2px 10px; font-size:11px; "
        f"font-weight:600; letter-spacing:0.03em; font-style:normal;"
        f'">{label}</span>'
    )


def render_feedback_panel(
    rationale: str,
    ctx: RecipientContext,
    variant: str,
) -> "str | None":
    """Render the confidence slider, delta metric, and three feedback buttons.

    Side effects:
    - May call generate_rationale and update st.session_state["rationale_output"]
    - May call st.rerun() after a successful regeneration
    - May clear session and call st.rerun() after "Change direction"

    Returns one of: "accepted" / "tweaked" / "changed_direction" / None
    """
    # ── Confidence slider (after) ─────────────────────────────────────────────
    st.markdown("**How confident do you feel now?**")
    confidence_after = st.slider(
        "",
        min_value=1,
        max_value=5,
        value=3,
        key="confidence_after",
        label_visibility="collapsed",
    )

    # ── Confidence delta metric ───────────────────────────────────────────────
    confidence_before = st.session_state.get("confidence_before", 3) or 3
    delta = confidence_after - confidence_before
    st.metric(
        "Confidence change",
        f"{confidence_after}/5",
        delta=f"{delta:+d} pts",
    )

    st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)

    # ── Variant caption ───────────────────────────────────────────────────────
    st.markdown(
        f"Written in {_variant_badges_inline(variant)} based on your confidence "
        "level and what you shared about their current life.",
        unsafe_allow_html=True,
    )

    st.markdown("<div style='margin-top:16px;'></div>", unsafe_allow_html=True)

    # ── Three-button feedback row ─────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)
    with col1:
        accepted = st.button(
            "Yes — this is right",
            type="primary",
            key="btn_accepted",
            use_container_width=True,
        )
    with col2:
        tweaked = st.button(
            "Tweak the wording",
            key="btn_tweaked",
            use_container_width=True,
        )
    with col3:
        changed = st.button(
            "Change direction",
            key="btn_changed",
            use_container_width=True,
        )

    # ── Handle accepted ───────────────────────────────────────────────────────
    if accepted:
        st.session_state["giver_feedback"] = "accepted"
        st.session_state["time_finalised"] = __import__("datetime").datetime.now()
        # Log the finalised session
        from state.session_manager import SessionManager
        SessionManager().log_session()
        st.success("Rationale saved. You know what you are looking for.")
        return "accepted"

    # ── Handle tweaked (regeneration loop) ───────────────────────────────────
    if tweaked:
        regen_count = st.session_state.get("regeneration_count", 0) or 0

        if regen_count >= 2:
            st.warning(
                "I have reworded this twice. "
                "If it still does not feel right, the direction itself may need to change."
            )
            if st.button("Change direction", key="btn_force_change"):
                _clear_and_restart()
            return "tweaked"

        # Increment count first so it's visible even if rerun happens
        st.session_state["regeneration_count"] = regen_count + 1
        st.session_state["giver_feedback"] = "tweaked"

        original = st.session_state.get("original_rationale") or rationale

        with st.spinner("Rewriting..."):
            try:
                new_rationale, _quality = generate_rationale(
                    ctx,
                    variant=variant,
                    original_rationale=original,
                )
                st.session_state["rationale_output"] = new_rationale
            except Exception as e:
                st.error(f"Something went wrong while rewriting: {e}")
                return None

        st.rerun()
        return "tweaked"  # unreachable after rerun, but satisfies type checker

    # ── Handle changed direction ──────────────────────────────────────────────
    if changed:
        st.session_state["giver_feedback"] = "changed_direction"
        st.session_state["time_finalised"] = __import__("datetime").datetime.now()
        # Log before clearing session state
        from state.session_manager import SessionManager
        SessionManager().log_session()
        _clear_and_restart()
        return "changed_direction"

    return None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _variant_badges_inline(variant: str) -> str:
    """Return a small inline HTML badge for the variant caption line."""
    label, bg, color, border = _VARIANT_BADGES.get(
        variant, ("conviction style", "#EEF0FE", "#3B35A5", "#C5C2F5")
    )
    return (
        f'<span style="'
        f"background:{bg}; color:{color}; border:1px solid {border}; "
        f"border-radius:12px; padding:1px 8px; font-size:11px; font-weight:600;"
        f'">{label}</span>'
    )


def _clear_and_restart() -> None:
    """Clear all relevant session keys and trigger a rerun."""
    for key in [
        "recipient_context",
        "rationale_output",
        "original_rationale",
        "giver_feedback",
        "variant_selected",
        "regeneration_count",
    ]:
        if key in ("variant_selected",):
            st.session_state[key] = "conviction"
        elif key in ("regeneration_count",):
            st.session_state[key] = 0
        else:
            st.session_state[key] = None

    for slider_key in ("confidence_before", "confidence_after"):
        if slider_key in st.session_state:
            del st.session_state[slider_key]

    st.rerun()
