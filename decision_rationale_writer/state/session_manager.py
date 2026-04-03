import json
import os
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

# Resolved from this file → data/sessions/ at project root
_SESSIONS_DIR = Path(__file__).resolve().parents[1] / "data" / "sessions"


class SessionManager:
    """Wrapper around st.session_state for Unwrapd app state management."""

    # Each tuple: (key, default_value).
    # NOTE: confidence_before / confidence_after excluded — owned by sliders.
    _KEYS: list[tuple[str, object]] = [
        ("recipient_context",    None),
        ("rationale_output",     None),
        ("original_rationale",   None),        # Phase 2: first-gen copy
        ("giver_feedback",       None),
        ("variant_selected",     "conviction"), # Phase 2: active style
        ("regeneration_count",   0),            # Phase 2: rewrite counter
        # ── Phase 3 ─────────────────────────────────────────────────────────
        ("quality_score",        None),         # specificity_score int
        ("quality_passed",       None),         # bool
        ("quality_failure_reason", None),       # str or None
        ("session_id",           None),         # uuid4 — set on first load
        ("time_rationale_shown", None),         # datetime
        ("time_finalised",       None),         # datetime
        ("rationale_shared",     False),
        # ── Phase 4 ─────────────────────────────────────────────────────────
        ("portrait_loaded",      False),         # bool — portrait found for recipient
        ("portrait_data",        None),          # dict — loaded portrait JSON
        ("gift_note",            None),          # str — generated gift note
        # ────────────────────────────────────────────────────────────────────
        ("time_start",           None),         # datetime.now() on init
    ]

    def __init__(self):
        self._initialise()

    def _initialise(self) -> None:
        """Initialise all required session keys if they don't exist."""
        for key, default in self._KEYS:
            if key not in st.session_state:
                if key == "time_start":
                    st.session_state[key] = datetime.now()
                elif key == "session_id":
                    st.session_state[key] = str(uuid.uuid4())
                else:
                    st.session_state[key] = default

    def set(self, key: str, value) -> None:
        st.session_state[key] = value

    def get(self, key: str, default=None):
        return st.session_state.get(key, default)

    def clear(self) -> None:
        """Reset all managed keys to their defaults.
        Also removes slider widget keys so Streamlit resets them to defaults.
        """
        for key, default in self._KEYS:
            if key == "time_start":
                st.session_state[key] = datetime.now()
            elif key == "session_id":
                st.session_state[key] = str(uuid.uuid4())
            elif key == "variant_selected":
                st.session_state[key] = "conviction"
            elif key == "regeneration_count":
                st.session_state[key] = 0
            elif key == "rationale_shared":
                st.session_state[key] = False
            elif key == "portrait_loaded":
                st.session_state[key] = False
            else:
                st.session_state[key] = None

        for slider_key in ("confidence_before", "confidence_after"):
            if slider_key in st.session_state:
                del st.session_state[slider_key]

    # ── Phase 3: session logging ──────────────────────────────────────────────

    def log_session(self) -> None:
        """Persist current session metrics to data/sessions/{session_id}.json."""
        session_id = st.session_state.get("session_id") or "unknown"
        ctx = st.session_state.get("recipient_context")

        # Calculate time-to-finalise
        time_start = st.session_state.get("time_start")
        time_finalised = st.session_state.get("time_finalised")
        ttf_seconds: int | None = None
        if time_start and time_finalised:
            ttf_seconds = int((time_finalised - time_start).total_seconds())

        payload = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "recipient_name": ctx.name if ctx else None,
            "relationship": ctx.relationship if ctx else None,
            "occasion": ctx.occasion if ctx else None,
            "variant_selected": st.session_state.get("variant_selected", "conviction"),
            "confidence_before": st.session_state.get("confidence_before"),
            "confidence_after": st.session_state.get("confidence_after"),
            "quality_score": st.session_state.get("quality_score"),
            "quality_passed": st.session_state.get("quality_passed"),
            "regeneration_count": st.session_state.get("regeneration_count", 0),
            "giver_feedback": st.session_state.get("giver_feedback"),
            "time_to_finalise_seconds": ttf_seconds,
            "rationale_shared": st.session_state.get("rationale_shared", False),
        }

        _SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        fpath = _SESSIONS_DIR / f"{session_id}.json"
        try:
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        except OSError:
            pass  # never crash the app over a log write failure
