import os
from pathlib import Path
from dotenv import load_dotenv
import openai

from engine.context_builder import RecipientContext
from engine.prompt_builder import build_prompt
from engine.quality_evaluator import evaluate_rationale

# Explicitly load .env from the project root (parent of engine/)
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env", override=True)


def _call_openai(
    client: openai.OpenAI,
    model: str,
    max_tokens: int,
    temperature: float,
    system_prompt: str,
    user_prompt: str,
) -> str:
    """Single OpenAI chat completion call — returns raw text."""
    response = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def generate_rationale(
    ctx: RecipientContext,
    variant: str = "conviction",
    original_rationale: str = None,
    max_retries: int = 1,
    portrait: dict = None,
) -> tuple[str, dict]:
    """Generate a rationale, evaluate its quality, and retry once if it fails.

    Phase 2: *variant* selects the prompt style; *original_rationale* triggers
    the regeneration/reword flow.
    Phase 3: wraps a quality gate. Returns (rationale_text, quality_result).
    Phase 4: accepts *portrait* for portrait_conviction variant.

    quality_result keys: specificity_score, generic_phrases_present,
    second_person_consistent, pass, failure_reason.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("THREAD_MODEL", "gpt-4o")
    max_tokens = int(os.getenv("THREAD_MAX_TOKENS", "600"))
    temperature = float(os.getenv("THREAD_TEMPERATURE", "0.7"))

    client = openai.OpenAI(api_key=api_key)
    system_prompt, user_prompt = build_prompt(
        ctx, variant=variant, original_rationale=original_rationale,
        portrait=portrait,
    )

    rationale_text: str = ""
    quality_result: dict = {"pass": True, "failure_reason": None}

    for attempt in range(max_retries + 1):
        current_user_prompt = user_prompt

        # On retry: append quality correction instruction to user prompt
        if attempt > 0 and quality_result.get("failure_reason"):
            current_user_prompt = (
                f"{user_prompt}\n\n"
                f"Previous attempt failed quality check for this reason: "
                f"{quality_result['failure_reason']}. "
                "Fix this specific issue in your rewrite."
            )

        rationale_text = _call_openai(
            client, model, max_tokens, temperature,
            system_prompt, current_user_prompt,
        )
        quality_result = evaluate_rationale(rationale_text, ctx)

        if quality_result.get("pass", True):
            break  # ✓ passed — return immediately

    return rationale_text, quality_result
