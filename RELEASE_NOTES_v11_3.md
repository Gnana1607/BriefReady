# BriefReady v11.3 — export consistency and e-commerce extraction fixes

## Fixes based on the first real client-request export
- Split admin CRUD and order-management actions into separate functional requirement candidates for both `An admin should be able to ...` and admin-dashboard phrasing.
- Split a combined budget and delivery-timeline sentence into two independently reviewable project constraints.
- Removed `price` as a generic project-constraint cue so product price filtering remains a functional requirement.
- Infer primary user groups only when roles are explicitly named in the source request; use the same inferred value in the client-ready brief and saved workspace.
- Reworded the e-commerce payment clarification to ask about payment-gateway integration and cash-on-delivery availability instead of repeating payment methods already stated.
- Tightened fulfilment and order-lifecycle requirement links to avoid linking cash-on-delivery wording or a delivery timeline as fulfilment requirements.
- Updated the demo script to reflect the revised payment clarification.

## Verification
- 45 automated tests passed.
- Python syntax compilation passed.
- Tested the exact uploaded e-commerce request: 20 candidates, including 6 distinct admin capabilities and 2 separate constraints.
- Verified customer price filtering remains a functional requirement.
- Verified primary users resolve to Customers / shoppers and Administrators from explicit source roles.
- Verified clarification links against the revised requirement IDs.

## Remaining manual acceptance
- Run the app in the target browser and verify registration, sign-in, create/save/reload, and owner isolation.
- Verify a hosted PostgreSQL connection if deploying with PostgreSQL.
