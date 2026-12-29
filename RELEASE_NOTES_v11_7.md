# BriefReady v11.7 — final Round 3 extraction, clarification and dependency hardening

Build date: 29 December 2026

## Why this release exists

The latest user-run e-commerce export (Export 8) exposed parser and triage defects that were not covered by the prior regression suite. This release fixes the reproduced cases at the source and adds a dedicated acceptance test suite for that exact request.

## Extraction and classification corrections

- Preserve a complete filter action such as “filter products based on price, category, and availability” as one requirement; list commas no longer create meaningless “category” or “availability” requirements.
- Split “browse and purchase products online” into two complete customer capabilities.
- Recognize “we want to develop … where customers can …” as a project objective plus its embedded customer workflow.
- Normalize product display, cash-on-delivery availability, delivery-address entry, order confirmation and order tracking into complete requirement statements.
- Preserve the antecedent in order tracking wording (“their order status”) instead of carrying an ambiguous “its status” pronoun.
- Split administrator add/edit/remove product actions and the separate price/stock, customer-order and order-status actions.
- Separate responsive behaviour from desktop/tablet/mobile compatibility.
- Separate security, usability and concurrent-access quality attributes without inventing numeric performance targets.
- Classify secure login as a functional authentication capability while classifying standalone security, usability, device compatibility and concurrency statements as non-functional requirements.
- Separate the one-month delivery constraint from the ₹50,000 maximum budget.
- Classify order cancellation/refund capability as functional and the unfinished policy/rule definition as a business-rule decision gap.

## Clarification relevance corrections

- Do not ask for a payment gateway when Razorpay is named.
- Do not ask whether COD is available everywhere when the client explicitly says it is available at all delivery locations.
- Do not ask whether orders are delivered or collected when delivery is already explicit through delivery addresses and delivery-location coverage.
- Do not introduce vendor-managed catalogues when no vendor/seller role is mentioned and administrator product management is explicit.
- Retain one focused order-lifecycle question because the client explicitly says cancellation/refund rules remain to be finalized and does not enumerate order statuses.

## Dependency and deliverable corrections

- Avoid treating a project objective or a cart-quantity update that merely mentions checkout as a payment dependency.
- Detect the payment/checkout dependency on the product selection and cart capabilities.
- Resolve cancellation/refund prerequisites against order tracking, order management and order-status capabilities.
- Derive order placement, order tracking and order management deliverables from the exact wording in Export 8.

## Verification

- Exact Export 8 source replay: 32 candidates (1 project objective, 23 functional requirements, 5 non-functional requirements, 1 business rule and 2 project constraints), 1 focused clarification and 11 deliverables.
- Exact Export 8 generated-brief checks: resolved payment, fulfilment and catalogue decisions are not redundantly asked; unresolved order lifecycle decisions remain visible; filter criteria and order tracking are preserved; semantic-entailment limitation remains explicit.
- JSON export round-trip passed.
- Excel export generated and ZIP container integrity passed; 14 worksheets present.
- Automated test suite: 77 passed.
- Python compilation: passed for application, core modules and tests.
- GitHub Actions dependency installation corrected to install both runtime and development requirements before tests.

## Not verified in this build environment

- Streamlit browser acceptance on the user's Windows machine (Streamlit is not installed in the isolated build container).
- Live PostgreSQL integration, hosted persistence, concurrent-user behaviour, or persistence after restart/redeploy.
- Independent availability/parity check of the public demo deployment.

This is the final local Round 3 submission candidate. No deployment or submission was performed. Obtain explicit user approval before publishing or submitting.
