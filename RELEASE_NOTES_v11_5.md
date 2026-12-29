# BriefReady v11.5 — Round 3 finalization and workflow hardening

## Purpose

This release continues the original BriefReady Round 2 / Round 3 codebase. It preserves the three Round 2 commitments: evidence-grounded validation, end-to-end multi-turn clarification, and secure persistent workspaces. It does not replace the product concept or remove existing workflows.

## Evidence validation and traceability

- The Evidence Audit view now shows the human support decision, reviewer rationale, and a consistency flag alongside exact-quote, lexical, negation, and project-objective contextual signals.
- The flag surfaces invalid source quotes, negation mismatches, pending human review, weak wording overlap behind a `Directly supported` decision, and the distinction between original evidence and accepted clarification evidence.
- The same review fields are included in saved workspace evidence-audit records and JSON/Excel exports.
- ScopeGuard baselines now retain the original evidence quote, evidence-support decision, review notes, and accepted clarification evidence for every approved item.
- The ScopeGuard screen warns when approved requirements are not marked `Directly supported`; it does not silently hide those review states.
- No external API is required for the default evidence-review workflow. Any optional model output remains advisory and never auto-approves a requirement.

## Multi-turn clarification reliability

- Rejected client responses now retain the explicit `Rejected` clarification status instead of being mislabeled `Answered`.
- Stable requirement and question IDs are protected in the editors. Newly added or duplicate-ID rows receive unique sequential IDs so requirement links and response histories remain addressable.
- An intentionally empty requirement or clarification list is preserved instead of being repopulated with generated defaults.
- Clarification links to deleted/nonexistent requirement IDs are surfaced for reviewer correction.
- Legacy single-answer clarification records are migrated into a history entry without inventing a timestamp.

## Workspace and persistence hardening

- Changing either the original request or project domain invalidates the previous analysis and disables save/export until the request is re-analysed.
- Shared judge-account bootstrap is cached per Streamlit session to avoid repeating password hashing on every rerun.
- Sign-out clears the complete in-memory workspace so a second account using the same browser session cannot see the previous account's unsaved data.
- Authentication cannot be disabled when PostgreSQL is configured.
- Legacy workspace rows receive safe review defaults when opened by the current UI.
- Additive database migrations now cover both SQLite and PostgreSQL for `owner_id` and `schema_version` columns.
- Legacy unowned projects are preserved under owner `0`; they are not silently assigned to the first authenticated account.
- PostgreSQL inserts use `RETURNING id` to avoid retrieving inserted IDs through a timestamp-based lookup under concurrent saves.
- Attempts to update a project ID owned by another account now fail instead of silently creating a second project.
- The packaged ambiguity model dependency is pinned to scikit-learn 1.8.0, the version used to load and verify the bundled model in the build environment.

## Verification on 29 December 2026

- Automated tests: 65 passed.
- Core-module statement coverage: 88% across `briefready_engine.py`, `briefready_workspace.py`, `briefready_store.py`, and `scopeguard.py`.
- Python syntax compilation: passed for the application and all core modules.
- Bundled ambiguity model: loaded successfully and used in a full e-commerce analysis.
- Supplied e-commerce request: 20 requirement candidates, 4 clarification questions, and 11 suggested deliverables.
- R1: exact quote exists; legacy lexical coverage remains 0.25 / `Weak lexical match`; objective contextual coverage is 1.0 / `Strong objective-level alignment`; semantic entailment remains unverified; human support decision remains pending in the supplied export.
- JSON and Excel export generation, SQLite ownership isolation, additive SQLite schema migration, and cross-owner save rejection: covered by automated tests.
- Legacy clarification-history preservation, missing-link detection, and stable editor IDs: covered by automated tests.
- Final v11.5 candidate ZIP: archive integrity passed after packaging.

## Not verified in this build environment

- Streamlit browser smoke test: Streamlit is not installed in the isolated build environment, and package installation could not reach the package index.
- Live PostgreSQL integration, concurrent-user behaviour, and persistence across hosted restarts: not run against a live deployment.
- Public deployment availability and deployment parity: not independently confirmed.

Complete `ACCEPTANCE_TESTS.md` on the target deployment before describing the hosted application as fully verified.
