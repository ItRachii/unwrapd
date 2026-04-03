from pydantic import BaseModel


class RecipientContext(BaseModel):
    name: str
    relationship: str
    occasion: str
    personality_signals: str
    life_context: str
    gifting_direction: str
    constraints: str
    confidence_before: int  # 1-5


def build_context_block(ctx: RecipientContext) -> str:
    return (
        f"Recipient name: {ctx.name}\n"
        f"Relationship to giver: {ctx.relationship}\n"
        f"Occasion: {ctx.occasion}\n"
        f"\nWho they are (personality, traits, how the giver describes them):\n"
        f"{ctx.personality_signals}\n"
        f"\nWhat is going on in their life right now:\n"
        f"{ctx.life_context}\n"
        f"\nConstraints (what the gift should NOT be):\n"
        f"{ctx.constraints}"
    )
