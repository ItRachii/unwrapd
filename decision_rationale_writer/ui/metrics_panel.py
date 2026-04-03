"""
Metrics sidebar panel — Phase 3.

Reads all JSON files from data/sessions/, computes the six NSM/L1/L2/guardrail
metrics, and renders them in st.sidebar.
"""

import json
import os
import statistics
from pathlib import Path

import streamlit as st

# Path is resolved relative to this file's location so it works regardless of cwd
_SESSIONS_DIR = Path(__file__).resolve().parents[1] / "data" / "sessions"

# ── Metric targets ────────────────────────────────────────────────────────────
_TARGET_RCR = 72   # %
_TARGET_RAR = 78   # %
_TARGET_PRCL = 0.7  # pts
_TARGET_TTF = 4    # min
_GUARDRAIL_RRR = 15  # %  — red if exceeded
_GUARDRAIL_PSAR = 8  # %  — red if exceeded


def _load_sessions() -> list[dict]:
    """Load and return all valid session JSON files."""
    sessions = []
    if not _SESSIONS_DIR.exists():
        return sessions
    for fpath in _SESSIONS_DIR.glob("*.json"):
        try:
            with open(fpath, encoding="utf-8") as f:
                sessions.append(json.load(f))
        except (json.JSONDecodeError, OSError):
            continue
    return sessions


def render_metrics_panel() -> None:
    """Render the metrics sidebar. Always visible; collapses gracefully when empty."""
    with st.sidebar:
        st.markdown(
            """
            <div style="padding:8px 0 4px;">
                <span style="font-size:15px; font-weight:700; color:#534AB7;">
                    📊 Session Metrics
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        sessions = _load_sessions()
        total = len(sessions)

        if total < 5:
            st.info(
                "Collecting data — metrics will populate after 5 sessions.",
                icon="⏳",
            )
            st.caption(f"{total} session{'s' if total != 1 else ''} recorded so far.")
            return

        # Sessions with feedback set
        finalised = [s for s in sessions if s.get("giver_feedback") in ("accepted", "changed_direction")]
        total_finalised = len(finalised) or 1  # avoid div/0

        # ── 1. Rationale-to-conviction rate (NSM) ────────────────────────────
        rcr_sessions = [
            s for s in finalised
            if s.get("giver_feedback") == "accepted"
            and (s.get("confidence_after") or 0) >= 4
        ]
        rcr = len(rcr_sessions) / total_finalised * 100
        rcr_delta = rcr - _TARGET_RCR
        st.metric(
            "Rationale-to-conviction rate",
            f"{rcr:.0f}%",
            delta=f"{rcr_delta:+.0f}% vs {_TARGET_RCR}% target",
            delta_color="normal",
        )

        # ── 2. Rationale acceptance rate (L1) ────────────────────────────────
        accepted_sessions = [s for s in finalised if s.get("giver_feedback") == "accepted"]
        rar = len(accepted_sessions) / total_finalised * 100
        rar_delta = rar - _TARGET_RAR
        st.metric(
            "Acceptance rate",
            f"{rar:.0f}%",
            delta=f"{rar_delta:+.0f}% vs {_TARGET_RAR}% target",
            delta_color="normal",
        )

        # ── 3. Average confidence lift (L1) ───────────────────────────────────
        lifts = [
            (s.get("confidence_after") or 3) - (s.get("confidence_before") or 3)
            for s in sessions
            if s.get("confidence_after") is not None
            and s.get("confidence_before") is not None
        ]
        if lifts:
            prcl = statistics.mean(lifts)
            prcl_delta = prcl - _TARGET_PRCL
            st.metric(
                "Avg confidence lift",
                f"+{prcl:.1f} pts",
                delta=f"{prcl_delta:+.1f} vs +{_TARGET_PRCL} target",
                delta_color="normal",
            )

        # ── 4. Median time-to-finalise (L2) ───────────────────────────────────
        ttfs = [
            s["time_to_finalise_seconds"] / 60
            for s in finalised
            if isinstance(s.get("time_to_finalise_seconds"), (int, float))
            and s["time_to_finalise_seconds"] > 0
        ]
        if ttfs:
            ttf = statistics.median(ttfs)
            ttf_delta = ttf - _TARGET_TTF
            st.metric(
                "Median time to finalise",
                f"{ttf:.1f} min",
                delta=f"{ttf_delta:+.1f} vs ≤{_TARGET_TTF} min target",
                delta_color="inverse",  # lower is better
            )

        st.divider()
        st.markdown(
            "<span style='font-size:11px; color:#000000; font-weight:600;'"
            "letter-spacing:0.05em;'>GUARDRAILS</span>",
            unsafe_allow_html=True,
        )

        # ── 5. Regeneration rate guardrail ────────────────────────────────────
        regen_sessions = [s for s in sessions if (s.get("regeneration_count") or 0) > 0]
        rrr = len(regen_sessions) / (total or 1) * 100
        rrr_delta = rrr - _GUARDRAIL_RRR
        st.metric(
            "Regeneration rate",
            f"{rrr:.0f}%",
            delta=f"{rrr_delta:+.0f}% vs ≤{_GUARDRAIL_RRR}% limit",
            delta_color="inverse",
        )

        # ── 6. Post-rationale abandonment guardrail ───────────────────────────
        psar_sessions = [
            s for s in finalised
            if s.get("giver_feedback") == "changed_direction"
            and isinstance(s.get("time_to_finalise_seconds"), (int, float))
            and s["time_to_finalise_seconds"] < 600
        ]
        psar = len(psar_sessions) / (total or 1) * 100
        psar_delta = psar - _GUARDRAIL_PSAR
        st.metric(
            "Post-rationale abandonment",
            f"{psar:.0f}%",
            delta=f"{psar_delta:+.0f}% vs ≤{_GUARDRAIL_PSAR}% limit",
            delta_color="inverse",
        )

        st.divider()
        st.markdown(
            "<span style='font-size:11px; color:#000000; font-weight:600;'"
            "letter-spacing:0.05em;'>RECENT HISTORY</span>",
            unsafe_allow_html=True,
        )
        
        recent = sorted(sessions, key=lambda x: x.get("timestamp", ""), reverse=True)[:10]
        for s in recent:
            try:
                date_str = s.get("timestamp", "").split("T")[0]
            except Exception:
                date_str = "Unknown"
            name = s.get("recipient_name") or "Unspecified"
            status = s.get("giver_feedback") or "incomplete"
            st.caption(f"{date_str} · **{name}** · {status}")
