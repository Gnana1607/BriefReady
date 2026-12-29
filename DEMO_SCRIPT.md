# BriefReady — 4-minute Round 3 demo

## Demo request

> I want to build an e-commerce website for selling handmade products. Customers should be able to browse products, search by category, add products to a cart, and place orders. Users should be able to register and log in. I also want an admin dashboard where I can add, edit, and delete products and view customer orders. The website should support online payments. I have a budget of ₹50,000 and want the project completed within one month. I want the website to work on both mobile and desktop devices.

## Sequence

1. Open the public workspace directly; no login or signup is required. All evaluators share this demo workspace, so use synthetic data only. Paste the request.
2. Analyse it. Show the atomic requirement candidates and exact original evidence quotes side by side.
3. Show the difference between `Requirement type`, source classification and the human evidence-support decision. For the project objective, show the original lexical result separately from the new objective-level contextual alignment; explain that neither proves semantic entailment.
4. Mark one candidate `Inferred` or `Unsupported` and explain why. Show the Evidence review flag and point out that lexical overlap is not semantic proof.
5. Open the clarification queue and show that each question is linked to the requirements it affects. Save the workspace and generate the seven-day client answer link.
6. Open the link in a separate private browser window. Show that the client sees only open questions, not the private project workspace. Submit a realistic answer.
7. Return to the same public workspace. Review the submitted answer, accept it, and show that it is added to the answer history and as separate clarification evidence on linked requirements. Show that evidence-support review and requirement approval reset to Pending.
8. Show a relevant follow-up suggestion and add it to the queue after review. Generate a replacement link if the client needs to answer the new question; the old link is revoked.
9. Save, refresh and reload the workspace. Complete evidence-support decisions and rationale for requirements being approved.
10. Create a ScopeGuard baseline, compare one later change request, show the human decision, then export JSON/Excel.

## Claims to make

- BriefReady separates normalized requirement candidates from original source evidence.
- It supports human semantic evidence review and optional automated review; it does not claim lexical matching proves entailment.
- Clients can answer open clarification questions through a scoped invitation link. The owner reviews every response before it changes requirement state; accepted answers are preserved as separate evidence and support reviewed multi-turn follow-ups.
- It surfaces evidence-review consistency flags without auto-approving or overriding human decisions.
- It saves a shared public demo workspace locally and supports PostgreSQL configuration for hosted persistence.
- ScopeGuard is an advisory comparison against a human-approved baseline.

## Claims NOT to make

- Do not claim fully automated semantic entailment in no-API mode.
- Do not claim that the app guarantees complete requirements or eliminates scope creep.
- Do not claim that no competitor offers evidence-linked requirements or scope-change analysis.
- Do not claim production-grade hosted security until PostgreSQL deployment and penetration testing are completed.
- Do not claim client approval if only the freelancer has reviewed the workspace.
- Do not claim the readiness percentage predicts project success.
