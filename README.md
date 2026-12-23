# BriefReady — v11.1 ScopeGuard hardening

BriefReady converts informal client requests into evidence-linked, human-reviewed project briefs. ScopeGuard adds a reviewable comparison of later client messages against an approved scope baseline. It is a lexical triage aid; all decisions require human validation.

See `RELEASE_NOTES_v11.md` and `ACCEPTANCE_TESTS.md` for the v11.1 changes and validation checklist.

# BriefReady v11 — Evidence-Grounded Project Scoping + ScopeGuard

BriefReady helps freelancers and small teams turn informal client requests into evidence-linked, human-reviewed project scopes. **ScopeGuard** extends the workflow by comparing later client messages against an explicitly approved scope baseline and recording human decisions about proposed changes.

## Run locally (Windows PowerShell)

Python 3.11 is recommended. From this project directory:

```powershell
& "C:\Python\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Replace `C:\Python\python.exe` with your installed Python executable if different. Open the local URL printed by Streamlit, normally `http://localhost:8501`.

## What is implemented

1. Paste an original client request and choose a project domain.
2. Extract editable candidate requirements and preserve source wording.
3. Classify candidates and flag ambiguity cues for human review.
4. Audit exact quote presence, lexical overlap and possible negation mismatch.
5. Generate domain-specific clarification questions; record answers and reviewer decisions.
6. Edit deliverables, project summary, scope, acceptance criteria, assumptions and consolidated brief.
7. Review transparent dependency/conflict heuristics and a checklist-completion indicator.
8. Save/load complete workspace snapshots in SQLite; export Excel and structured JSON.
9. **ScopeGuard:** create a baseline only from explicitly approved requirements; compare subsequent client messages against that baseline; review possible additions, modifications and removals; record decisions and maintain a versioned change history.

## ScopeGuard workflow

- In the Requirements tab, explicitly mark the requirements that have been agreed as **Approved**.
- Open ScopeGuard and create a baseline from those approved rows.
- Paste a later client message or change request and select **Compare with agreed scope**.
- Inspect each candidate classification, baseline match, similarity signal and potential impact flag.
- Choose a human decision: Pending, Accept as new scope, Treat as clarification, Reject or Remove from scope. Add reviewer notes where useful.
- Select **Record reviewed decisions**. The baseline changes only for explicitly accepted additions/modifications or explicitly approved removals. The decision set is appended to the history and the baseline version advances.

ScopeGuard is intentionally conservative. It uses sentence splitting, token overlap, string similarity and transparent keyword cues. These are triage signals, not semantic understanding. It may miss paraphrases, split clauses imperfectly or flag false positives. It does not infer client intent, decide whether a change is contractually in scope, or calculate price/delivery impact. Human review with the client is mandatory. Pending, rejected and clarification-only items do not alter the baseline.

## What the system does not claim

- "Explicitly stated" means the wording appears in the request; it does not mean approved, complete, feasible or correct.
- Exact quote presence and lexical overlap do not prove semantic entailment.
- Ambiguity cues, dependency/conflict checks and ScopeGuard comparisons are advisory heuristics.
- The included TF-IDF ambiguity baseline was developed on formal requirements and user stories, not validated as a production classifier for informal client messages.
- The readiness percentage is a checklist-completion indicator, not a prediction of project success.
- ScopeGuard does not prevent scope creep; it helps identify and document potential changes for review.
- No automatic budget, cost or schedule estimates are produced.
- Optional external LLM extraction is off by default and requires an OpenAI-compatible endpoint and credentials. The deterministic workflow works without an API key.

## Persistence and deployment boundaries

SQLite is suitable for a single-instance prototype/demo. The app does not provide authentication, role-based access, multi-tenant isolation, managed backups or production privacy controls. Do not use it for confidential client material or describe it as production-ready multi-user software. Streamlit Community Cloud local files may not provide durable persistence across restarts/redeployments. A production deployment should use managed PostgreSQL, authentication/authorisation, encryption, retention/deletion controls, audit logging and backups.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest -q
```

Tests cover request analysis, source evidence checks, workspace construction, SQLite save/load/update/delete, Excel/JSON exports and ScopeGuard baseline/comparison/decision behaviour.

## Optional LLM configuration

Set these environment variables where Streamlit runs:

- `BRIEFREADY_LLM_BASE_URL`
- `BRIEFREADY_LLM_API_KEY`
- `BRIEFREADY_LLM_MODEL`

No credentials are bundled. Review provider retention, privacy, cost and data-processing terms before sending client requests.
