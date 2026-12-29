# BriefReady v11.8 — client-facing clarification and final Round 3 hardening

Build date: 29 December 2026

## Why this release exists

The Round 2 commitment says clients should be able to respond to clarification questions, with answers mapped to requirements and decisions preserved. Earlier builds allowed the freelancer to type the client's answer into the owner workspace but did not provide a client-facing response path. v11.8 closes that workflow gap.

## Client-facing clarification portal

- Project owners can save a workspace and generate a seven-day client response link.
- The invitation uses a cryptographically random bearer token; only its SHA-256 digest is stored.
- A replacement link revokes previous active links for the same project.
- The client view exposes only included, unresolved clarification questions and does not expose the original brief, requirement table, evidence audit, private workspace list or reviewer decisions.
- Client submissions are stored separately and remain pending until the owner reviews them.
- The owner can accept, request follow-up or reject a response.
- Accepted answers are appended to the clarification history, attached as separate clarification evidence to linked requirements, and reset affected evidence-support and requirement approval decisions to Pending.
- The original client source quote is never overwritten.
- The full workspace is saved before a client response is marked integrated.

## Persistence and CI hardening

- Schema version increased to 4.
- Added `client_invites` and `client_responses` tables, compatible with SQLite and PostgreSQL identity columns.
- Added tests for token hashing, question scoping, invalid question rejection, link replacement/revocation, expiry, response persistence and integration state.
- GitHub Actions now provisions PostgreSQL 16, waits for readiness, installs runtime/development requirements, compiles the application and runs the SQLite plus PostgreSQL integration suite.

## Retained v11.7 corrections

The exact Export 8 parser fixes remain in place: complete filter criteria, objective/customer-action decomposition, product and administrator actions, separated quality attributes, relevant clarification triage, dependency mapping and order deliverables.

## Verification status

- Local automated suite: 83 passed, 1 PostgreSQL integration test skipped because no PostgreSQL service was available locally.
- Python syntax compilation: passed.
- Streamlit browser acceptance: not run; Streamlit installation was blocked by unavailable package-index network access in the isolated environment.
- GitHub Actions PostgreSQL workflow: configured but not executed in the user's repository.
- Hosted PostgreSQL persistence, concurrency and restart/redeploy behavior: not verified.
- Public demo availability: independent check inconclusive.

## Product boundaries

- Default evidence validation is human-in-the-loop. Exact quote, lexical, negation and consistency signals assist review; they do not prove semantic entailment.
- Optional model-assisted semantic review requires explicit provider configuration, is advisory, and never auto-approves requirements.
- Client invitation URLs are bearer links. Anyone possessing a valid link can submit answers until expiry or replacement; share only with the intended client and do not request confidential data.
- PostgreSQL support is implemented and CI integration is configured, but hosted operational reliability must be tested before making production-grade claims.

This is the final local Round 3 candidate package. It has not been pushed, redeployed or submitted. Obtain explicit approval before publishing or submitting.


## v11.8.1 deployment configuration correction

Streamlit documentation states that top-level secrets are accessible through both `st.secrets` and environment variables. Added a defensive configuration adapter that loads `DATABASE_URL`, auth/demo settings and optional LLM settings from `st.secrets` before database initialization if an environment variable is absent. Explicit process environment variables take precedence. Added tests for secret loading and precedence. The sidebar now displays the active backend (`PostgreSQL` or `SQLite`) without exposing connection details. Added regression tests cover secret loading, environment precedence and backend display logic.
