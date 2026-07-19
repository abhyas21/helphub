# HelpHub AI — Community Help Matcher

An AI-powered platform where people post community help requests (blood donors,
food, books, transport, volunteer support, etc.) and get automatically:

- **Categorized** into one of 10 request types
- **Triaged for urgency** (critical / high / medium / low)
- **Summarized** into a short, scannable brief for volunteers
- **Matched** against available helpers, ranked by category fit, location, and reliability

Built for the **Idea2Impact Online Hackathon — Theme 1: Sustainability & Social Impact
(Community Platforms)**.

---

## Why this problem

Community help requests today get lost in WhatsApp groups and Facebook posts —
there's no structure, no urgency signal, and no way to match the right helper
to the right need quickly. A blood donor request buried under 40 messages in a
group chat can cost hours that matter. HelpHub AI gives every request a
consistent structure the moment it's posted, so volunteers can scan and act
fast.

## How AI is used (the functional core, not a wrapper)

Every request goes through a single structured-JSON call to the **Anthropic
API (Claude)**, which returns:

```json
{
  "category": "blood_donor",
  "category_confidence": 0.92,
  "urgency": "critical",
  "urgency_reason": "...",
  "summary": "...",
  "is_possible_emergency": false
}
```

This is real classification + summarization work, not keyword matching. See
`ai_engine.py` — the `SYSTEM_PROMPT` constant is the actual prompt used.

**Transparent fallback:** if `ANTHROPIC_API_KEY` is not set (e.g. running the
demo without a key), the app automatically falls back to a rule-based
heuristic engine (`_heuristic_analyze` in `ai_engine.py`) so the whole
pipeline still runs end-to-end. The UI always shows which mode is active
("AI mode: Claude (live)" vs "heuristic fallback") — nothing is hidden from
the user or from judges reviewing the code.

## Matching logic

`matcher.py` ranks helpers by:
1. **Hard filter** — must serve the request's category
2. **Location match** — exact or partial string match (swappable for real
   geo-distance once helpers provide lat/lng)
3. **Availability**
4. **Rating** — past reliability score
5. **Blood-type compatibility** — for `blood_donor` requests, real medical
   donor→recipient compatibility rules are applied (see `_BLOOD_COMPATIBILITY`
   in `matcher.py`)

Critical/high urgency requests widen the pool to include currently-unavailable
helpers (ranked lower) rather than showing zero results.

## Safety & scope boundaries (read this before demoing)

- This app is **not** an emergency dispatch service. If a request looks like
  an acute medical emergency, `is_possible_emergency` is flagged true and the
  UI shows a persistent disclaimer telling users to contact local emergency
  services — this is stated up front in the header of the app, not buried.
- The app does **not** verify medical eligibility to donate blood — that
  verification must happen at an actual blood bank/hospital. HelpHub only
  connects people; it never claims to have cleared anyone medically.
- No dosing, medical, or treatment advice is generated anywhere in this app.

## Project structure

```
helphub/
├── main.py              # FastAPI app + all API routes
├── ai_engine.py          # LLM call + heuristic fallback (category/urgency/summary)
├── matcher.py            # Helper ranking & matching logic
├── models.py              # Pydantic models (HelpRequest, Helper, etc.)
├── database.py            # SQLite persistence layer
├── data/
│   └── seed_helpers.json   # Demo helper data (auto-loaded on first run)
├── static/
│   └── index.html            # Single-page frontend (no build step)
├── requirements.txt
├── Procfile               # for Render/Railway
├── render.yaml             # Render deployment blueprint
└── PROBLEM_STATEMENT.md   # Hackathon submission doc
```

## Run locally

```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000**. Works immediately with the heuristic AI
fallback — no API key required to demo.

To use real Claude-powered classification, set an API key before starting:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn main:app --reload --port 8000
```

## Deploy

### Render (recommended — free tier, one click from `render.yaml`)
1. Push this repo to GitHub (public).
2. On [render.com](https://render.com), New → Blueprint → point at your repo.
   It reads `render.yaml` automatically.
3. Add your `ANTHROPIC_API_KEY` in the Render dashboard's Environment tab
   (marked `sync: false` in the blueprint so it's never committed to git).
4. Deploy. Render gives you a public HTTPS URL — that's your submission link.

### Railway
1. New Project → Deploy from GitHub repo.
2. Railway auto-detects Python + the `Procfile`.
3. Add `ANTHROPIC_API_KEY` under Variables.
4. Generate a public domain under Settings → Networking.

### Manually anywhere else
Any host that can run `pip install -r requirements.txt` and
`uvicorn main:app --host 0.0.0.0 --port $PORT` will work — no external
services required besides the optional Anthropic API call.

## API reference

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/requests` | Submit a help request → runs AI analysis, returns the stored request |
| GET | `/api/requests` | List requests (filter by `?status=` / `?category=`) |
| GET | `/api/requests/{id}` | Get one request |
| POST | `/api/requests/{id}/match` | Run matching, optionally `?blood_type=O-` |
| POST | `/api/helpers` | Register a new helper |
| GET | `/api/helpers` | List helpers (filter by `?category=`) |
| GET | `/api/meta` | Categories list, current AI mode, safety disclaimer text |

## What's intentionally out of scope for this submission

Documented here rather than silently skipped, per the hackathon's evaluation
guidance on being explicit about scope:

- **Identity/ID verification** for helpers (critical for a production
  version handling in-home visits or vulnerable people — flagged as the top
  priority for a v2).
- **Real geo-distance matching** (currently string-based location match;
  swap in lat/lng + haversine distance once helpers share precise location).
- **Multi-language / voice input** for accessibility.
- **Abuse/spam detection and a human moderator queue.**
- **SMS/WhatsApp notifications to helpers** (currently helpers must check the
  feed; push notifications are the natural next step).

## Tech stack

Python · FastAPI · SQLite · Anthropic API (Claude) · vanilla HTML/CSS/JS
(no frontend build step, so it deploys anywhere with zero extra tooling).
