"""
Gift note panel — Phase 4.

Renders the generated gift note in a warm, card-like display with
download and copy-to-clipboard actions.
"""

import streamlit as st
from engine.context_builder import RecipientContext


def render_gift_note_panel(gift_note: str, ctx: RecipientContext) -> None:
    """Display the gift note with download and clipboard actions."""

    st.divider()

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        """
        <p style="font-size:16px; font-weight:500; margin-bottom:2px; color:#000000;">
            Gift Note
        </p>
        <p style="font-size:12px; color:#000000; margin-top:0; margin-bottom:16px;">
            A version you can send, say, or write on a card.
        </p>
        """,
        unsafe_allow_html=True,
    )

    # ── Gift note styled card ─────────────────────────────────────────────────
    st.markdown(
        f"""
        <div style="
            background: #FFFFFF;
            border: 1px solid #9FE1CB;
            border-radius: 10px;
            padding: 20px 24px;
            font-size: 14px;
            line-height: 1.9;
            color: #000000;
            font-family: Georgia, 'Times New Roman', serif;
            margin-bottom: 20px;
            box-shadow: 0 1px 6px rgba(0,0,0,0.05);
        ">
            {gift_note}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Action row ────────────────────────────────────────────────────────────
    download_text = f"To {ctx.name} —\n\n{gift_note}\n\nWith love"
    file_name = f"thread_note_{ctx.name.lower().replace(' ', '_')}.txt"

    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "⬇ Download as text card",
            data=download_text,
            file_name=file_name,
            mime="text/plain",
            use_container_width=True,
            key="download_gift_note",
        )
    with col2:
        # Clipboard copy — reveal the note in a code block the user can copy
        if st.button(
            "📋 Copy to clipboard",
            use_container_width=True,
            key="copy_gift_note",
        ):
            st.code(gift_note, language=None)

    st.caption("Edit the note freely — it is yours, not ours.")
