# R1 Evidence Matching Improvement

## What changed

- Preserved the existing lexical evidence audit and its thresholds unchanged.
- Added a separate, rule-based `objective_context_*` assessment for requirements classified as `Project objective`.
- The contextual assessment recognizes a narrow set of project-creation verbs (for example, `build` and `deliver`), the `e-commerce` compound, and common deliverable types.
- Added the contextual assessment to the Evidence Audit table in the Streamlit interface.
- Kept `semantic_entailment_verified` false. Contextual alignment is not semantic entailment and does not approve a requirement.
- Contextual alignment is not assessed when the quote is invalid, negation differs, or the requirement is not a project objective.

## R1 result against the supplied reviewed export

- Exact quote exists: `true`
- Original lexical coverage: `0.25`
- Original lexical status: `Weak lexical match`
- Objective contextual coverage: `1.0`
- Objective contextual status: `Strong objective-level alignment`
- Matched concepts: project creation intent (`build` ↔ `deliver`), `e-commerce`, `website`
- Semantic entailment verified: `false`

The lexical score and status are intentionally unchanged. The new contextual result explains why the project objective aligns with the client's stated intent without presenting that heuristic as semantic proof.

## Verification

- Full test suite: 50 passed (including the workspace-export propagation regression test).
- Python syntax compilation: `app.py`, `briefready_engine.py`, and `briefready_workspace.py` passed.
- Verified both `analyse_request()` and `build_workspace()` propagate the R1 contextual audit.
- Browser acceptance testing and live PostgreSQL integration were not performed as part of this change.
