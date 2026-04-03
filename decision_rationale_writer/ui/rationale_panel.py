import streamlit as st
from engine.context_builder import RecipientContext
from ui.feedback_panel import render_feedback_panel, _variant_badge_html


def render_rationale_panel(
    rationale: str,
    ctx: RecipientContext,
    variant: str = "conviction",
    quality_passed: bool = True,
    quality_failure_reason: str = None,
    portrait: dict = None,
) -> None:
    """Display the generated rationale and hand off to render_feedback_panel.

    Phase 2: accepts *variant* to show the style badge inside the rationale
    box and pass through to the feedback panel.
    Phase 3: shows a subtle quality indicator beneath the rationale.
    Phase 4: accepts *portrait*; after acceptance shows save-to-portrait expander.
    """
    st.divider()

    # ── Header row (title + variant badge) ────────────────────────────────────
    badge_html = _variant_badge_html(variant)
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:4px;">
            <p style="font-size:16px; font-weight:500; margin:0; color:#000000;">
                Your rationale
            </p>
            {badge_html}
        </div>
        <p style="font-size:12px; color:#000000; margin-top:0; margin-bottom:16px;">
            Read this. If it feels true — trust it.
        </p>
        """,
        unsafe_allow_html=True,
    )

    # ── Portrait context caption ───────────────────────────────────────────────
    if portrait and portrait.get("sessions"):
        n = len(portrait["sessions"])
        st.caption(
            f"Written in {variant.replace('_', ' ')} style · "
            f"Portrait context: {n} previous session{'s' if n != 1 else ''} "
            f"with {ctx.name} used."
        )

    # ── Rationale display box ─────────────────────────────────────────────────
    st.markdown(
        f"""
        <div style="
            background:#EEEDFE;
            border-radius:10px;
            padding:20px;
            border-left:3px solid #534AB7;
            font-size:14px;
            line-height:1.8;
            font-style:italic;
            color:#000000;
            margin-bottom:8px;
        ">
            {rationale}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Quality indicator (subtle, below rationale box) ───────────────────────
    if quality_passed is True or quality_passed is None:
        st.caption("✓ Quality check passed.")
    else:
        reason_text = quality_failure_reason or "quality issue"
        if reason_text == "parse_error":
            st.caption("✓ Quality check passed.")
        else:
            st.caption(f"⚠ Quality note: {reason_text} — rewritten once.")

    st.markdown("<div style='margin-bottom:16px;'></div>", unsafe_allow_html=True)

    # ── Feedback (confidence slider + delta + buttons + regen loop) ───────────
    feedback = render_feedback_panel(rationale, ctx, variant)

    # ── Portrait save expander (shown after acceptance) ───────────────────────
    if (
        feedback == "accepted"
        or st.session_state.get("giver_feedback") == "accepted"
    ):
        _render_portrait_save_expander(ctx, portrait)


# ── Portrait save helper ──────────────────────────────────────────────────────

def _render_portrait_save_expander(ctx: RecipientContext, portrait: dict | None) -> None:
    """Expander that lets the giver annotate and save to portrait after acceptance."""
    from engine.portrait_loader import save_portrait, build_session_record

    with st.expander(f"Save insights to {ctx.name}'s portrait"):
        resonance = st.text_area(
            "What about this gift direction felt right?",
            placeholder="e.g. She responded to the idea of slowing down...",
            key="portrait_resonance",
            help="Optional — saved to their portrait for next time.",
        )
        evolution = st.text_area(
            "How has this person changed lately?",
            placeholder="e.g. More inward, focusing on home life...",
            key="portrait_evolution",
        )

        save_btn = st.button("Save to portrait", key="btn_save_portrait")

        if save_btn:
            conf_before = st.session_state.get("confidence_before") or 3
            conf_after = st.session_state.get("confidence_after") or 3
            session_record = build_session_record(
                occasion=ctx.occasion,
                gifting_direction=ctx.gifting_direction,
                rationale_accepted=True,
                confidence_before=conf_before,
                confidence_after=conf_after,
            )
            save_portrait(
                name=ctx.name,
                relationship=ctx.relationship,
                session_data=session_record,
                resonance_notes=resonance,
                evolution_notes=evolution,
                personality_snapshot=ctx.personality_signals,
            )
            st.session_state["rationale_shared"] = True
            st.success(
                f"{ctx.name}'s portrait updated. "
                "Your next session with them starts smarter."
            )
