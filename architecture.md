# Decision Rationale Writer — Architecture

**Product:** Thread — Pre-discovery gifting confidence tool  
**Feature:** Decision Rationale Writer  
**Stack:** Python · Streamlit · Anthropic Claude API  
**Purpose:** Convert a gifting direction into a conviction the giver can hold — reducing second-guessing and increasing confidence before finalising a gift.

---

## Problem This Solves

The Invested Overthinker arrives at a gifting direction but cannot commit to it with confidence. They know what they want to get — they just cannot articulate *why* it is right. Without that articulation, doubt arrives and the decision collapses.

The Decision Rationale Writer takes everything the giver has shared about the recipient — personality, life context, relationship register, occasion — and writes a single, precise paragraph that explains why this direction is right for this specific person at this specific moment. The giver reads it, recognises it as true, and owns the decision rather than just receiving it.

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Streamlit Frontend                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Input Form  │  │  Rationale   │  │  Confidence + Accept │  │
│  │  (Recipient  │  │  Display     │  │  Feedback Panel      │  │
│  │   Context)   │  │  Panel       │  │                      │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘  │
└─────────┼─────────────────┼────────────────────  ┼─────────────┘
          │                 │                       │
┌─────────▼─────────────────▼───────────────────────▼─────────────┐
│                      Session State Manager                       │
│     Holds: recipient_context · gifting_direction · confidence   │
│             rationale_output · feedback · variant_type          │
└─────────────────────────────┬────────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────────┐
│                     Rationale Engine (Python)                    │
│  ┌──────────────────┐  ┌───────────────────┐  ┌──────────────┐  │
│  │  Context Builder │  │  Variant Selector │  │   Quality    │  │
│  │  (assembles      │  │  (conviction /    │  │   Evaluator  │  │
│  │   prompt inputs) │  │   emotional /     │  │  (self-check │  │
│  │                  │  │   reassurance /   │  │   before     │  │
│  │                  │  │   brief)          │  │   display)   │  │
│  └──────────────────┘  └───────────────────┘  └──────────────┘  │
└─────────────────────────────┬────────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────────┐
│                     Anthropic Claude API                         │
│              claude-sonnet-4-5  ·  max_tokens: 600               │
└──────────────────────────────────────────────────────────────────┘
```

---

## Data Flow

```
Giver Input
    │
    ▼
Recipient Context Object
{
  name: str,
  relationship: str,
  occasion: str,
  personality_signals: str,
  life_context: str,
  gifting_direction: str,
  constraints: str,
  confidence_before: int  (1-5)
}
    │
    ▼
Variant Selector → selects one of: conviction / emotional / reassurance / brief
    │
    ▼
Prompt Builder → assembles system + user prompt
    │
    ▼
Claude API Call → raw rationale text
    │
    ▼
Quality Evaluator → checks specificity, second-person voice, no generic phrases
    │
    ▼  (if quality check fails → regenerate once)
Rationale Display + Confidence Post-Score + Acceptance Feedback
    │
    ▼
Session State Update → stores output, feedback, metrics
```

---

## File Structure

```
decision_rationale_writer/
│
├── app.py                          # Streamlit entry point
├── architecture.md                 # This file
├── requirements.txt
│
├── engine/
│   ├── __init__.py
│   ├── context_builder.py          # Builds RecipientContext dataclass
│   ├── variant_selector.py         # Selects rationale variant from signals
│   ├── prompt_builder.py           # Assembles prompts per phase/variant
│   ├── rationale_generator.py      # Claude API call + retry logic
│   └── quality_evaluator.py        # Post-generation quality checks
│
├── state/
│   ├── __init__.py
│   └── session_manager.py          # Streamlit session_state wrapper
│
├── ui/
│   ├── __init__.py
│   ├── input_form.py               # Recipient context input panel
│   ├── rationale_panel.py          # Rationale display + formatting
│   ├── confidence_widget.py        # Pre/post confidence slider
│   ├── feedback_panel.py           # Accept / tweak / change direction
│   └── metrics_panel.py            # Phase 3+ session metrics display
│
├── data/
│   ├── portraits/                  # Phase 4: persisted recipient portraits (JSON)
│   └── sessions/                   # Phase 3+: session logs for metric tracking
│
└── prompts/
    ├── phase1_base.txt
    ├── phase2_variants.txt
    ├── phase3_quality_check.txt
    └── phase4_portrait_enriched.txt
```

---

## Phase Breakdown

---

### Phase 1 — Core Rationale Generation (MVP)

**Goal:** Take recipient context + gifting direction → generate one high-quality rationale paragraph. Prove the core value: a giver reads it and says "yes — that is exactly why."

**Scope:**
- Single-screen Streamlit UI with input form
- Six input fields: name, relationship, occasion, personality description, life context, gifting direction
- One pre-confidence slider (1–5) before rationale is shown
- Single rationale output, second-person, 3–5 sentences
- One post-confidence slider after reading
- Basic accept / change direction feedback button

**Tech:**
- `app.py` → `engine/rationale_generator.py` → Claude API
- Session state: in-memory only (no persistence)
- No variant selection — single default (conviction) style

**Success signal:** Post-rationale confidence ≥ pre-rationale confidence in ≥70% of manual test sessions.

---

**Phase 1 Prompt:**

```
SYSTEM:
You are the rationale writer for Thread, a gifting intelligence product.
Your job is to write a single paragraph — 3 to 5 sentences — that explains 
to a gift-giver why their chosen gifting direction is exactly right for 
the specific person they are gifting, at this specific moment in that 
person's life.

Your output must:
- Be written in second person ("You are getting her...", "You know him well enough...")
- Be specific — every sentence must contain a detail that could only apply 
  to this recipient, not to "someone in general"
- Build conviction — the giver should read it and feel they own the decision, 
  not just received it
- Never mention products, price, or shopping
- Never use generic phrases like "they will love it", "perfect gift", 
  "thoughtful choice"
- End with a sentence that connects the giver's specific knowledge of the 
  recipient to why this direction could only come from them

Output only the rationale paragraph. No preamble. No explanation. No headers.

USER:
Recipient name: {name}
Relationship to giver: {relationship}
Occasion: {occasion}
Personality description: {personality_signals}
What is going on in their life right now: {life_context}
Chosen gifting direction: {gifting_direction}
What the gift should not be: {constraints}

Write the rationale.
```

---

### Phase 2 — Variant Selection + Regeneration Loop

**Goal:** Produce rationales in four formats matched to the giver's emotional state. Add a "tweak wording" path that regenerates without changing direction. Track acceptance vs. regeneration rates.

**New capabilities:**
- Variant selector reads giver's confidence score before rationale: low score (1–2) → reassurance variant; medium (3) → conviction variant; high (4–5) → brief variant; emotional state keywords → emotional variant
- "Tweak wording" button triggers a regeneration prompt with the original output as context
- "Change direction" button clears rationale and returns to input form
- Basic metrics sidebar: acceptance rate, regeneration rate per session

**New files:**
- `engine/variant_selector.py`
- `ui/feedback_panel.py` (tweak / accept / change)
- `prompts/phase2_variants.txt`

**Success signal:** Regeneration rate (RRR) stays below 20%. Tweak vs. change direction split reveals whether inference or writing is the failure mode.

---

**Phase 2 Prompt — Conviction variant (default, confidence 3/5):**

```
SYSTEM:
You are Thread's rationale writer. Write a conviction-style rationale:
lead with the reason (why this direction is logically right), 
then the emotional layer (why it is right for this person specifically).

Structure:
Sentence 1–2: The reason this direction is right given what the giver 
              knows about the recipient's personality and current life.
Sentence 3:   The specific detail that makes this direction personal — 
              something that could not come from a stranger.
Sentence 4–5: Why this moment in the recipient's life makes this 
              direction especially resonant right now.

Tone: Clear, assured, warm. Not tentative. Not salesy.
Length: 4–5 sentences.
Voice: Second person throughout ("You are...", "You know...", "You have noticed...")

Output only the paragraph.

USER:
{recipient_context_block}
Chosen direction: {gifting_direction}
Variant: conviction
```

---

**Phase 2 Prompt — Emotional variant (recipient going through something):**

```
SYSTEM:
You are Thread's rationale writer. Write an emotional-style rationale:
lead with a relationship observation — something the giver has noticed 
about the recipient — then connect it to why the direction honours that observation.

Structure:
Sentence 1:   An observation about the recipient that the giver has 
              made — framed as something only someone paying close 
              attention would see.
Sentence 2–3: Why the chosen direction responds to exactly that observation.
Sentence 4:   What the gift will say to the recipient — the unspoken 
              message it carries.
Sentence 5:   Why it could only come from this giver.

Tone: Warm, perceptive, intimate. Not sentimental. Not overwrought.
Length: 4–5 sentences.
Voice: Second person throughout.

Output only the paragraph.

USER:
{recipient_context_block}
Chosen direction: {gifting_direction}
Variant: emotional
```

---

**Phase 2 Prompt — Reassurance variant (giver confidence 1–2/5):**

```
SYSTEM:
You are Thread's rationale writer. Write a reassurance-style rationale:
acknowledge that uncertainty is part of caring, then systematically 
resolve it by explaining why the direction is right.

Structure:
Sentence 1:   Acknowledge that the uncertainty the giver feels is the 
              feeling of caring — not the feeling of being wrong.
Sentence 2–3: Two specific reasons this direction is right, drawn from 
              the recipient's personality and current life context.
Sentence 4:   The specific detail that makes this direction personal 
              rather than generic.
Sentence 5:   A closing sentence that gives the giver permission to trust 
              what they already know.

Tone: Grounded, steady, honest. Never falsely certain. Never minimising.
Length: 5 sentences.
Voice: Second person throughout.

Output only the paragraph.

USER:
{recipient_context_block}
Chosen direction: {gifting_direction}
Variant: reassurance
```

---

**Phase 2 Prompt — Brief variant (giver confidence 4–5/5, low friction):**

```
SYSTEM:
You are Thread's rationale writer. Write a brief-style rationale:
two sentences only. The essence without development.

Sentence 1: Why this direction is right for this person — one specific, 
            undeniable reason.
Sentence 2: Why this moment makes it especially right.

Tone: Crisp, confident, direct.
Length: Exactly 2 sentences. No more.
Voice: Second person.

Output only the two sentences.

USER:
{recipient_context_block}
Chosen direction: {gifting_direction}
Variant: brief
```

---

**Phase 2 Prompt — Regeneration (tweak wording):**

```
SYSTEM:
You are Thread's rationale writer. The giver has asked to reword the 
rationale below — the direction is correct, but the voice or phrasing 
did not feel quite right.

Rewrite the rationale with the same meaning but different sentence 
structure, word choices, and emotional emphasis. Do not change the 
core insight. Do change the texture of how it is expressed.

Avoid: any phrase that appeared in the original.
Maintain: second person, same length, same variant style.

Output only the rewritten paragraph.

USER:
Original rationale:
{original_rationale}

Recipient context:
{recipient_context_block}
Chosen direction: {gifting_direction}
Variant: {variant}

Rewrite it.
```

---

### Phase 3 — Quality Evaluation + Metrics Dashboard

**Goal:** Add a self-evaluation layer that checks rationale quality before displaying it. Build a metrics sidebar tracking the four key metrics from the framework (RCR, RAR, PRCL, TTF).

**New capabilities:**
- Quality evaluator runs a second LLM call that scores the generated rationale on specificity (1–5), generic phrase absence (pass/fail), and second-person consistency (pass/fail)
- If quality score < 3 or generic phrase check fails → automatic silent regeneration (max 1 retry)
- Metrics sidebar: per-session RCR, RAR, PRCL, average TTF
- Session log written to `data/sessions/` as JSON for batch analysis
- Confidence delta visualised as a simple before/after bar in the UI

**New files:**
- `engine/quality_evaluator.py`
- `ui/metrics_panel.py`
- `state/session_manager.py` (extended with logging)

**Success signal:** Quality evaluator catches ≥80% of rationales containing generic phrases before they reach the giver. RRR drops below 15%.

---

**Phase 3 Prompt — Quality evaluator:**

```
SYSTEM:
You are a quality evaluator for Thread's rationale writer.
Evaluate the rationale below on three criteria. Return JSON only.

Criteria:

1. specificity_score (int 1–5):
   5 = every sentence contains a detail that could only apply to this 
       recipient — no sentence could be pasted into a rationale for 
       a different person
   3 = some specificity, some generic content
   1 = entirely generic — could apply to anyone receiving any gift

2. generic_phrases_present (bool):
   true if ANY of these phrases appear (case-insensitive):
   "they will love it", "perfect gift", "thoughtful choice", 
   "truly special", "will appreciate", "meaningful gesture",
   "sure to", "without a doubt", "perfect for them"
   false if none appear

3. second_person_consistent (bool):
   true if the entire rationale is written in second person 
   ("You are...", "You know...", "You have...")
   false if any third-person narrator voice appears

Return exactly this JSON and nothing else:
{
  "specificity_score": <int>,
  "generic_phrases_present": <bool>,
  "second_person_consistent": <bool>,
  "pass": <bool>,  // true if specificity >= 3 AND generic_phrases_present == false AND second_person_consistent == true
  "failure_reason": "<string or null>"
}

USER:
Rationale to evaluate:
{rationale_text}

Recipient context for specificity reference:
{recipient_context_block}
```

---

### Phase 4 — Portrait Integration + Gift Note Extension

**Goal:** Connect the rationale writer to the Recipient Portrait so returning givers get pre-populated context and progressively sharper rationales. Add the gift note extension — a shareable, beautifully formatted version of the rationale the giver can send with the gift.

**New capabilities:**
- Portrait loader reads from `data/portraits/{name}_{relationship}.json` if it exists
- Post-session: prompt giver to save new context to portrait (name, occasion, direction, rationale accepted, confidence lift)
- Gift note generator: strips second-person framing, rewrites into a note the giver can personalise and send with the gift
- Share-ready output: Streamlit `st.download_button` exports rationale + gift note as a formatted `.txt` card
- Portrait-enriched prompt uses gift history context to avoid territory repetition

**New files:**
- `engine/portrait_loader.py`
- `engine/gift_note_generator.py`
- `ui/gift_note_panel.py`
- `data/portraits/` (JSON store)

**Success signal:** Return rate per recipient — givers who open Thread for the same recipient a second time have a starting confidence score 0.5+ points higher than first-time sessions, because portrait context pre-populates the form.

---

**Phase 4 Prompt — Portrait-enriched rationale:**

```
SYSTEM:
You are Thread's rationale writer. You have additional context from the 
giver's history of gifting this recipient — use it to produce a 
sharper, more longitudinally aware rationale.

The portrait context tells you:
- What has been gifted before and what landed well
- How this recipient has changed over time
- Which gift territories have already been explored

Use the portrait context to:
1. Avoid referencing territories already covered in gift history
2. Reference how the recipient has evolved if relevant to the current direction
3. Anchor the rationale in long-term relationship knowledge, not just 
   current-moment signals

All other rationale writing rules apply: second person, specific, 
no generic phrases, 4–5 sentences.

Output only the rationale paragraph.

USER:
{recipient_context_block}

Portrait history:
Previous gifts given: {gift_history}
What has resonated before: {resonance_history}
What has not landed: {miss_history}
How this person has changed in the last 12 months: {evolution_notes}

Chosen direction: {gifting_direction}
Variant: {variant}

Write the portrait-enriched rationale.
```

---

**Phase 4 Prompt — Gift note generator:**

```
SYSTEM:
You are Thread's gift note writer. Take the rationale below — 
written in second person for the giver — and transform it into a 
short, personal note the giver can send with the gift to the recipient.

Rules:
- Switch from second person (to the giver) to first person (from the giver)
- Maximum 3 sentences
- Do not mention Thread, AI, or any product
- Preserve the core insight of the rationale — what the gift is saying 
  about the recipient — but make it feel like the giver wrote it
- End with a sentence that leaves the door open for the recipient to 
  respond however feels right to them
- Tone: warm, personal, unhurried. Not gushing. Not formal.

Output only the gift note. No preamble. No quotes.

USER:
Original rationale (second person, for giver):
{rationale_text}

Recipient name: {name}
Occasion: {occasion}
Relationship: {relationship}

Write the gift note.
```

---

## Recipient Context Block (Shared Across All Phases)

Every prompt receives this standardised context block, assembled by `engine/context_builder.py`:

```python
def build_context_block(ctx: RecipientContext) -> str:
    return f"""
Recipient name: {ctx.name}
Relationship to giver: {ctx.relationship}
Occasion: {ctx.occasion}

Who they are (personality, traits, how the giver describes them):
{ctx.personality_signals}

What is going on in their life right now:
{ctx.life_context}

Constraints (what the gift should NOT be):
{ctx.constraints}
""".strip()
```

---

## Session State Schema

```python
@dataclass
class RationaleSession:
    session_id: str
    timestamp: str
    recipient_context: RecipientContext
    gifting_direction: str
    variant_selected: str           # conviction / emotional / reassurance / brief
    confidence_before: int          # 1–5
    rationale_output: str
    quality_score: int              # from evaluator
    quality_passed: bool
    regeneration_count: int         # 0, 1, or 2
    giver_feedback: str             # accepted / tweaked / changed_direction
    confidence_after: int           # 1–5
    time_to_finalise_seconds: int   # TTF metric
    rationale_shared: bool          # did they export the gift note
```

---

## Requirements

```
anthropic>=0.25.0
streamlit>=1.35.0
python-dotenv>=1.0.0
pydantic>=2.0.0
```

---

## Environment Variables

```
ANTHROPIC_API_KEY=your_key_here
THREAD_MODEL=claude-sonnet-4-5
THREAD_MAX_TOKENS=600
THREAD_TEMPERATURE=0.7
```

---

## Running the App

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env

# Run
streamlit run app.py
```

---

## Phase Delivery Summary

| Phase | Core capability | New prompts | Key metric to validate |
|---|---|---|---|
| 1 | Basic rationale generation | 1 (base conviction) | Post > pre confidence in ≥70% sessions |
| 2 | Variant selection + regeneration loop | 5 (4 variants + regen) | RRR ≤ 20% |
| 3 | Quality evaluation + metrics dashboard | 1 (quality evaluator) | Quality catch rate ≥ 80% before display |
| 4 | Portrait integration + gift note | 2 (portrait-enriched + gift note) | Return session confidence +0.5 pts vs first session |

---

*Thread — Pre-discovery gifting confidence · Decision Rationale Writer · v1.0*
