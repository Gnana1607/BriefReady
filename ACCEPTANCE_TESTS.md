# BriefReady Round 3 acceptance tests

## A. Evidence support review
1. Paste a client brief and analyse it.
2. Confirm compound statements are decomposed into smaller candidate requirements where supported by the parser.
3. Confirm each candidate retains the exact original sentence as its source quote.
4. Confirm requirement wording and evidence quote are separate fields.
5. Check requirement type (objective, functional, non-functional, business rule or constraint).
6. In the Requirements tab, set one item to `Directly supported`, one to `Partially supported`, one to `Inferred`, and one to `Unsupported`; add a reason to each.
7. Open Evidence review. Confirm lexical quote matching is displayed separately from the human support decision.
8. Confirm the Evidence review flag warns when a direct-support decision conflicts with an invalid quote, a negation mismatch, or very weak wording overlap.
9. Confirm unsupported/inferred/contradicted items appear under human review in the generated brief and are not silently represented as client-confirmed.
10. Do not configure an LLM provider for the default demo. Confirm manual evidence review works without an API. If an optional provider is configured, verify its result is advisory and never auto-approves a requirement.

## B. Multi-turn clarification
1. Confirm initial questions are relevant to the submitted brief and have linked requirement IDs.
2. Record an answer such as `UPI and debit cards`.
3. Mark the response `Accepted` and record reviewer notes.
4. Confirm the answer appears in the question's answer history with its round number and timestamp.
5. Confirm linked requirements become `Clarified by client`, receive a separate clarification-evidence entry, and reset both evidence-support review and requirement approval to pending.
6. Confirm the original client evidence quote is unchanged.
7. Confirm a payment follow-up is suggested, linked to the same requirements, and not sent automatically.
8. Add the follow-up to the clarification queue, then record a second response. Confirm the first response remains in history.
9. Mark an answer `Rejected`; confirm its status is `Rejected`, it does not generate adaptive follow-up suggestions, and it does not alter linked requirements.

## C. Client-facing clarification portal
1. Save a workspace with at least two open clarification questions and one resolved question.
2. Generate a client answer link. Confirm the expiry is seven days and a new link revokes the previous link.
3. Open the link in a separate private browser session without signing in.
4. Confirm the client sees only included, unresolved questions—not the original brief, requirement table, evidence review, workspace list or reviewer decisions.
5. Submit an answer. Confirm the owner account sees it in the pending client-submission review area.
6. Accept the response. Confirm the answer is appended to the question history, attached as separate clarification evidence to linked requirements, and both requirement evidence review and approval reset to Pending.
7. Confirm the original source quote is unchanged and the complete workspace is saved before the response is marked integrated.
8. Submit another answer and mark it Needs follow-up; confirm it remains unresolved and can produce a reviewer-approved follow-up suggestion.
9. Submit another answer and reject it; confirm it is retained in history but does not change linked requirements.
10. Generate a replacement link or wait for expiry and confirm the previous link cannot be used. Confirm an answer cannot be submitted against a question that is no longer open.
11. Delete the project and confirm its client invitation records and submitted answers are deleted with it.

## D. Persistent public demo workspace
Local SQLite:
1. Open the app in a fresh browser session; confirm the workspace opens directly without login or signup.
2. Save a workspace containing requirement decisions, evidence notes, clarification history and a ScopeGuard baseline.
3. Refresh the browser; confirm the saved workspace remains available in the shared workspace list.
4. Confirm the app identifies the shared-workspace model in its documentation and never implies that projects are private to individual visitors.

Hosted PostgreSQL (`DATABASE_URL` configured):
1. Confirm the deployed app opens directly without login or signup.
2. Save a synthetic demo workspace, restart/redeploy, and confirm records persist.
3. Test concurrent saves and reloads. This is a deployment acceptance task, not covered by the local SQLite suite.

**Privacy boundary:** all public visitors share owner ID `0` and can access the same demo projects and responses. Never use confidential or personal data in this deployment.

## E. ScopeGuard and exports
1. Approve only the requirements that have been reviewed.
2. Create a baseline from approved requirements.
3. Compare one in-scope change and one out-of-scope change.
4. Confirm the comparison cites the baseline items and leaves the final decision to a human.
5. Record a decision and confirm the decision log persists.
6. Export JSON and Excel; inspect that both include requirement types, source quotes, evidence-support decisions, clarification evidence, answer history and review decisions.

## F. Edge cases
- Empty request, empty evidence quote and a quote not present in the source.
- Duplicate account registration and incorrect password.
- Blank project title and blank original request.
- Repeated save, repeated response recording, empty clarification list and empty ScopeGuard baseline.
- Same-row dependency where prerequisite and dependent behavior are already stated together.
- Potential conflicts with token-boundary false-positive cases.
- Browser refresh after a saved workspace has been loaded.
- Change the project domain after analysis; confirm save/export are disabled until re-analysis.
- Add a requirement and clarification row; confirm stable unique IDs are assigned and existing links remain unchanged.
- Delete all clarification rows; confirm the empty list remains empty rather than restoring generated defaults.
- Open a legacy SQLite database; confirm old projects remain preserved under the unowned legacy owner and are not exposed to newly registered users.
- Sign out and sign in as another account in the same browser session; confirm the previous account's unsaved workspace is not visible.
- Load a legacy workspace with an old client answer; confirm the answer is retained in history and the UI states that its original timestamp is unavailable.
- Delete a requirement still referenced by a clarification; confirm the missing requirement ID is flagged for correction.
- Attempt to save using another account's project ID; confirm the update is rejected and no duplicate project is created.

## Automated suite
Run `python -m pytest -q`. The local suite covers deterministic analysis, evidence checks, clarification lifecycle, adaptive follow-ups, dependency/conflict checks, readiness scoring, exports, ScopeGuard, SQLite account ownership and client invite/response persistence. The live PostgreSQL test is skipped locally unless `BRIEFREADY_TEST_POSTGRES_URL` is set; GitHub Actions provisions PostgreSQL 16 for it. Target-browser and hosted deployment acceptance remain manual tasks.

## G. v11.4 project-objective context alignment
1. Analyse the supplied e-commerce request used in the Round 3 export.
2. Open Evidence. For R1, confirm the exact source quote exists.
3. Confirm the legacy lexical coverage remains 0.25 and the legacy status remains `Weak lexical match`.
4. Confirm the separate objective-level contextual result is `Strong objective-level alignment` and its explanation states that this is not semantic entailment.
5. Confirm a quote that is not an exact source excerpt is not contextually assessed.
6. Confirm a negation mismatch is not contextually assessed.
7. Confirm a functional requirement does not receive the project-objective contextual heuristic.
8. Save and export the workspace; confirm the contextual audit fields, human support decision, reviewer rationale and evidence-review flag appear in the Evidence Audit records and JSON/Excel exports.

## H. Public judge/demo access
1. Open the deployed URL in a fresh private/incognito browser session.
2. Confirm the main BriefReady workspace loads directly without login, signup, OTP or Terms & Conditions.
3. Confirm the UI or documentation clearly identifies the workspace as shared and warns users not to enter confidential data.
4. Save a synthetic project, refresh, and confirm it remains available in the shared workspace.

## I. v11.5 workflow hardening
1. Record a clarification response as `Rejected`; confirm the question status displays `Rejected` in the table and saved workspace.
2. Mark a requirement `Directly supported` while its quote is invalid or has very weak overlap; confirm Evidence Audit displays a consistency warning without changing the human decision automatically.
3. Create a ScopeGuard baseline from approved requirements; confirm each baseline item retains its source quote, evidence-support decision, review notes and accepted clarification evidence.
4. Confirm a warning appears if approved requirements are not marked `Directly supported`.
5. Change the request's domain after analysis; confirm the old analysis cannot be saved/exported until re-analysis.
6. Add dynamic requirement and question rows; confirm IDs are unique and stable.
7. Sign out, then sign in as a different account in the same browser session; confirm the previous workspace state is cleared.
8. Confirm legacy clarification answers remain in history without a fabricated timestamp.
