"""
AI Engine for HelpHub AI.

Does three jobs on every incoming request:
  1. Category classification  (one of VALID_CATEGORIES)
  2. Urgency detection        (critical / high / medium / low)
  3. Short summary generation

Primary path: calls the Anthropic API (Claude) with a single structured-JSON
prompt so the AI is genuinely doing the classification + summarization work
(not just keyword matching dressed up as "AI").

Fallback path: if no ANTHROPIC_API_KEY is configured (e.g. running the demo
without a key), a transparent rule-based heuristic kicks in so the app still
works end-to-end. The response always reports which path was used
(`ai_source`: "llm" or "heuristic") — no pretending the fallback is the LLM.
"""
from __future__ import annotations
import os
import json
import re
from models import AIAnalysis, VALID_CATEGORIES, VALID_URGENCY

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")

SYSTEM_PROMPT = f"""You are the triage engine inside a community help-matching app.
Given a person's free-text help request, respond with ONLY a JSON object
(no markdown fences, no preamble) with these exact keys:

{{
  "category": one of {VALID_CATEGORIES},
  "category_confidence": float between 0 and 1,
  "urgency": one of {VALID_URGENCY},
  "urgency_reason": "one short sentence explaining why you picked this urgency",
  "summary": "a factual 2-3 sentence summary a volunteer could scan in 5 seconds. Do not invent details the requester did not state.",
  "is_possible_emergency": true or false — true ONLY if this looks like an acute
     life-threatening medical emergency (e.g. active bleeding, not breathing,
     suicidal ideation, someone unconscious) where the person should be told to
     contact local emergency services immediately rather than wait for a
     community volunteer match.
}}

Rules:
- "critical" urgency = needed within hours, real risk to health/safety if unmet.
- "high" = needed within 1-2 days.
- "medium" = needed within the week.
- "low" = no real deadline.
- Never invent facts (e.g. do not assume poverty, abuse, or diagnosis) that the requester didn't state.
- If uncertain about category, use "other" and lower category_confidence rather than guessing.
"""


def _call_llm(description: str, location: str) -> dict | None:
    """Call Anthropic API. Returns parsed dict or None if unavailable/failed."""
    if not ANTHROPIC_API_KEY:
        return None
    try:
        import anthropic  # imported lazily so the app still runs without the package
    except ImportError:
        return None

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        resp = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=500,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Location: {location}\nRequest: {description}",
                }
            ],
        )
        raw_text = "".join(
            block.text for block in resp.content if getattr(block, "type", "") == "text"
        )
        raw_text = raw_text.strip()
        # Strip accidental markdown fences just in case.
        raw_text = re.sub(r"^```(json)?|```$", "", raw_text, flags=re.MULTILINE).strip()
        data = json.loads(raw_text)
        return data
    except Exception:
        # Any API/parsing failure -> fall back gracefully, never crash the request.
        return None


# ---------------------------------------------------------------------------
# Heuristic fallback (rule-based, transparent, no external calls required)
# ---------------------------------------------------------------------------

_CATEGORY_KEYWORDS = {
    "blood_donor": ["blood", "donor", "transfusion", "plasma", "o negative", "o-negative", "blood group", "blood type"],
    "food": ["food", "meal", "groceries", "hungry", "ration", "grocery", "starving", "eat"],
    "books_education": ["book", "textbook", "study material", "notes", "syllabus", "education", "school supplies", "tuition"],
    "transport": ["transport", "ride", "lift", "vehicle", "ambulance", "pickup", "drop", "travel", "commute"],
    "shelter_housing": ["shelter", "housing", "homeless", "rent", "eviction", "place to stay", "roof"],
    "medical_supplies": ["medicine", "medical supplies", "oxygen", "wheelchair", "insulin", "equipment", "prescription"],
    "volunteer_support": ["volunteer", "help with", "labor", "manpower", "support needed", "assist"],
    "emotional_support": ["lonely", "depressed", "anxious", "companionship", "talk to someone", "emotional"],
    "financial_assistance": ["money", "financial", "funds", "cannot afford", "can't afford", "loan", "bills"],
}

_CRITICAL_WORDS = [
    "dying", "bleeding", "unconscious", "not breathing", "suicide", "suicidal",
    "overdose", "heart attack", "stroke", "critical condition", "emergency",
    "tonight", "right now", "immediately",
]
_HIGH_WORDS = ["today", "tomorrow", "urgent", "asap", "as soon as possible", "within a day"]
_MEDIUM_WORDS = ["this week", "few days", "soon", "next week"]

_EMERGENCY_WORDS = [
    "not breathing", "unconscious", "suicide", "suicidal", "overdose",
    "heart attack", "stroke", "severe bleeding", "actively bleeding",
]


def _heuristic_analyze(description: str, location: str) -> dict:
    text = description.lower()

    # --- category ---
    best_category = "other"
    best_score = 0
    for cat, keywords in _CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > best_score:
            best_score = score
            best_category = cat
    confidence = min(0.55 + 0.15 * best_score, 0.9) if best_score > 0 else 0.3

    # --- urgency ---
    if any(w in text for w in _CRITICAL_WORDS):
        urgency = "critical"
        reason = "Request contains language suggesting an acute, time-critical need."
    elif any(w in text for w in _HIGH_WORDS):
        urgency = "high"
        reason = "Request indicates a need within the next day or two."
    elif any(w in text for w in _MEDIUM_WORDS):
        urgency = "medium"
        reason = "Request indicates a need within the coming week."
    else:
        urgency = "low"
        reason = "No explicit deadline detected in the request."

    is_emergency = any(w in text for w in _EMERGENCY_WORDS)
    if is_emergency:
        urgency = "critical"
        reason = "Language strongly suggests a possible medical emergency."

    # --- summary (simple template, factual, no invented details) ---
    trimmed = description.strip()
    if len(trimmed) > 180:
        trimmed = trimmed[:177] + "..."
    summary = f"[{best_category.replace('_', ' ').title()} · {urgency.upper()}] Requester in {location} says: \"{trimmed}\""

    return {
        "category": best_category,
        "category_confidence": round(confidence, 2),
        "urgency": urgency,
        "urgency_reason": reason,
        "summary": summary,
        "is_possible_emergency": is_emergency,
    }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def analyze_request(description: str, location: str) -> AIAnalysis:
    """Run category/urgency/summary analysis. Tries the LLM first, falls back
    to the heuristic engine if no API key is set or the call fails."""
    llm_result = _call_llm(description, location)

    if llm_result is not None:
        try:
            return AIAnalysis(
                category=llm_result.get("category", "other"),
                category_confidence=float(llm_result.get("category_confidence", 0.5)),
                urgency=llm_result.get("urgency", "low"),
                urgency_reason=llm_result.get("urgency_reason", ""),
                summary=llm_result.get("summary", description[:200]),
                is_possible_emergency=bool(llm_result.get("is_possible_emergency", False)),
                ai_source="llm",
            )
        except Exception:
            pass  # fall through to heuristic if the shape was unexpected

    heuristic_result = _heuristic_analyze(description, location)
    return AIAnalysis(**heuristic_result, ai_source="heuristic")
