# BriefReady v11.6 — Round 3 extraction accuracy and finalization

## Why this release exists

This release fixes defects reproduced from the first real e-commerce test export. It is an additive correction to v11.5 and retains the existing evidence-review, multi-turn clarification, owner-scoped persistence, and ScopeGuard workflows.

## Extraction corrections

- Capability lists introduced by “the platform/system/website should support” are decomposed into individual functional requirement candidates while retaining the full original source sentence as the evidence quote.
- Coordinated search/filter wording now preserves the shared object: “search and filter products by category” produces a search-products candidate and a category-filter candidate.
- Compound order outcomes are separated: order confirmation and order tracking become distinct functional candidates.
- Admin CRUD wording preserves its shared object: “add, edit, and remove products” produces complete add/edit/remove product requirements.
- Short quality-attribute lists such as easy navigation, security, and reliability are separated into individual non-functional candidates for review.
- Analyzer instructions beginning with “Please analyze/review/identify/highlight/extract/generate this request/brief/requirements” are excluded from product requirement candidates. The original client request remains preserved in the brief.
- Budget/deadline statements are excluded from fulfilment dependency detection, preventing “delivery timeline” from being mistaken for a shipping requirement.
- These rules are deterministic, narrow parsing heuristics. They do not claim general language understanding or semantic entailment.

## Regression test against the supplied export

The actual request from `BriefReady_Reviewed_Export (4).json` was re-analysed with the updated engine:

- 28 requirement candidates: 1 project objective, 22 functional requirements, 4 non-functional requirements, and 1 project constraint.
- 4 domain-specific clarification questions.
- 10 suggested deliverables.
- No candidate is generated from the final analyzer instruction.
- Admin add/edit/remove candidates retain the object “products”.
- Original evidence quotes remain exact substrings of the original request.
- No fulfilment dependency is generated from the budget/timeline statement.

## Verification on 29 December 2026

- Automated test suite: 66 passed.
- Core-module statement coverage: 89% overall (engine 88%, workspace 92%, store 89%, ScopeGuard 87%).
- Python compilation: passed for the application and core modules.
- ZIP integrity: verified after packaging.

## Remaining manual verification

- Streamlit browser smoke test was not run in this isolated build environment because Streamlit is not installed here.
- Live PostgreSQL integration, hosted persistence, concurrent-user behaviour, and restart/redeploy persistence were not tested against a live deployment.
- Public deployment availability was not independently verified.

Do not describe the hosted application as fully verified until the target-browser acceptance checklist is completed. Publishing/redeployment remains a separate action requiring the user's approval.
