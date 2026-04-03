"""
Portrait loader — Phase 4.

Manages per-recipient portrait files stored as JSON in data/portraits/.
Portraits are keyed by sanitised name + relationship, giving returning givers
a richer, longitudinally-aware starting context.
"""

import json
import re
from datetime import date
from pathlib import Path

_PORTRAITS_DIR = Path(__file__).resolve().parents[1] / "data" / "portraits"


# ── Path helpers ──────────────────────────────────────────────────────────────

def _sanitise(text: str) -> str:
    """Lowercase, strip punctuation, replace whitespace with underscores."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", "_", text)
    return text


def create_portrait_path(name: str, relationship: str) -> Path:
    """Return the Path object for this name+relationship portrait file."""
    key = f"{_sanitise(name)}_{_sanitise(relationship)}"
    return _PORTRAITS_DIR / f"{key}.json"


# ── CRUD ──────────────────────────────────────────────────────────────────────

def load_portrait(name: str, relationship: str) -> dict | None:
    """Load and return portrait dict if the file exists, else None."""
    fpath = create_portrait_path(name, relationship)
    if not fpath.exists():
        return None
    try:
        with open(fpath, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def save_portrait(
    name: str,
    relationship: str,
    session_data: dict,
    resonance_notes: str = "",
    evolution_notes: str = "",
    personality_snapshot: str = "",
) -> None:
    """Persist session data to the portrait file.

    *session_data* should contain keys matching the sessions[] schema below.
    If the portrait file already exists the new session is appended; otherwise
    a fresh portrait is created.

    Giver-authored free-text fields (resonance_notes, evolution_notes,
    personality_snapshot) only overwrite the stored value when the caller
    supplies a non-empty string.
    """
    _PORTRAITS_DIR.mkdir(parents=True, exist_ok=True)
    fpath = create_portrait_path(name, relationship)

    existing = load_portrait(name, relationship)

    if existing:
        portrait = existing
        portrait["sessions"].append(session_data)
        # Update free-text notes only when new content is provided
        if resonance_notes.strip():
            portrait["resonance_notes"] = resonance_notes.strip()
        if evolution_notes.strip():
            portrait["evolution_notes"] = evolution_notes.strip()
        if personality_snapshot.strip():
            portrait["personality_snapshot"] = personality_snapshot.strip()
    else:
        portrait = {
            "name": name,
            "relationship": relationship,
            "sessions": [session_data],
            "resonance_notes": resonance_notes.strip() or "",
            "evolution_notes": evolution_notes.strip() or "",
            "personality_snapshot": personality_snapshot.strip() or "",
        }

    try:
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(portrait, f, indent=2, ensure_ascii=False)
    except OSError:
        pass  # never crash the app over a portrait write failure


# ── Context block for prompt builder ─────────────────────────────────────────

def get_portrait_context_block(portrait: dict) -> str:
    """Return a formatted string summarising portrait history for the LLM."""
    sessions = portrait.get("sessions", [])
    directions = [s.get("gifting_direction", "") for s in sessions if s.get("gifting_direction")]
    directions_str = ", ".join(directions) if directions else "None recorded"

    resonance = portrait.get("resonance_notes") or "Not recorded yet"
    evolution = portrait.get("evolution_notes") or "Not recorded yet"
    snapshot = portrait.get("personality_snapshot") or "Not recorded yet"

    return (
        f"Gift history for {portrait['name']}:\n"
        f"Previous gifting directions: {directions_str}\n\n"
        f"What has resonated before: {resonance}\n\n"
        f"How this person has evolved recently: {evolution}\n\n"
        f"Personality snapshot (giver's words): {snapshot}"
    )


# ── Session record builder ────────────────────────────────────────────────────

def build_session_record(
    occasion: str,
    gifting_direction: str,
    rationale_accepted: bool,
    confidence_before: int,
    confidence_after: int,
) -> dict:
    """Build a session dict conformant with the sessions[] schema."""
    words = gifting_direction.split()
    territory = " ".join(words[:3]) if words else gifting_direction
    lift = float((confidence_after or 3) - (confidence_before or 3))
    return {
        "date": date.today().isoformat(),
        "occasion": occasion,
        "gifting_direction": gifting_direction,
        "rationale_accepted": rationale_accepted,
        "confidence_lift": lift,
        "gift_territory": territory,
    }
