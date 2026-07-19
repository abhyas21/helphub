"""
HelpHub AI — Community Help Matcher
Main FastAPI application.

Run locally:
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000

Then open http://localhost:8000 in your browser.

Set ANTHROPIC_API_KEY as an environment variable to use real LLM-based
classification/summarization. Without it, the app runs on the transparent
heuristic fallback in ai_engine.py so the demo still works end-to-end.
"""
from __future__ import annotations
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import List, Optional
import os

from models import HelpRequestIn, HelpRequest, HelperIn, Helper, MatchResult, VALID_CATEGORIES
import ai_engine
import database as db
import matcher

app = FastAPI(title="HelpHub AI — Community Help Matcher")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

EMERGENCY_DISCLAIMER = (
    "HelpHub AI connects community members and volunteers — it is NOT an "
    "emergency dispatch service and does not verify medical eligibility "
    "(e.g. for blood donation). If this is a life-threatening emergency, "
    "please contact your local emergency services immediately."
)


@app.on_event("startup")
def startup():
    db.init_db()
    db.seed_helpers_if_empty()


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------

@app.post("/api/requests", response_model=HelpRequest)
def create_request(payload: HelpRequestIn):
    analysis = ai_engine.analyze_request(payload.description, payload.location)

    category = payload.category_override or analysis.category
    if category not in VALID_CATEGORIES:
        category = "other"

    req = HelpRequest(
        description=payload.description,
        location=payload.location,
        name="Anonymous" if payload.stay_anonymous else (payload.name or "Anonymous"),
        contact=payload.contact,
        stay_anonymous=payload.stay_anonymous,
        category=category,
        category_confidence=analysis.category_confidence,
        urgency=analysis.urgency,
        urgency_reason=analysis.urgency_reason,
        summary=analysis.summary,
        is_possible_emergency=analysis.is_possible_emergency,
        ai_source=analysis.ai_source,
    )
    db.save_request(req)
    return req


@app.get("/api/requests", response_model=List[HelpRequest])
def get_requests(status: Optional[str] = None, category: Optional[str] = None):
    reqs = db.list_requests()
    if status:
        reqs = [r for r in reqs if r.status == status]
    if category:
        reqs = [r for r in reqs if r.category == category]
    return reqs


@app.get("/api/requests/{request_id}", response_model=HelpRequest)
def get_request(request_id: str):
    req = db.get_request(request_id)
    if not req:
        raise HTTPException(404, "Request not found")
    return req


@app.post("/api/requests/{request_id}/match", response_model=MatchResult)
def match_request(request_id: str, blood_type: Optional[str] = None):
    req = db.get_request(request_id)
    if not req:
        raise HTTPException(404, "Request not found")

    helpers = db.list_helpers()
    matches = matcher.find_matches(req, helpers, required_blood_type=blood_type)

    if matches:
        db.update_request_matches(request_id, [h.id for h in matches], status="matched")
        message = f"Found {len(matches)} potential helper(s) for this request."
    else:
        message = (
            "No matching helpers found yet. The request stays open and will be "
            "re-checked as new helpers join. Consider widening the location or "
            "sharing this request in your local community group."
        )

    return MatchResult(request_id=request_id, helpers=matches, message=message)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@app.post("/api/helpers", response_model=Helper)
def create_helper(payload: HelperIn):
    helper = Helper(**payload.dict())
    db.save_helper(helper)
    return helper


@app.get("/api/helpers", response_model=List[Helper])
def get_helpers(category: Optional[str] = None):
    helpers = db.list_helpers()
    if category:
        helpers = [h for h in helpers if category in h.categories]
    return helpers


# ---------------------------------------------------------------------------
# Meta
# ---------------------------------------------------------------------------

@app.get("/api/meta")
def meta():
    return {
        "categories": VALID_CATEGORIES,
        "ai_mode": "llm" if os.environ.get("ANTHROPIC_API_KEY") else "heuristic",
        "disclaimer": EMERGENCY_DISCLAIMER,
    }


# ---------------------------------------------------------------------------
# Frontend (static single-page app)
# ---------------------------------------------------------------------------

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))
