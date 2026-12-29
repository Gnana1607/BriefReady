# BriefReady v11.4 — Round 3 evidence-context alignment

## Purpose

This release continues the Round 2 BriefReady codebase and the v11.3 Round 3 export-consistency build. It does not replace the product concept or remove existing workflows.

## R1 evidence-matching improvement

- Preserved the legacy exact-quote check, lexical coverage calculation, thresholds, and audit status.
- Added a separate, narrow contextual-alignment heuristic for `Project objective` requirements.
- Normalized a limited set of project-creation verbs and deliverable concepts (including e-commerce and website/application/platform types).
- Displayed the contextual result separately in the Evidence Audit tab and included it in saved workspace evidence-audit records and exports.
- Contextual alignment is not semantic entailment, client approval, or a substitute for human review.
- Invalid quotes and negation mismatches are not contextually assessed; non-objective requirements do not receive this heuristic.

## Regression coverage

- Added tests confirming the supplied R1-style objective can show strong objective-level alignment while retaining its original weak lexical result.
- Added tests for invalid evidence, negation mismatch, non-objective requirements, different deliverable types, and propagation into workspace export data.
- Existing extraction, clarification, persistence, owner-isolation, export, and ScopeGuard tests remain in the suite.

## Verification on 29 December 2026

- Automated tests: 50 passed.
- Python syntax compilation: passed for all application and core modules.
- ZIP integrity: passed.
- Targeted supplied-export check: 20 requirements, 4 clarification questions, 11 deliverables; R1 exact quote exists, lexical coverage remains 0.25 / `Weak lexical match`, contextual alignment is 1.0 / `Strong objective-level alignment`, and semantic entailment remains unverified.

## Not verified in this build environment

- Streamlit browser smoke test: Streamlit is not installed in the isolated build environment, and package installation could not reach the package index.
- Hosted PostgreSQL integration and concurrent-user behaviour: not run.
- Public deployment availability and durable hosted storage: not independently confirmed.

Complete the manual steps in `ACCEPTANCE_TESTS.md` on the actual deployment before describing the hosted application as fully verified.
