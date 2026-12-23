# BriefReady v11.1 — ScopeGuard hardening

## Product update
BriefReady extends its evidence-linked requirements clarification workflow with ScopeGuard: a human-reviewed comparison between later client messages and an approved scope baseline.

## v11.1 reliability corrections
- Baseline mutations now target stable baseline IDs rather than list positions.
- Removal decisions are accepted only for explicitly classified, specifically matched removal candidates.
- A removal request that cannot be matched safely remains unresolved and cannot alter the baseline.
- Conflicting decisions against the same baseline item are rejected.
- Stale comparisons are rejected if the baseline version has changed since analysis.
- Multi-item removal requests are split into separate candidates where the wording is sufficiently clear.
- New baseline IDs are generated without reusing existing numeric IDs.
- Baseline version increments only when the agreed scope actually changes.

## Important limitations
ScopeGuard uses deterministic lexical similarity and keyword cues. It is a triage aid, not semantic understanding. It can miss paraphrases and can flag false positives. All decisions require human/client review. It does not estimate cost or delivery dates, establish legal agreement, or guarantee prevention of scope creep.

## Validation
The automated suite includes the original BriefReady tests plus additional ScopeGuard hardening tests. Browser-level acceptance testing is still required on the target deployment before describing the release as fully verified.
