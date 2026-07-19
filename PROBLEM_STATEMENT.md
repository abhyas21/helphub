# Problem Statement — HelpHub AI: Community Help Matcher

**Theme:** Sustainability & Social Impact — Community Platforms
**Submission type:** Individual, Idea2Impact Online Hackathon

---

## The problem

Community help requests — a blood donor needed for surgery, food for a
family that's gone hungry, transport to a hospital, a volunteer to help an
elderly neighbor — are usually posted into unstructured spaces: WhatsApp
groups, Facebook posts, word of mouth. These channels have no urgency
signal, no categorization, and no way to systematically connect a request
to an available, appropriate helper. A critical request (someone needing
blood tonight) can sit unseen under dozens of unrelated messages, while a
willing helper scrolling the same group has no efficient way to find where
they're actually needed.

**Who it affects:** anyone relying on informal community networks for urgent
or everyday needs — which, in many towns and neighborhoods, is the primary
safety net outside formal institutions (hospitals, NGOs, government aid).
It disproportionately affects people without the time or social capital to
broadcast a request widely and follow up on it themselves.

**Why existing solutions fall short:**
- General-purpose group chats have no structure — no category, no urgency,
  no matching.
- Formal NGO/government channels are often slow, geographically limited, or
  require paperwork unsuited to urgent needs (e.g. same-day blood donor).
- Existing "volunteer matching" apps that do exist tend to be
  organization-specific (tied to one NGO) rather than open community
  platforms anyone can post to or help on.

## Our AI approach

HelpHub AI takes a free-text request exactly as a person would type it into
a group chat, and runs it through a single structured AI call that returns:

1. **Category** — one of 10 request types (blood donor, food, books/education,
   transport, shelter, medical supplies, volunteer support, emotional
   support, financial assistance, other), with a confidence score so
   low-confidence classifications get flagged rather than silently guessed.
2. **Urgency tier** — critical / high / medium / low, based on the actual
   language of the request (not just keyword spotting — the model reasons
   about what "needed by when" implies), plus a one-line justification so
   the reasoning isn't a black box to the requester or to volunteers.
3. **Summary** — a short, factual, scannable version of the request a
   volunteer can read in five seconds, explicitly instructed not to invent
   details the requester didn't state.
4. **Emergency flag** — if the request looks like an acute medical
   emergency, the app immediately tells the person this is a community
   matcher, not emergency dispatch, and to contact local emergency services.

The AI's classification is then used to filter and rank a helper pool: hard
filter by category, soft-rank by location match, availability, and past
reliability, with special handling for blood-type compatibility on donor
requests.

**Transparency by design:** the system never hides how a decision was made.
The UI shows the urgency reasoning, whether the classification came from the
live LLM or the deterministic fallback engine, and lets requesters manually
override the AI's category choice if it got it wrong.

## Impact

By replacing an unstructured chat feed with automatic triage and matching,
HelpHub AI turns "post and hope someone sees it" into a system where the
most urgent, well-matched requests reliably surface to the right helpers
first — the same principle a hospital triage board uses, applied to a
neighborhood.

## Scope for this submission

This is a working end-to-end prototype: request intake, AI-based
category/urgency/summary generation, a seeded helper directory, and live
matching — all deployed and testable by a new user with no login required.
Identity verification, notifications, and abuse moderation are documented in
the README as the clear next priorities for a production version, rather
than silently omitted.
