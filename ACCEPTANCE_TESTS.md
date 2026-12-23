# BriefReady v11.1 acceptance checklist

## Existing workflow
- [ ] Analyse a fresh client request.
- [ ] Edit candidate requirement wording and source evidence.
- [ ] Confirm evidence audit distinguishes exact quote presence from semantic support.
- [ ] Edit clarification questions and record client answers.
- [ ] Edit deliverables, brief, scope and acceptance criteria.
- [ ] Save, refresh and load the workspace.
- [ ] Export Excel and JSON and verify both open.

## ScopeGuard
- [ ] Pending requirements cannot be included in a new baseline.
- [ ] Create a baseline from explicitly approved requirements.
- [ ] Compare a new message containing two additions; both should be surfaced separately.
- [ ] Compare a modification request and verify its proposed baseline match.
- [ ] Compare a removal request naming one baseline item; only that item should be offered for removal.
- [ ] Compare a removal request naming two baseline items; each should be surfaced separately.
- [ ] An unresolved removal request must not offer a baseline deletion.
- [ ] Confirm every classification is advisory and requires human review.
- [ ] Record Pending, Reject and Treat as clarification; confirm baseline wording/version does not change.
- [ ] Attempt Remove from scope on a non-removal candidate; confirm it is rejected.
- [ ] Attempt two conflicting decisions on the same baseline item; confirm they are rejected.
- [ ] Accept a new item; confirm it is added and the baseline version increments.
- [ ] Save, refresh and load; confirm baseline and history persist.
- [ ] Export Excel and JSON; confirm baseline and change history are present.

## Deployment limitations
- [ ] Use synthetic data for public demos.
- [ ] Do not claim durable Streamlit Community Cloud persistence across restarts unless persistent storage is configured.
- [ ] Do not describe the prototype as production-ready or as preventing scope creep.
