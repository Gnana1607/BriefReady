# BriefReady v11.8.1 — final Round 3 candidate: evidence review, client clarification portal and persistent workspaces

**Positioning:** The evidence-to-agreement workspace for freelance software projects.

BriefReady turns an informal client request into reviewable requirements, preserves the exact source evidence, surfaces unresolved decisions, records client clarifications, and compares later requests with an approved scope baseline.

This is a hackathon prototype. It is not a legal contract service, a production multi-tenant SaaS, or an autonomous requirements authority.

## Round 3 improvements

### 1. Evidence support review

- Requirement wording is separated from the original client evidence quote. A separate requirement type identifies objectives, functional requirements, non-functional requirements and constraints.
- Compound client statements are decomposed into smaller, reviewable requirement candidates where supported by explicit parsing rules.
- The lexical audit checks whether the source quote exists and whether key terms overlap. It explicitly does **not** claim semantic entailment.
- Each requirement has a separate human evidence-support decision: `Directly supported`, `Partially supported`, `Inferred`, `Unsupported`, `Contradicted`, or `Pending human review`.
- Review notes and accepted clarification evidence are retained separately from the original request.
- Optional automated semantic review can be configured through an OpenAI-compatible provider. It is off unless a provider is configured. Manual evidence review works without an external API.

### 2. Multi-turn clarification lifecycle

- Initial clarification prompts are filtered against the selected domain and actual request cues.
- Questions are linked to relevant requirement IDs where the rule set can make a defensible link.
- Clients can answer open questions through a project-scoped, seven-day invitation link. The link exposes only open questions, stores only a hash of its random token, and is revoked when a replacement link is generated.
- Client submissions are stored separately and must be reviewed by the project owner before they are integrated into the requirement history.
- Client answers are stored as timestamped rounds with reviewer decisions.
- An accepted answer is attached to linked requirements as separate clarification evidence, marks them `Clarified by client`, and resets both the evidence-support decision and requirement approval to pending so the revised evidence set must be reviewed again.
- Rule-based follow-up suggestions can be added to the clarification queue after review. Suggestions are never sent automatically.
- Rejected or still-pending answers do not trigger follow-up suggestions.

### 3. Persistent public demo workspace

- No account, login, signup, OTP, or Terms & Conditions step is required to evaluate the application.
- All visitors share the public demo workspace (owner ID `0`); projects and submitted client responses are visible to anyone who can access the public app.
- SQLite is used for local persistence. PostgreSQL can be configured through `DATABASE_URL`; hosted database availability and persistence must be verified in the deployed environment.
- Use synthetic demonstration data only. Do not enter passwords, payment details, personal information, or confidential client information.

## Additional quality controls

- Dependency and conflict checks use phrase-boundary matching and preserve requirement IDs.
- A dependency is not flagged as missing when its prerequisite is already present in the same requirement.
- The readiness panel is an eight-dimension definition-completion checklist, not a prediction of project success. Non-applicable sections are excluded from the score.
- Excel and JSON exports preserve evidence review decisions, review flags, clarification history, linked requirements, and workspace data.
- ScopeGuard baselines retain the source quote, human evidence-support decision, reviewer rationale and accepted clarification evidence for each approved item.
- The app warns when approved scope items are not marked `Directly supported`; the baseline retains the actual review state rather than hiding it.

## Run on Windows CMD

The Python executable path below matches the environment verified during this project handoff. If it changes on another machine, verify the actual path before running commands.

```cmd
C:\Python\python.exe --version
C:\Python\python.exe -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

No account setup is required. The default database is stored outside the project folder in `%LOCALAPPDATA%\BriefReady\briefready.db` on Windows (or `~/.local/share/BriefReady/briefready.db` on Linux/macOS). This avoids placing the live SQLite database inside a OneDrive-synced project folder. To override it, set `BRIEFREADY_DB_PATH` before starting the app. All visitors share the same demo workspace; use synthetic data only.

## Streamlit Community Cloud secrets

Add the following to the app's Settings → Secrets panel (replace the database URL and judge credentials with your own values; do not commit this file):

```toml
DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@HOST/DATABASE?sslmode=require"
```

The application reads `st.secrets` before initializing the database. Explicit process environment variables take precedence. The sidebar displays the active storage backend (`PostgreSQL` or `SQLite`); after redeploying, confirm the intended backend is active. Public visitors share the same workspace, including when PostgreSQL is configured.

## Optional automated semantic review

Manual evidence review is available without a model API. If an OpenAI-compatible provider is deliberately configured, set:

- `BRIEFREADY_LLM_BASE_URL`
- `BRIEFREADY_LLM_API_KEY`
- `BRIEFREADY_LLM_MODEL`

Do not put API keys in source code, screenshots, exports, or a public repository. No external semantic-review call is made when these variables are absent.

## Tests

Run from the project folder:

```cmd
.venv\Scripts\python.exe -m pytest -q
```

The included test suite covers extraction, evidence traceability, clarification history, adaptive follow-ups, dependencies, conflicts, readiness scoring, exports, ScopeGuard, persistence, and owner isolation. A GitHub Actions workflow in `.github/workflows/tests.yml` runs syntax compilation and the test suite on pushes to `main` and pull requests.

## Known limitations

- The no-API evidence path is human-in-the-loop, not an automated natural-language inference model. Lexical matching is never described as semantic proof.
- Extraction and clarification rules are deterministic heuristics. They require domain-specific validation and will not handle every writing style.
- Dependency/conflict rules cover a finite set of patterns; absence of a warning is not proof that no dependency or contradiction exists.
- SQLite is suitable for local demonstration, not concurrent multi-instance hosting. PostgreSQL configuration is provided but must be deployment-tested separately.
- No independent client signature, payment processing, invoice, email ingestion, delivery-evidence verification, or legally binding agreement workflow is included.
- Manual browser testing on the target Windows machine remains necessary after installation.

## Research

See [`docs/RESEARCH_AND_VALIDATION.md`](docs/RESEARCH_AND_VALIDATION.md) for the competitor scan, hackathon winner patterns, public user feedback, research literature, product positioning, and evidence limitations.

## v11.8.1 final Round 3 candidate

The v11.8.1 release adds a client-facing clarification portal: project owners save a workspace and generate a short-lived, revocable link; clients answer only open questions; owners review and integrate submissions into the traceable answer history. Client links do not expose the project workspace or reviewer decisions. The v11.7 Export 8 parser and triage fixes are retained. The exact Export 8 request is replayed through analysis, brief generation and JSON/Excel export. Current automated results and outstanding deployment checks are recorded in `TEST_RESULTS.txt` and `FINAL_BUILD_VERIFICATION.txt`.

## Earlier release history

See `RELEASE_NOTES_v11_4.md` for the R1 evidence-matching improvement, `RELEASE_NOTES_v11_5.md` for workflow hardening, `RELEASE_NOTES_v11_6.md` for earlier extraction corrections, and `RELEASE_NOTES_v11_6_1.md` for generated-brief synchronization and clarification consistency fixes. The original lexical score and status are preserved; a separate objective-level contextual heuristic explains the project objective without claiming semantic entailment. The Evidence Audit also surfaces human-review consistency flags, and ScopeGuard retains evidence-review context in its baseline.

Earlier Round 3 extraction and export corrections are documented in `RELEASE_NOTES_v11_3.md`.
