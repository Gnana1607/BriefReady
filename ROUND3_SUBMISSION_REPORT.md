# BriefReady — CodeUnited India 2026, Round 3 Product Report

**Release:** v11.8.1 — final local Round 3 candidate  
**Team:** NewGenSeekers  
**Product:** BriefReady  
**Working demo URL:** https://briefready-codeunited.streamlit.app/  
**Public source repository:** https://github.com/Gnana1607/BriefReady  
**Build date:** 29 December 2026

## 1. Product and real-world problem

BriefReady is a human-in-the-loop, pre-contract requirements clarification workspace for freelance software developers and small development teams. A client often begins with an informal request that omits decisions about behavior, deliverables, constraints or acceptance. If those assumptions remain implicit, the client and developer can form different expectations, leading to rework, delay, unpaid work and scope disputes.

BriefReady turns the request into editable requirement candidates with source evidence, surfaces unanswered decisions, lets the client answer through a limited invitation link, preserves owner-reviewed decisions, and compares later requests with an explicitly approved scope baseline.

**Positioning:** a lightweight requirements-negotiation layer before a freelancer commits to scope, price or schedule. It is not a contract-signing service, payment platform, legal authority or autonomous requirements engine.

## 2. Research and product rationale

The research is a desk-research synthesis, not a representative market survey or product-market-fit study.

- Freelancer discussions describe vague briefs, missing details, repeated clarification, unclear exclusions and scope creep. Upwork guidance independently recommends documenting scope, deliverables, timelines, revision policies and written follow-ups. These signals support the problem's existence, not market size or willingness to pay.
- G2's Bonsai listing reports 4.3/5 from 101 reviews. Small-business reviewers value easy client-facing proposals/contracts and consolidated freelancer workflows; some note integration, customization or automation limitations. Bonsai is an adjacent operations suite, not a direct requirements-validation competitor.
- Official PayPal AI Hackathon winners offer useful judging patterns: Hold On keeps a human decision point after AI questioning; Handback gives both sides a shared evidence record; Hearsay records the provenance of information. These are award-winning adjacent examples, not direct requirements tools.
- Closer hackathon submissions include ClearDeal, Trato, TrustBroker AI, Scope Creep Sentinel, ScopeSignal and Freelance Flow. Their public Devpost pages show overlapping capabilities such as source-linked requirements, client invitations, scope-change review, measurable acceptance criteria and evidence history. They are cited as adjacent submissions, not as verified winners.
- Public posts also indicate a possible same-event naming/concept overlap: Team Madan 1.0, a CodeUnited India 2026 Round 3 finalist, says it is building a product named BriefReady. A separate Team Z repository describes another BriefReady submission to CodeWarriors India 2026, with client links, scope guard and change-order features. These public records do not establish award status or full feature parity, but they make uniqueness claims inappropriate.

**Product decision:** do not imitate payment escrow, marketplace matching, browser extensions or speculative effort pricing at the last minute. Focus on the pre-contract decision gap: what the client actually said, what remains unclear, which answer belongs to which requirement, and what the owner reviewed before updating the scope. The differentiator is disciplined traceability and owner-scoped persistence, not the product name or a larger feature list.

**Selected research references:** [Upwork freelancer-client communication guidance](https://www.upwork.com/resources/client-communication) · [G2 Bonsai freelancer reviews](https://www.g2.com/products/bonsai/reviews?page=9&qs=pros-and-cons) · [PayPal AI Hackathon winners](https://developer.paypal.com/community/blog/PayPal_AI_Hackathon_Winners/) · [CodeUnited India Round 3 judging criteria](https://unstop.com/hackathons/codeunited-india-national-hackathon-hackwithpune-1817749) · [ClearDeal](https://devpost.com/software/cleardeal) · [Trato](https://devpost.com/software/trato) · [TrustBroker AI](https://devpost.com/software/trustbroker-ai) · [Scope Creep Sentinel](https://devpost.com/software/scope-creep-sentinel) · [ScopeSignal](https://devpost.com/software/scopesignal) · [Freelance Flow](https://devpost.com/software/freelance-flow-k407wj) · [Team Z BriefReady repository](https://github.com/aryantyagi2211/briefready) · [Public Team Madan 1.0 finalist post](https://in.linkedin.com/in/anand-kumar-harijan-489654397).

Research sources and limitations are documented in `docs/RESEARCH_AND_VALIDATION.md`.

## 3. Round 2 commitments and Round 3 delivery

### Improvement 1 — Evidence support validation and traceability

Implemented:
- Requirement wording and original evidence quote are separate fields.
- Exact quote existence, lexical term overlap and negation mismatch are assessed independently.
- Human support decisions are distinct from requirement approval: Directly supported, Partially supported, Inferred, Unsupported, Contradicted or Pending human review.
- Review flags explain invalid source quotes, potential contradictions, weak overlap behind a direct-support decision, and unresolved human review.
- Accepted client clarification is stored as a separate evidence source; it does not overwrite the original client wording.
- ScopeGuard baselines preserve the source quote, human support decision, reviewer rationale and clarification evidence.
- An optional OpenAI-compatible model can provide an advisory semantic assessment when the operator deliberately configures a provider.

**Important boundary:** in the default no-API mode, the product does not automatically prove semantic entailment. Lexical and contextual heuristics are not semantic proof. A human must record the support decision and rationale. Optional model assessments are advisory and never auto-approve requirements. This boundary is explicit in the UI and exports.

### Improvement 2 — Client-facing multi-turn clarification

Implemented:
- Clarification questions are linked to the requirements they affect where the rule set can make a defensible link.
- The project owner can save a workspace and generate a seven-day client answer link.
- The link is project-scoped, uses a cryptographically random token, stores only the token hash, and exposes only included, unresolved clarification questions.
- Creating a replacement link revokes the prior link for that project; deleting a project removes its invitation and client-response records transactionally.
- Clients submit answers without signing in or accessing the private workspace.
- Submissions are stored separately until the owner accepts, requests follow-up or rejects them.
- Accepted answers are appended as timestamped rounds and attached to linked requirements as separate clarification evidence. The original source quote is preserved, and linked requirements return to pending evidence review and approval.
- Follow-up suggestions remain reviewer-controlled; rejected answers do not silently update requirements.

**Boundary:** the link is a bearer invitation—anyone possessing it can submit until expiry or replacement. It is not identity verification or a legal client signature. The owner retains the final review decision.

### Improvement 3 — Public persistent demo workspace

Implemented in the codebase:
- Authentication has been removed from the public judge/demo build. Visitors can open the workspace directly without login, signup, OTP or a Terms & Conditions step.
- All visitors share the public demo workspace (owner ID `0`) for project list, load, save, delete and client-response review.
- SQLite supports local persistence; PostgreSQL can be selected through `DATABASE_URL` for hosted persistence.
- Existing legacy unowned projects remain mapped to the shared demo workspace.
- A PostgreSQL service-backed integration test is configured in GitHub Actions but was skipped in this isolated environment because no PostgreSQL server was available.

**Boundary:** this is intentionally a shared public demonstration workspace, not private multi-tenant storage. Anyone who can access the public app can view and modify its demo projects. Use synthetic data only. Hosted persistence, concurrent-user behaviour and restart/redeploy durability must be verified against the actual configured database.

## 4. Main workflow

1. Evaluator opens BriefReady directly and creates a project in the shared public demo workspace.
2. Original client request is analysed into editable candidate requirements with exact source quotes.
3. Freelancer reviews requirement wording, evidence support, ambiguity and approval separately.
4. Relevant clarification questions are shared with the client through a limited link.
5. Client submits answers; freelancer reviews each response and decides whether to accept, request follow-up or reject.
6. Accepted answers are linked to requirements as new evidence and retained in the clarification history.
7. Freelancer completes the project brief, deliverables, scope, assumptions and acceptance criteria.
8. Approved requirements form the ScopeGuard baseline.
9. Later client messages are compared against the baseline; additions, modifications, clarifications and removals remain subject to human decisions.
10. The full workspace can be saved and exported to JSON or Excel.

## 5. Technical implementation

- **UI:** Streamlit multi-tab application.
- **Analysis:** deterministic Python requirement extraction, classification, evidence checks, clarification triage, dependency/conflict heuristics and deliverable suggestions.
- **Evidence review:** exact-source and lexical/negation checks, human support decisions, optional advisory OpenAI-compatible semantic review.
- **Clarification:** project-scoped client invite tokens, persistent client submissions, owner review, requirement-linked answer history.
- **Persistence:** SQLAlchemy with SQLite locally and PostgreSQL through `DATABASE_URL`; Streamlit Community Cloud secrets are read before database initialization as a defensive fallback; explicit environment variables take precedence. Streamlit also exposes top-level secrets as environment variables.
- **Access model:** public, unauthenticated shared demo workspace (owner ID `0`); no login or signup screen.
- **ScopeGuard:** advisory comparison against a human-approved baseline with versioned decisions.
- **Exports:** JSON and multi-sheet Excel workbook.

## 6. Verification

Local verification for v11.8.1:
- 85 automated tests passed; one PostgreSQL integration test was skipped because no live PostgreSQL service was available in the build environment.
- Python syntax compilation passed for application modules and tests.
- The v11.7 Export 8 e-commerce regression suite remains included and passing.
- New client portal tests cover token hashing, open-question scoping, invalid question rejection, link replacement/revocation, expiry, response persistence and owner integration state.
- New deployment configuration tests cover Streamlit Community Cloud secret loading, environment-variable precedence and active backend reporting. The sidebar displays only `PostgreSQL` or `SQLite`, never connection details.
- JSON round-trip and Excel workbook generation/integrity checks remain covered by the existing suite.
- A PostgreSQL 16 service and health check are configured in GitHub Actions; this CI workflow has not yet been executed in the user's repository.

Not verified here:
- Streamlit browser acceptance on the target Windows machine. Streamlit could not be installed in the isolated environment because package-index network access was unavailable.
- Live PostgreSQL CI execution or hosted database configuration.
- Hosted persistence after restart/redeploy and concurrent-user load.
- Independent availability/parity of the public demo URL. The URL could not be opened by the verification browser; this is not proof that the site is down, but it is not a successful availability check.

See `TEST_RESULTS.txt`, `FINAL_BUILD_VERIFICATION.txt` and `ACCEPTANCE_TESTS.md` for the exact status and remaining deployment checks.

## 7. Limitations and responsible claims

- Default evidence support is human-in-the-loop; automatic semantic entailment is not available without an explicitly configured model provider.
- Deterministic extraction, clarification linking, dependency/conflict checks and ScopeGuard are finite heuristics and can miss paraphrases or produce false positives.
- A client invite URL is a bearer link; share it only with the intended client and do not include confidential information in answers.
- The application does not provide e-signatures, invoicing, payments, legal contracts, email ingestion, effort/cost estimation or delivered-artifact acceptance testing.
- The definition checklist is not a prediction of project success.
- The public judge/demo workspace is shared by all visitors. Use synthetic data only; do not enter confidential client information.

## 8. Submission checklist

| Item | State | Required before submission |
|---|---|---|
| Source package | v11.8.1 local candidate built and archive-verified | Publish this exact source to the public repository after approval |
| Automated tests | 85 passed, 1 PostgreSQL test skipped locally | Confirm GitHub Actions PostgreSQL job passes after push |
| Three improvements | Evidence review, client-facing multi-turn clarification, public shared persistence implemented with stated boundaries | Do not claim automated entailment or hosted reliability until verified |
| Live demo | URL documented; independent check inconclusive | Open in private/incognito window and test direct workspace access and client link |
| Hosted database | PostgreSQL configuration and CI test added | Configure managed PostgreSQL, verify persistence after restart and two-account isolation |
| PDF report | Updated v11.8.1 report generated with this release | Upload to Drive and set Anyone with the link — Viewer |
| Team submission | Round 2 form says only team leader submits once | Team leader should submit only after all links are verified |

## 9. Build and tool disclosure

This release continues the team's Round 2 BriefReady codebase. It is not represented as a project created from scratch in Round 3. The Round 3 work is documented in the release notes and implementation notes. Open-source frameworks and libraries are declared in `requirements.txt`. ChatGPT was used for coding assistance, debugging, test planning and documentation. Add any other AI tools actually used by the team before submission.

## 10. Submission links

- Working demo: https://briefready-codeunited.streamlit.app/
- Public repository: https://github.com/Gnana1607/BriefReady
- Research and validation: `docs/RESEARCH_AND_VALIDATION.md`
- Demo flow: `DEMO_SCRIPT.md`
- Acceptance checklist: `ACCEPTANCE_TESTS.md`
