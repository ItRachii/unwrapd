import streamlit as st
from engine.context_builder import RecipientContext
from engine.portrait_loader import load_portrait


def render_input_form() -> "RecipientContext | None":
    """Render the recipient input form. Returns a RecipientContext if valid and submitted."""

    st.markdown(
        """
        <p style="font-size:20px; font-weight:600; margin-bottom:8px; color:#000000;">
            1. Recipient Profile
        </p>
        <p style="font-size:13px; color:#000000; margin-top:0; margin-bottom:24px;">
            Tell me about them and I will write you a rationale for your direction.
        </p>
        """,
        unsafe_allow_html=True,
    )

    # ── Row 1: Name + Relationship ────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input(
            "Recipient name",
            placeholder="e.g. Priya",
            key="form_name",
        )
    with col2:
        relationship = st.selectbox(
            "Your relationship",
            options=["Close friend", "Partner", "Parent", "Sibling", "Colleague", "Other"],
            key="form_relationship",
        )

    # ── Portrait detection — show banner and pre-fill when portrait exists ────
    portrait = None
    personality_prefill = ""
    constraints_prefill = ""

    if name and name.strip() and relationship:
        portrait = load_portrait(name.strip(), relationship)
        if portrait and portrait.get("sessions"):
            n_sessions = len(portrait["sessions"])
            st.info(
                f"I have context from {n_sessions} previous gifting "
                f"session{'s' if n_sessions != 1 else ''} with {name.strip()}. "
                "Your form has been pre-filled.",
                icon="🪄",
            )
            # Pre-fill personality from saved snapshot
            if portrait.get("personality_snapshot"):
                personality_prefill = portrait["personality_snapshot"]
            # Pre-fill constraints with previous directions so giver avoids repeats
            prev_directions = [
                s.get("gifting_direction", "")
                for s in portrait["sessions"]
                if s.get("gifting_direction")
            ]
            if prev_directions:
                constraints_prefill = "Directions already explored: " + ", ".join(prev_directions)

    # Store portrait in session for use by app.py
    st.session_state["_portrait_prefill"] = portrait

    # ── Row 2: Occasion + Gift Direction ─────────────────────────────────────
    col3, col4 = st.columns(2)
    with col3:
        occasion = st.selectbox(
            "Occasion",
            options=[
                "Birthday",
                "Festival",
                "Anniversary",
                "New job or promotion",
                "Just because",
                "Other",
            ],
            key="form_occasion",
        )
    with col4:
        gifting_direction = st.text_input(
            "Your gift direction",
            placeholder="e.g. Something that helps her slow down and feel seen",
            key="form_gifting_direction",
        )

    # ── Row 3: Personality (pre-filled when portrait exists) ──────────────────
    personality_signals = st.text_area(
        "Describe them",
        height=100,
        value=personality_prefill,
        placeholder=(
            "Not what they do — who they are. "
            "The way you'd describe them to a stranger who is about to meet them."
        ),
        key="form_personality",
    )

    # ── Row 4: Life context ───────────────────────────────────────────────────
    life_context = st.text_area(
        "What is going on in their life right now",
        height=80,
        placeholder="Any recent events, transitions, emotional context...",
        key="form_life_context",
    )

    # ── Row 5: Constraints (pre-filled with previous directions) ─────────────
    constraints = st.text_input(
        "What the gift should NOT be",
        value=constraints_prefill,
        placeholder="e.g. Anything practical, candles, something they already have",
        key="form_constraints",
    )

    # ── Confidence slider (before) ────────────────────────────────────────────
    st.markdown("---")
    st.markdown(
        '<p style="font-weight:600; color:#000000; margin-bottom:4px;">'
        "Before I write your rationale — how confident do you feel about this direction right now?"
        "</p>",
        unsafe_allow_html=True,
    )
    confidence_before = st.slider(
        "",
        min_value=1,
        max_value=5,
        value=3,
        key="confidence_before",
        help="1 = not confident at all · 5 = very confident",
        label_visibility="collapsed",
    )

    st.markdown("<div style='margin-top:16px;'></div>", unsafe_allow_html=True)

    # ── Submit ─────────────────────────────────────────────────────────────────
    submitted = st.button(
        "Write my rationale →",
        use_container_width=True,
        type="primary",
        key="submit_form",
    )

    if not submitted:
        return None

    # ── Validation ─────────────────────────────────────────────────────────────
    required = {
        "Recipient name": name,
        "Your relationship": relationship,
        "Occasion": occasion,
        "Your gift direction": gifting_direction,
        "Describe them": personality_signals,
        "What is going on in their life right now": life_context,
    }
    if any(not v or not str(v).strip() for v in required.values()):
        st.warning("Please fill in all fields before generating your rationale.")
        return None

    return RecipientContext(
        name=name.strip(),
        relationship=relationship,
        occasion=occasion,
        personality_signals=personality_signals.strip(),
        life_context=life_context.strip(),
        gifting_direction=gifting_direction.strip(),
        constraints=constraints.strip(),
        confidence_before=confidence_before,
    )
