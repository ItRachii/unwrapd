"""
Quality evaluator — Phase 3.

Calls OpenAI with temperature=0.1 to score each generated rationale on
three objective criteria, then returns a structured dict so the generator
can decide whether to retry.

Fail-open design: any JSON parse error returns {"pass": True} so the
user is never blocked by evaluator failures.
"""

import json
import os
from pathlib import Path

import openai
from dotenv import load_dotenv

from engine.context_builder import RecipientContext, build_context_block

# Explicitly load .env from the project root (parent of engine/)
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env", override=True)

_EVAL_SYSTEM = """\
You are a quality evaluator for Unwrapd's rationale writer.
Evaluate the rationale below on three criteria. Return valid JSON only. \
No explanation. No markdown. No code blocks. Raw JSON only.

Criteria:

1. specificity_score (integer 1 to 5):
5 = every sentence contains a detail that could only apply to this \
recipient — no sentence could be pasted into a rationale for \
a different person without being obviously wrong
3 = some specificity, some generic content mixed in
1 = entirely generic — could apply to anyone receiving any gift

2. generic_phrases_present (boolean):
true if ANY of these phrases appear (case insensitive):
they will love it, perfect gift, thoughtful choice, truly special, \
will appreciate, meaningful gesture, sure to, without a doubt, \
perfect for them, they deserve it, show them you care
false if none appear

3. second_person_consistent (boolean):
true if the entire rationale is written in second person throughout
false if any third-person narrator voice appears anywhere

Return exactly this JSON structure:
{
  "specificity_score": <integer>,
  "generic_phrases_present": <boolean>,
  "second_person_consistent": <boolean>,
  "pass": <boolean>,
  "failure_reason": <string or null>
}

pass must be true only if ALL three conditions hold:
specificity_score >= 3 AND generic_phrases_present == false \
AND second_person_consistent == true\
"""


def evaluate_rationale(rationale_text: str, ctx: RecipientContext) -> dict:
    """Evaluate *rationale_text* against the three quality criteria.

    Returns a dict with keys:
        specificity_score, generic_phrases_present, second_person_consistent,
        pass, failure_reason

    Fail-open: on any error returns {"pass": True, "failure_reason": "parse_error"}.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("THREAD_MODEL", "gpt-4o")

    client = openai.OpenAI(api_key=api_key)

    user_prompt = (
        f"Rationale to evaluate:\n{rationale_text}\n\n"
        f"Recipient context for specificity reference:\n{build_context_block(ctx)}"
    )

    try:
        response = client.chat.completions.create(
            model=model,
            max_tokens=200,
            temperature=0.1,
            messages=[
                {"role": "system", "content": _EVAL_SYSTEM},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw = response.choices[0].message.content.strip()
        result = json.loads(raw)
        return result
    except (json.JSONDecodeError, KeyError, IndexError, Exception):
        return {
            "pass": True,
            "failure_reason": "parse_error",
            "specificity_score": None,
            "generic_phrases_present": None,
            "second_person_consistent": None,
        }
