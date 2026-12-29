# Round 3 implementation and verification notes

## Promised improvements and current status

### 1. Semantic evidence validation — implemented as a human-in-the-loop workflow; automated mode optional

- Original client evidence is stored separately from normalized requirement wording.
- Lexical audit records exact quote presence, term overlap and negation mismatch.
- The UI makes clear that lexical overlap is not semantic entailment.
- Each requirement now has a human support decision and review-note field.
- Accepted clarification evidence is stored separately from the original quote.
- Optional OpenAI-compatible semantic review remains disabled unless configured. The default workflow does not call an external API.

**Honest limitation:** Without a configured semantic model, the application does not automatically prove entailment. It provides a traceable human review gate rather than mislabeling keyword overlap as semantic validation.

### 2. Multi-turn clarification loops — implemented

- Clarification prompts are filtered by request context and linked to relevant requirement IDs using explicit rules.
- Clients can submit answers through a project-scoped, seven-day invitation link. The link exposes only open questions, stores only a hash of its random token, and is revoked when a replacement link is generated.
- Client submissions are persisted separately and require owner review. Accepted answers are integrated into `answer_history` with round number, timestamp, reviewer decision, linked IDs and client-response reference.
- Client answers are appended to `answer_history` with round number, timestamp, reviewer decision and linked IDs.
- Accepted answers append a separate clarification-evidence record to linked requirements, change classification to `Clarified by client`, and reset both evidence-support review and requirement approval to `Pending`.
- Follow-up suggestions use reviewed answers, avoid already-asked questions and retain requirement links.
- Follow-up suggestions must be manually added to the queue; they are not sent automatically.

### 3. Secure persistent workspaces — implemented for local SQLite; hosted PostgreSQL needs deployment validation

- Authentication is enabled by default.
- Passwords use salted PBKDF2 hashes.
- Workspace read/write operations are owner-scoped.
- SQLite persistence is enabled locally in the user application-data directory (outside OneDrive/project folders); PostgreSQL is supported through `DATABASE_URL`.
- Owner isolation and password-storage behavior are covered by tests.

## Correctness fixes made during the review

- Fixed the `by ` substring classification bug that incorrectly marked “search by category” as a project constraint.
- The earlier v11.2 test fixture produced 16 candidates; the later supplied Round 3 e-commerce export and current v11.5 model-backed re-analysis produce 20 requirement candidates, including separate customer actions, admin CRUD actions, budget and timeline constraints.
- Kept the original full sentence as the exact evidence quote for each derived requirement.
- Fixed admin action parsing so “add, edit, and delete products” does not produce incomplete actions such as “add” with no object.
- Linked clarification prompts to narrower requirement sets rather than broad substring matches.
- Prevented a dependency warning when the prerequisite is already stated in the same requirement.
- Made dependency/conflict outputs use the actual requirement IDs.
- Prevented non-applicable checklist categories from inflating the completion score.
- Added explicit human evidence-support decisions and retained accepted clarification evidence separately.
- Deferred Streamlit editor-key resets until the next rerun, before widgets are instantiated.

## Verification

- Python syntax compilation: passed for modified modules.
- Automated test suite: 45 passed (v11.3).
- Targeted e-commerce request test: passed; 16 requirement candidates produced with exact source quotes and the expected clarification links.
- Export schema tests: passed.
- SQLite owner-isolation and password-hash tests: passed.
- Streamlit browser smoke test: not completed in the build container because Streamlit is not installed there. Run the packaged app on the target Windows device and complete the manual acceptance checklist.
- PostgreSQL live integration: not tested against a running PostgreSQL server.

## Do not overclaim

- This is not an automated semantic-entailment engine in no-API mode.
- Rule-based extraction and conflict/dependency detection are not exhaustive.
- The readiness score is a definition checklist, not a probability of project success.
- Owner-scoped local persistence is implemented; hosted multi-instance reliability requires deployment testing.

## v11.4 final-release addendum — 29 December 2026

The v11.3 verification above is historical. The final evidence-context alignment release is v11.4; its current automated result is **50 passed**, with syntax compilation passing for all application/core modules. See `RELEASE_NOTES_v11_4.md`, `TEST_RESULTS.txt` and `FINAL_BUILD_VERIFICATION.txt` for the authoritative final verification.

The v11.4 R1 change preserves the legacy lexical result (0.25 coverage, `Weak lexical match`) and adds a separate project-objective contextual alignment result (1.0, `Strong objective-level alignment`). This is not semantic entailment and does not change the human support or approval decision. The supplied export still has all 20 requirements pending human review and approval.

The isolated environment could not run Streamlit browser acceptance or live PostgreSQL integration. Those remain explicit deployment checks, not passed tests.


## v11.5 finalization addendum — 29 December 2026

- Added Evidence Audit consistency flags that connect the machine-readable quote/lexical/context signals with the separate human evidence-support decision and rationale.
- Preserved accepted clarification evidence as a separate source and included it in review flags and ScopeGuard baseline metadata.
- Fixed rejected clarification status, stable editor IDs, empty-list restoration behaviour, and analysis invalidation when the project domain changes.
- Hardened SQLite/PostgreSQL additive migrations and PostgreSQL inserted-ID retrieval.
- Pinned scikit-learn to 1.8.0 to match the bundled ambiguity model.
- Current verification: 65 tests passed; 88% core-module statement coverage; model-backed analysis passed; 20 requirements, 4 questions and 11 derived deliverables on the supplied e-commerce request.
- Accepted clarification also resets the evidence-support decision and appends a re-review note, preventing a previous direct-support decision from being carried forward without review.
- Additional hardening: sign-out clears in-memory workspace state; PostgreSQL requires authentication; legacy requirement/question rows are normalized; clarification IDs are stable; legacy answers are preserved without fake timestamps; missing requirement links are warned; cross-owner updates are rejected.
- Streamlit browser acceptance and live PostgreSQL deployment remain unverified and are explicitly listed in `ACCEPTANCE_TESTS.md`.


## v11.8 final candidate addendum — 29 December 2026

- Added a client-facing, project-scoped clarification portal. The owner saves a workspace and generates a seven-day link; the client can submit answers to included unresolved questions without accessing the private workspace.
- Invitation tokens are cryptographically random; only SHA-256 digests are stored. Creating a replacement link revokes the previous active link for that project.
- Client submissions are persisted separately. The owner accepts, requests follow-up or rejects each response. Accepted answers are appended to the question history, attached as separate evidence to linked requirements, and reset affected evidence-support and requirement-approval decisions to Pending.
- The full workspace is saved before the response is marked integrated. The original source quote remains unchanged.
- Schema version 4 adds `client_invites` and `client_responses` tables compatible with SQLite and PostgreSQL.
- Added local tests for token hashing, question scoping, invalid IDs, link replacement/revocation, expiry, response persistence and integration state.
- GitHub Actions now provisions PostgreSQL 16 and runs a service-backed PostgreSQL integration test. This workflow is configured but has not yet been executed in the user's repository; the PostgreSQL test is skipped in this local environment.
- Current local verification: 83 passed, 1 skipped; Python compilation passed. Streamlit browser testing and hosted PostgreSQL persistence/concurrency remain unverified.


## v11.8.1 deployment configuration correction — 29 December 2026

- Streamlit documents that top-level secrets are available through both `st.secrets` and environment variables. Added `briefready_config.py` as a defensive configuration adapter that loads database, auth, demo-account and optional LLM settings from `st.secrets` before database initialization if the environment does not already contain them. Explicit environment variables take precedence.
- Added tests for secret loading, environment precedence and blank/missing values.
- README now documents the Streamlit Cloud Secrets TOML needed to select managed PostgreSQL.
