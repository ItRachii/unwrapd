import sys
import os
import datetime

# Allow imports from the project root when running via `streamlit run app.py`
sys.path.insert(0, os.path.dirname(__file__))

from pathlib import Path
from dotenv import load_dotenv
import streamlit as st

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env", override=True)

from state.session_manager import SessionManager
from ui.input_form import render_input_form
from ui.rationale_panel import render_rationale_panel
from ui.metrics_panel import render_metrics_panel
from ui.gift_note_panel import render_gift_note_panel
from engine.rationale_generator import generate_rationale
from engine.variant_selector import select_variant
from engine.portrait_loader import load_portrait
from engine.gift_note_generator import generate_gift_note

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Unwrapd",
    page_icon="🎁",
    layout="wide",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
        /* Import Google Font */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }

        /* Hide sidebar toggle — sidebar is always visible for metrics */
        [data-testid="collapsedControl"] { display: none; }

        /* Centre and constrain content */
        .block-container {
            max-width: 720px !important;
            padding-top: 3rem !important;
            padding-bottom: 3rem !important;
            margin: 0 auto;
            background: #FFFFFF;
        }

        /* Subtle page background */
        .stApp {
            background: #F5F4FF;
        }

        /* Primary button */
        .stButton > button[kind="primary"] {
            background: #534AB7 !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            letter-spacing: 0.01em !important;
            transition: background 0.2s ease;
        }
        .stButton > button[kind="primary"]:hover {
            background: #3E359A !important;
        }

        /* Secondary button */
        .stButton > button:not([kind="primary"]) {
            border-radius: 8px !important;
            border: 1px solid #D1D5DB !important;
            font-weight: 500 !important;
            transition: border-color 0.2s ease, color 0.2s ease;
        }
        .stButton > button:not([kind="primary"]):hover {
            border-color: #534AB7 !important;
            color: #534AB7 !important;
        }

        /* Input / select chrome */
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea {
            border-radius: 8px !important;
            border: 1px solid #E5E7EB !important;
            font-size: 14px !important;
        }
        .stTextInput > div > div > input:focus,
        .stTextArea > div > div > textarea:focus {
            border-color: #534AB7 !important;
            box-shadow: 0 0 0 2px rgba(83,74,183,0.15) !important;
        }

        /* Force all form field labels to black */
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] label {
            color: #000000 !important;
        }

        /* Metric card */
        [data-testid="stMetric"] {
            background: #F9F8FF;
            border: 1px solid #E0DEF8;
            border-radius: 10px;
            padding: 12px 16px;
        }

        /* Footer */
        .thread-footer {
            text-align: center;
            font-size: 11px;
            color: #000000;
            margin-top: 48px;
            letter-spacing: 0.04em;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Session initialisation ────────────────────────────────────────────────────
session = SessionManager()

# ── App brand header ──────────────────────────────────────────────────────────
st.markdown(
    """
    <div style="margin-bottom:32px;">
        <span style="font-size:22px; font-weight:700; color:#534AB7; letter-spacing:-0.01em;">
            🎁 Unwrapd
        </span>
        <span style="font-size:13px; color:#000000; margin-left:10px;">
            Decision Rationale Writer
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Main routing logic ────────────────────────────────────────────────────────
rationale = session.get("rationale_output")

if rationale is None:
    # ── Show input form ───────────────────────────────────────────────────────
    ctx = render_input_form()

    if ctx is not None:
        # ── Portrait detection ────────────────────────────────────────────────
        # input_form stored the loaded portrait in _portrait_prefill
        portrait = st.session_state.pop("_portrait_prefill", None)
        if portrait is None:
            # fallback: try direct load (handles page reruns)
            portrait = load_portrait(ctx.name, ctx.relationship)

        portrait_loaded = bool(portrait and portrait.get("sessions"))
        session.set("portrait_loaded", portrait_loaded)
        session.set("portrait_data", portrait if portrait_loaded else None)

        # ── Phase 2+4: pick variant ───────────────────────────────────────────
        confidence_before = st.session_state.get("confidence_before", 3) or 3
        if portrait_loaded:
            variant = "portrait_conviction"
        else:
            variant = select_variant(confidence_before, ctx.life_context)

        session.set("variant_selected", variant)
        session.set("recipient_context", ctx)
        session.set("regeneration_count", 0)
        session.set("gift_note", None)  # reset gift note for new session

        with st.spinner("Writing your rationale..."):
            try:
                result, quality_result = generate_rationale(
                    ctx,
                    variant=variant,
                    portrait=portrait if portrait_loaded else None,
                )
                session.set("rationale_output", result)
                session.set("original_rationale", result)
                session.set("quality_score", quality_result.get("specificity_score"))
                session.set("quality_passed", quality_result.get("pass", True))
                session.set("quality_failure_reason", quality_result.get("failure_reason"))
                session.set("time_rationale_shown", datetime.datetime.now())
            except Exception as e:
                st.error(f"Something went wrong while generating your rationale: {e}")
                st.stop()
        st.rerun()

else:
    # ── Show rationale + feedback ─────────────────────────────────────────────
    if st.button("← Back", key="btn_back_to_form"):
        session.set("rationale_output", None)
        session.set("giver_feedback", None)
        st.rerun()

    ctx = session.get("recipient_context")
    variant = session.get("variant_selected", "conviction") or "conviction"
    quality_passed = session.get("quality_passed", True)
    quality_failure_reason = session.get("quality_failure_reason")
    portrait = session.get("portrait_data")

    render_rationale_panel(
        rationale, ctx,
        variant=variant,
        quality_passed=quality_passed,
        quality_failure_reason=quality_failure_reason,
        portrait=portrait,
    )

    # ── Gift note — generate once after acceptance ────────────────────────────
    if session.get("giver_feedback") == "accepted":
        gift_note = session.get("gift_note")

        if gift_note is None:
            with st.spinner("Writing your gift note..."):
                try:
                    gift_note = generate_gift_note(rationale, ctx)
                    session.set("gift_note", gift_note)
                    session.set("rationale_shared", True)
                except Exception as e:
                    st.warning(f"Could not generate gift note: {e}")
                    gift_note = None

        if gift_note:
            render_gift_note_panel(gift_note, ctx)

    # ── Back to Home ──────────────────────────────────────────────────────────
    if session.get("giver_feedback"):
        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns([1, 1, 1])
        with col2:
            if st.button("Start New Gifting Session", use_container_width=True):
                session.clear()
                st.rerun()

# ── Sidebar metrics panel (always visible) ────────────────────────────────────
render_metrics_panel()

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    '<div class="thread-footer">Unwrapd · Pre-discovery gifting confidence</div>',
    unsafe_allow_html=True,
)
