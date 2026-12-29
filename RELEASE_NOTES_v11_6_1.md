# BriefReady v11.6.1 — generated brief synchronization and clarification consistency

## Defects addressed from the first real clarification export

- An accepted clarification with status `Resolved` and reviewer decision `Accepted` is no longer repeated under **Missing Decisions / Questions for the Client**.
- Requirements classified as `Clarified by client` remain visible in the dedicated re-review section even when their evidence-support decision is `Inferred`, `Unsupported`, or `Contradicted`. Such items also remain visible in the human-review section so their evidence risk is not hidden.
- The project brief now refreshes automatically when its generated content changes and the user has not manually edited it.
- Manual edits are preserved. If structured review data changes after manual edits, the app tells the user that the generated brief is stale and provides the existing explicit regenerate action.
- Restored briefs from older saved workspaces are treated as user-owned text until the user explicitly regenerates them; they are not silently overwritten.
- Requirement approval remains separate from clarification acceptance. An accepted clarification does not approve its linked requirement; the requirement remains `Pending` until separately reviewed.

## Regression verification

- Added tests for accepted/resolved clarification filtering, visibility of clarified requirements with evidence-review flags, and generated-brief synchronization without overwriting manual edits.
- Replayed the actual `BriefReady_Reviewed_Export (7).json` through the updated brief renderer. Verified that R15 appears under client-clarified requirements with its accepted Razorpay/COD clarification evidence, Q1 is absent from missing decisions, Q2 remains listed, and R15 remains pending approval.
- Automated test suite: 69 passed.
- Python compilation: passed.
- ZIP integrity: verified after packaging.

## Still requires user-side verification

- Streamlit browser smoke test and complete Q2–Q4 clarification workflow.
- Live PostgreSQL, hosted persistence, concurrent-user behaviour, and restart/redeploy persistence.
- Public deployment availability/parity.

This is a local candidate only. It has not been published or redeployed. Obtain the user's explicit approval before any deployment action.
