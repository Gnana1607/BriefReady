# ScopeGuard demo script

## 1. Create an initial scope

Use the e-commerce sample request in `DEMO_SCRIPT.md`. Analyse it, then mark a few clear requirements as **Approved** in the Requirements tab. Do not approve every item automatically; explain that approval represents a human decision for this demo.

## 2. Create the baseline

Open **ScopeGuard** and select **Create baseline from approved requirements**. Show that only explicitly approved requirement rows are included.

## 3. Submit a later client message

Paste:

> Can we also add a loyalty points system and WhatsApp order notifications before launch?

Select **Compare with agreed scope**. Show the candidate new items, baseline matches, similarity signals, potential impact flags and explanations.

## 4. Review, do not auto-approve

Set one item to **Accept as new scope**, another to **Treat as clarification**, and leave any uncertain item Pending. Add a short reviewer note. Select **Record reviewed decisions**.

Explain that only explicitly accepted additions/modifications or reviewer-approved removals change the baseline. Pending, rejected and clarification-only items do not silently alter it.

## 5. Show traceability

Open the scope history and show the recorded request, decisions and new baseline version. Save the workspace and export Excel/JSON to show the baseline and change history are included.

## Demo caveat

ScopeGuard is a transparent lexical triage prototype, not a semantic change detector. It may miss paraphrases or produce false positives. Human review with the client remains necessary. It does not estimate cost or delivery dates and does not guarantee prevention of scope creep.
