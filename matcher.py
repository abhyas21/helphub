"""
Matching engine: given a HelpRequest, find and rank the best available Helpers.

Ranking signals (in order):
  1. Category match (hard filter — must serve this category)
  2. Same location string match (soft boost — simple string compare for the
     demo; swap for geo-distance once you have lat/lng)
  3. Availability
  4. Rating (past reliability)
  5. Blood-type compatibility, only for blood_donor requests
"""
from __future__ import annotations
from typing import List
from models import HelpRequest, Helper

# Standard blood compatibility: donor_type -> set of recipient types they can give to
_BLOOD_COMPATIBILITY = {
    "O-": {"O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"},  # universal donor
    "O+": {"O+", "A+", "B+", "AB+"},
    "A-": {"A-", "A+", "AB-", "AB+"},
    "A+": {"A+", "AB+"},
    "B-": {"B-", "B+", "AB-", "AB+"},
    "B+": {"B+", "AB+"},
    "AB-": {"AB-", "AB+"},
    "AB+": {"AB+"},
}


def _location_score(request_location: str, helper_location: str) -> float:
    rl, hl = request_location.lower().strip(), helper_location.lower().strip()
    if rl == hl:
        return 1.0
    # partial match e.g. "Kakinada, AP" vs "Kakinada"
    if rl in hl or hl in rl:
        return 0.6
    return 0.0


def find_matches(request: HelpRequest, helpers: List[Helper], top_n: int = 5,
                  required_blood_type: str | None = None) -> List[Helper]:
    candidates = [h for h in helpers if request.category in h.categories]

    if request.category == "blood_donor" and required_blood_type:
        candidates = [
            h for h in candidates
            if h.blood_type and required_blood_type in _BLOOD_COMPATIBILITY.get(h.blood_type, set())
        ]

    def score(h: Helper) -> float:
        s = 0.0
        s += _location_score(request.location, h.location) * 3
        s += (1.0 if h.is_available else 0.0) * 2
        s += (h.rating / 5.0) * 1.5
        return s

    # Only rank available helpers first; unavailable ones can still appear lower
    # in case of critical/high urgency with no other option.
    ranked = sorted(candidates, key=score, reverse=True)

    if request.urgency in ("critical", "high"):
        # widen the pool: don't hard-exclude unavailable helpers, just rank them lower
        return ranked[:top_n]

    return [h for h in ranked if h.is_available][:top_n]
