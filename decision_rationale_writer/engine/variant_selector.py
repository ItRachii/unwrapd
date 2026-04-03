"""
Variant selector: picks the best rationale style based on the giver's
confidence level and what they wrote about the recipient's life context.
"""

_EMOTIONAL_KEYWORDS = {
    "stressed", "tired", "difficult", "struggling", "hard",
    "overwhelmed", "grief", "loss", "rough",
}


def select_variant(confidence_before: int, life_context: str) -> str:
    """Return one of: 'conviction' / 'emotional' / 'reassurance' / 'brief'.

    Selection logic (evaluated in priority order):
    1. confidence_before <= 2  → reassurance
    2. confidence_before >= 4  → brief
    3. emotional keyword in life_context → emotional
    4. default → conviction
    """
    if confidence_before <= 2:
        return "reassurance"

    if confidence_before >= 4:
        return "brief"

    lowered = life_context.lower()
    if any(kw in lowered for kw in _EMOTIONAL_KEYWORDS):
        return "emotional"

    return "conviction"
