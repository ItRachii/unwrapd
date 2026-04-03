"""
Gift note generator — Phase 4.

Takes the giver-facing rationale (second person) and transforms it into a
short, warm first-person note the giver can actually send to the recipient.
"""

import os
from pathlib import Path

import openai
from dotenv import load_dotenv

from engine.context_builder import RecipientContext

# Explicitly load .env from the project root (parent of engine/)
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env", override=True)

_SYSTEM_PROMPT = """\
You are Unwrapd's gift note writer. Take the rationale below — written \
in second person for the giver — and transform it into a short, personal \
note the giver can send or say to the recipient with the gift.

Rules:
- Switch from second person (addressed to giver) to first person \
(written by the giver, addressed to recipient)
- Maximum 3 sentences
- Do not mention Unwrapd, AI, apps, or any product by name
- Preserve the core emotional insight of the rationale — what the gift \
is saying about the recipient — but make it sound like the giver wrote it
- End with a sentence that leaves the door open — no demand for response
- Tone: warm, personal, unhurried. Not gushing. Not formal. Not poetic.

Output only the gift note text. No preamble. No quotes around it.\
"""


def generate_gift_note(rationale: str, ctx: RecipientContext) -> str:
    """Call OpenAI and return a first-person gift note derived from the rationale."""
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("THREAD_MODEL", "gpt-4o")

    client = openai.OpenAI(api_key=api_key)

    user_prompt = (
        f"Original rationale (second person, written for the giver):\n{rationale}\n\n"
        f"Recipient name: {ctx.name}\n"
        f"Occasion: {ctx.occasion}\n"
        f"Relationship: {ctx.relationship}\n\n"
        "Write the gift note."
    )

    response = client.chat.completions.create(
        model=model,
        max_tokens=200,
        temperature=0.7,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )

    return response.choices[0].message.content.strip()
