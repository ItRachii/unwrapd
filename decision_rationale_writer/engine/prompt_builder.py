"""
Prompt builder: assembles (system_prompt, user_prompt) pairs for each
variant, including the regeneration flow and the Phase 4 portrait variant.
"""

from engine.context_builder import RecipientContext, build_context_block
from prompts.phase2_variants import VARIANT_PROMPTS, REGENERATION_SYSTEM


def build_prompt(
    ctx: RecipientContext,
    variant: str,
    original_rationale: str = None,
    portrait: dict = None,
) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for the given variant.

    Phase 4: when *portrait* is provided and variant is 'portrait_conviction',
    the portrait history block is prepended to the user message so the model
    can write a longitudinally-aware rationale.

    If *original_rationale* is provided the regeneration system prompt is
    used regardless of *variant*, and the original text is prepended to the
    user message so the model knows what to rewrite.
    """
    from engine.portrait_loader import get_portrait_context_block  # lazy import

    context_block = build_context_block(ctx)
    base_user = (
        f"{context_block}\n"
        f"Chosen gifting direction: {ctx.gifting_direction}\n\n"
        "Write the rationale."
    )

    # ── Regeneration flow (takes priority over variant/portrait) ──────────────
    if original_rationale:
        system_prompt = REGENERATION_SYSTEM
        user_prompt = (
            f"Original rationale to reword:\n{original_rationale}\n\n"
            f"{base_user}"
        )
        return system_prompt, user_prompt

    # ── Portrait-enriched variant ─────────────────────────────────────────────
    if variant == "portrait_conviction" and portrait:
        portrait_block = get_portrait_context_block(portrait)
        system_prompt = VARIANT_PROMPTS["portrait_conviction"]
        user_prompt = (
            f"Portrait history:\n{portrait_block}\n\n"
            f"{base_user}"
        )
        return system_prompt, user_prompt

    # ── Standard variant ──────────────────────────────────────────────────────
    system_prompt = VARIANT_PROMPTS.get(variant, VARIANT_PROMPTS["conviction"])
    user_prompt = base_user
    return system_prompt, user_prompt
