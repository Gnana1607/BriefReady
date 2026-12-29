# BriefReady v11.2 — Round 3 validation build

## Core corrections
- Reworked candidate extraction to split customer workflows and admin CRUD actions into smaller requirements while preserving exact source sentences as evidence.
- Fixed false project-constraint classification caused by matching the substring `by ` in phrases such as `search by category`.
- Added a separate requirement-type field (project objective, functional requirement, non-functional requirement, business rule, project constraint, needs review).
- Tightened clarification relevance and linked prompts to relevant requirement IDs.
- Added human evidence-support decisions and notes separate from requirement approval; accepted clarification evidence remains separate from original source evidence.
- Accepted client answers now update linked requirement state and force renewed review; adaptive follow-ups are reviewer-added, never auto-sent.
- Improved dependency/conflict matching, actual-ID preservation and same-requirement prerequisite handling.
- Readiness checklist excludes non-applicable sections rather than inflating the score.
- Authentication is enabled by default; local SQLite data is stored in the user's application-data directory, not in the project folder.

## Verification
- 40 automated tests passed.
- Python syntax compilation passed.
- JSON and Excel export round-trip checks passed.
- Live Streamlit browser smoke test and live PostgreSQL deployment test remain manual acceptance tasks.

## Scope and limitations
- No-API evidence support is human-in-the-loop. Lexical checks do not prove semantic entailment.
- Optional automated semantic review requires a deliberately configured OpenAI-compatible provider.
- Rule-based extraction, clarification, dependency and conflict checks are not exhaustive.
