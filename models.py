"""
Pydantic models for HelpHub AI — Community Help Matcher.
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
import uuid

VALID_CATEGORIES = [
    "blood_donor",
    "food",
    "books_education",
    "transport",
    "shelter_housing",
    "medical_supplies",
    "volunteer_support",
    "emotional_support",
    "financial_assistance",
    "other",
]

VALID_URGENCY = ["critical", "high", "medium", "low"]


class HelpRequestIn(BaseModel):
    """What a requester submits."""
    description: str = Field(..., min_length=5, max_length=2000)
    location: str = Field(..., min_length=2, max_length=200)
    name: Optional[str] = "Anonymous"
    contact: Optional[str] = None
    stay_anonymous: bool = False
    category_override: Optional[str] = None  # user can correct AI classification


class AIAnalysis(BaseModel):
    category: str
    category_confidence: float
    urgency: str
    urgency_reason: str
    summary: str
    is_possible_emergency: bool = False
    ai_source: str = "heuristic"  # "llm" or "heuristic" — transparency for judges/users


class HelpRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    created_at: datetime = Field(default_factory=datetime.utcnow)
    description: str
    location: str
    name: str = "Anonymous"
    contact: Optional[str] = None
    stay_anonymous: bool = False
    status: str = "open"  # open | matched | closed

    category: str
    category_confidence: float
    urgency: str
    urgency_reason: str
    summary: str
    is_possible_emergency: bool = False
    ai_source: str = "heuristic"

    matched_helper_ids: List[str] = Field(default_factory=list)


class HelperIn(BaseModel):
    name: str
    location: str
    contact: str
    categories: List[str]  # categories this helper can serve
    notes: Optional[str] = None
    blood_type: Optional[str] = None  # only relevant for blood_donor category


class Helper(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    location: str
    contact: str
    categories: List[str]
    notes: Optional[str] = None
    blood_type: Optional[str] = None
    is_available: bool = True
    rating: float = 5.0
    completed_matches: int = 0


class MatchResult(BaseModel):
    request_id: str
    helpers: List[Helper]
    message: str
