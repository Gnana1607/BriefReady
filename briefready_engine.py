"""BriefReady v3 evidence audit.

This module deliberately separates exact quote existence from a shallow lexical
support heuristic. It does NOT claim to perform true semantic entailment.
"""
from __future__ import annotations
import re
from typing import Any

STOP = set("""a an the and or but if then for to of in on at by with from as is are be been being
it its this that these those their they them we our you your will should must can may could
would have has had do does did into about through using use users user system app website
""".split())

VAGUE = {
    "modern", "user-friendly", "easy", "simple", "fast", "quick", "secure", "robust",
    "scalable", "affordable", "intuitive", "soon", "asap", "nearby", "local", "many",
    "few", "several", "multiple", "large", "small", "good", "better", "efficient"
}
NEGATIONS = {"not", "no", "never", "without", "cannot", "can't", "won't", "don't", "doesn't"}

DOMAIN_QUESTIONS = {
    "e-commerce": [
        ("Checkout and payments", "Which payment methods should customers be able to use?"),
        ("Fulfilment", "Will orders be delivered, collected, or both?"),
        ("Catalogue and stock", "Who manages product details, prices and stock levels?"),
        ("Order lifecycle", "Which order statuses, cancellation and refund rules are required?")
    ],
    "education": [
        ("Roles and permissions", "Which roles are required, and what can each role view or change?"),
        ("Curriculum", "Which grades, subjects or curriculum standards must be supported?"),
        ("Assessment", "How should assignments, grading and learner progress work?"),
        ("Class delivery", "Are live classes, recorded lessons, or both required?")
    ],
    "healthcare": [
        ("Identity and access", "How will users verify identity, and which staff roles may access records?"),
        ("Privacy and retention", "What information is collected, who can access it, and how long is it retained?"),
        ("Clinical workflow", "Who reviews, updates and corrects records, and what approvals are required?"),
        ("Notifications", "Which notifications are needed, and through which approved channels?")
    ],
    "food services": [
        ("Order type", "Are orders for dine-in, takeaway, delivery, or a combination?"),
        ("Payments", "Which payment methods and settlement steps are required?"),
        ("Menu availability", "Who updates menu items, prices and availability?"),
        ("Kitchen workflow", "How should orders move from submission to preparation and fulfilment?")
    ],
    "travel": [
        ("Coverage", "Which destinations or service areas must be supported?"),
        ("Booking", "Will bookings be processed directly or through external providers?"),
        ("Commercial rules", "What payment, cancellation and refund rules apply?"),
        ("Trip documents", "Who can access trip documents, and how is access verified?")
    ],
    "personal finance": [
        ("Data source", "Will users enter transactions manually or import/connect financial data?"),
        ("Privacy", "What consent, access-control and data-retention rules are required?"),
        ("Currency and reporting", "Which currencies, categories and reporting periods are supported?"),
        ("Export and backup", "Can users export or delete data, and how is it backed up?")
    ],
    "other": [
        ("Users and permissions", "Who will use the system, and what should each role be allowed to do?"),
        ("Workflow and acceptance", "What are the main workflow steps, and what counts as successful completion?"),
        ("Data and integrations", "What information must be stored, and must the system connect to existing tools?"),
        ("Constraints", "Are there deadline, performance, accessibility or deployment constraints?")
    ]
}

def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 1 and w not in STOP}

def split_source(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]

def ambiguity_cues(sentence: str) -> list[str]:
    low = sentence.lower()
    return sorted({w for w in VAGUE if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low)})

def evidence_audit(requirement: str, quote: str, original: str) -> dict:
    exists = bool(quote.strip()) and quote in original
    req_tokens, quote_tokens = tokens(requirement), tokens(quote)
    overlap = sorted(req_tokens & quote_tokens)
    coverage = len(overlap) / max(1, len(req_tokens))
    req_neg = bool(re.search(r"\b(not|no|never|without|cannot|cant|wont|dont|doesnt)\b", requirement.lower()))
    quote_neg = bool(re.search(r"\b(not|no|never|without|cannot|cant|wont|dont|doesnt)\b", quote.lower()))
    negation_mismatch = req_neg != quote_neg
    if not exists:
        status = "Invalid evidence quote"
        explanation = "The quote is empty or is not an exact substring of the original request."
    elif negation_mismatch:
        status = "Potential contradiction"
        explanation = "The requirement and evidence differ in negation. A human must inspect the meaning."
    elif coverage >= 0.75:
        status = "Strong lexical match"
        explanation = "Most non-stopword terms in the requirement also occur in the quote. This is not proof of semantic support."
    elif coverage >= 0.35:
        status = "Partial lexical match"
        explanation = "Some requirement terms occur in the quote, but the support may be incomplete."
    else:
        status = "Weak lexical match"
        explanation = "Few requirement terms occur in the quote. The requirement may be inferred or unsupported."
    return {
        "quote_exists_exactly": exists,
        "requirement_term_coverage": round(coverage, 3),
        "overlapping_terms": overlap,
        "negation_mismatch": negation_mismatch,
        "audit_status": status,
        "explanation": explanation,
        "semantic_entailment_verified": False
    }

def classify_candidate(sentence: str, model: Any = None) -> dict:
    """Separate what the client explicitly said from whether its meaning is precise.

    The sentence is copied from the source, so its source status is Explicitly stated.
    Ambiguity cues and the legacy classifier are advisory flags only; they must not
    erase an explicit request or silently turn it into an unspoken requirement.
    """
    cues = ambiguity_cues(sentence)
    prediction = None
    if model is not None:
        try:
            prediction = int(model.predict([sentence])[0])
        except Exception:
            prediction = None
    flags = list(cues)
    if prediction == 1 and not flags:
        flags.append("baseline model ambiguity signal — review manually")
    rationale = "Copied from the original request; explicit wording is not the same as stakeholder approval."
    if flags:
        rationale += " Potential ambiguity: " + ", ".join(flags) + "."
    else:
        rationale += " No configured ambiguity cue detected; implementation details may still be missing."
    return {
        "candidate_text": sentence, "draft_classification": "Explicitly stated",
        "ambiguity_cues": cues, "ambiguity_flags": flags,
        "model_ambiguity_prediction": prediction,
        "rationale": rationale, "review_required": True
    }


def derive_deliverables(source: str, domain: str = "other") -> list[str]:
    """Derive checklist outputs only from deliverable/function wording in the source.

    Commercial and scheduling constraints (for example budget and deadline) are
    deliberately excluded. This is a keyword-based draft and remains editable.
    """
    text = source.lower()
    rules = {
        "website or application": ("website", "web app", "application", "app"),
        "Product catalogue / browsing": ("browse products", "product catalogue", "product catalog", "view products", "product listings"),
        "Shopping cart": ("shopping cart", "cart", "basket"),
        "Online checkout / payment": ("pay online", "online payment", "checkout", "payment gateway", "payments"),
        "Modern visual design": ("modern design", "visual design", "look and feel"),
        "Mobile-responsive interface": ("mobile", "responsive", "phones", "smartphones"),
        "Customer account creation": ("create accounts", "customer accounts", "user accounts", "register", "sign up"),
        "Order tracking": ("track their orders", "order tracking", "track orders"),
        "Order management": ("manage orders", "order management")
    }
    found = [label for label, terms in rules.items() if any(term in text for term in terms)]
    if not found:
        # Generic fallback: retain only source sentences that look like outputs,
        # excluding obvious budget/deadline constraints.
        for sentence in split_source(source):
            low = sentence.lower()
            if any(term in low for term in ("budget", "cost", "within one month", "deadline", "by ")):
                continue
            if any(term in low for term in ("build", "develop", "create", "provide", "support", "website", "system", "app", "platform")):
                found.append(sentence)
    return list(dict.fromkeys(found))

def suggest_questions(domain: str) -> list[dict]:
    key = domain.strip().lower()
    if key not in DOMAIN_QUESTIONS:
        key = "other"
    return [{"topic": t, "question": q, "status": "Review relevance before asking"}
            for t, q in DOMAIN_QUESTIONS[key]]

def _atomic_phrases(sentence: str) -> list[str]:
    """Conservatively split common coordinated feature lists into reviewable units.

    The original full sentence remains the evidence quote for every derived item.
    If a safe split is not obvious, retain the original sentence unchanged.
    """
    s = sentence.strip()
    constraint_match = re.match(r"^(My budget is .+?),\s*and I need the project completed (.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if constraint_match:
        return [constraint_match.group(1).rstrip(".") + ".", "The project must be completed " + constraint_match.group(2).rstrip(".") + "."]
    patterns = [
        (r"^(I need an? .+? where customers can )(.+?)[.!?]?$", "customer_actions"),
        (r"^(The website should )(.+?)[.!?]?$", "website_actions"),
        (r"^(Users should be able to )(.+?)[.!?]?$", "user_actions"),
    ]
    for pattern, kind in patterns:
        m = re.match(pattern, s, flags=re.IGNORECASE)
        if not m:
            continue
        prefix, tail = m.group(1), m.group(2)
        verbs = r"add|browse|pay|search|filter|view|create|track|manage|update|delete|download|upload|book|cancel|edit|submit|receive|place|checkout|work"
        parts = re.split(r",\s*(?:and\s+)?|\s+and\s+(?=(?:" + verbs + r")\b)", tail, flags=re.IGNORECASE)
        parts = [x.strip(" ,.") for x in parts if x.strip(" ,.")]
        if len(parts) > 1:
            if kind == "customer_actions":
                return ["Customers can " + x.rstrip(".") + "." for x in parts]
            if kind == "website_actions":
                return ["The website should " + x.rstrip(".") + "." for x in parts]
            return ["Users should be able to " + x.rstrip(".") + "." for x in parts]
    return [s]


def is_project_constraint(sentence: str) -> bool:
    low = sentence.lower()
    return any(term in low for term in ("budget", "cost", "within one month", "within a month", "deadline", "by ", "completed within", "project completed"))


def analyse_request(source: str, domain: str = "other", model: Any = None) -> dict:
    if not source or not source.strip():
        raise ValueError("A non-empty original request is required.")
    candidates = []
    for sentence in split_source(source):
        for phrase in _atomic_phrases(sentence):
            item = classify_candidate(phrase, model)
            item["draft_classification"] = "Project constraint" if is_project_constraint(sentence) else "Explicitly stated"
            item["evidence_quote"] = sentence
            item["evidence_audit"] = evidence_audit(phrase, sentence, source)
            candidates.append(item)
    return {
        "schema_version": "3.0", "domain": domain, "original_request": source,
        "candidate_statements": candidates,
        "clarification_question_candidates": suggest_questions(domain),
        "important_note": (
            "This is a triage draft. Exact quote presence and lexical overlap are not semantic entailment. "
            "No candidate is automatically Confirmed. Checklist questions are not proof of missing requirements. "
            "Stakeholder review is required."
        )
    }


def apply_client_answers(question_rows: list[dict], answers: dict[str, str]) -> list[dict]:
    """Attach client answers to question records without silently approving requirements."""
    updated = []
    for row in question_rows:
        topic = str(row.get("topic", ""))
        question = str(row.get("question", ""))
        answer = str(answers.get(question, "")).strip()
        updated.append({
            **row,
            "client_answer": answer,
            "answer_status": "Answered — reviewer decision required" if answer else "Awaiting client",
            "reviewer_decision": "Pending"
        })
    return updated

def build_decision_log(requirements: list[dict], question_rows: list[dict]) -> list[dict]:
    """Create traceable decision records for reviewer-approved/rejected/edited items."""
    log = []
    for row in requirements:
        decision = str(row.get("Reviewer decision", "Pending"))
        if decision != "Pending":
            log.append({
                "record_type": "Requirement review",
                "reference": row.get("ID", ""),
                "source_or_question": row.get("Evidence quote (editable)", ""),
                "decision_or_answer": decision,
                "reviewer_note": row.get("Reviewer notes", "")
            })
    for i, row in enumerate(question_rows, 1):
        answer = str(row.get("client_answer", "")).strip()
        review_decision = str(row.get("reviewer_decision", row.get("Reviewer decision", "Pending")))
        if answer or review_decision != "Pending":
            log.append({
                "record_type": "Client clarification",
                "reference": f"Q{i}",
                "source_or_question": row.get("question", ""),
                "decision_or_answer": answer or review_decision,
                "reviewer_note": row.get("reviewer_notes", row.get("Reviewer notes", "")) or "Client response/review captured; verify and update requirements manually."
            })
    return log


# --- v5: answer-aware follow-ups, dependency/conflict checks, readiness rubric ---

FOLLOW_UP_RULES = [
    (("upi", "card", "credit card", "debit card", "net banking", "payment gateway"),
     "Payments", "Should payments be captured immediately, authorised and captured later, or handled offline?"),
    (("delivery", "deliver", "shipping", "courier"),
     "Fulfilment", "Which delivery locations, delivery charges and expected delivery timelines should apply?"),
    (("admin", "dashboard", "manage products", "manage orders"),
     "Administration", "Which staff roles can manage products, orders, refunds and user accounts?"),
    (("login", "sign in", "authentication", "otp"),
     "Identity", "Which sign-in methods are required, and is multi-factor authentication needed?"),
    (("notification", "email", "sms", "whatsapp"),
     "Notifications", "Which events trigger notifications, and which channels should be used?"),
    (("report", "analytics", "dashboard"),
     "Reporting", "Which metrics, filters and export formats should the reports provide?"),
    (("mobile", "android", "ios", "app"),
     "Platforms", "Which platforms and minimum device or OS versions must be supported?"),
    (("deadline", "launch", "asap", "soon"),
     "Schedule", "What is the target date, and which deliverables are mandatory for the first release?")
]

def adaptive_followups(answer_rows: list[dict], already_asked: list[str] | None = None) -> list[dict]:
    """Suggest a next question from answer content; never treat the suggestion as a fact."""
    already = {str(q).strip().lower() for q in (already_asked or [])}
    suggestions = []
    for row in answer_rows:
        answer = str(row.get("client_answer", row.get("Client answer", ""))).strip().lower()
        if not answer:
            continue
        for triggers, topic, question in FOLLOW_UP_RULES:
            if any(t in answer for t in triggers) and question.lower() not in already:
                suggestions.append({
                    "triggered_by_answer": str(row.get("question", row.get("Question", ""))),
                    "answer_excerpt": str(row.get("client_answer", row.get("Client answer", "")))[:180],
                    "topic": topic, "follow_up_question": question,
                    "status": "Suggested — reviewer must approve"
                })
                already.add(question.lower())
    return suggestions

DEPENDENCY_RULES = [
    (("checkout", "place order", "purchase", "pay online", "online payment"), ("cart", "basket", "product catalogue", "browse products"),
     "Payment/checkout depends on a product selection and cart flow being defined."),
    (("refund", "return", "cancel order"), ("order management", "order status", "order lifecycle"),
     "Refund/return/cancellation rules depend on an order lifecycle and ownership being defined."),
    (("delivery", "shipping", "courier"), ("address", "delivery location", "fulfilment"),
     "Delivery requires a delivery address/coverage and fulfilment process."),
    (("notification", "email alert", "sms alert"), ("event", "trigger", "status"),
     "Notifications require the events or state changes that trigger them."),
    (("analytics", "report", "reporting"), ("data", "metric", "event", "record"),
     "Reports require defined data sources and metric definitions.")
]

def detect_dependencies(requirement_texts: list[str]) -> list[dict]:
    lowered = [str(x).lower() for x in requirement_texts]
    results = []
    for i, text in enumerate(lowered):
        for dependent_terms, prerequisite_terms, explanation in DEPENDENCY_RULES:
            if any(t in text for t in dependent_terms):
                matched = [j + 1 for j, other in enumerate(lowered)
                           if j != i and any(p in other for p in prerequisite_terms)]
                results.append({
                    "requirement_id": f"R{i+1}",
                    "dependency": explanation,
                    "possible_prerequisite_ids": [f"R{j}" for j in matched],
                    "status": "Potential dependency identified" if matched else "Prerequisite may be missing — review"
                })
    return results

CONFLICT_RULES = [
    (("guest checkout", "no account required", "without account"),
     ("login required", "must sign in", "account required"),
     "Guest checkout and mandatory sign-in may conflict."),
    (("delete account", "permanent deletion"),
     ("retain all data", "never delete records", "indefinite retention"),
     "Permanent deletion and indefinite retention may conflict; clarify legal and operational retention rules."),
    (("offline", "no internet"),
     ("online only", "internet connection required"),
     "Offline operation and online-only operation may conflict.")
]

def detect_conflicts(requirement_texts: list[str]) -> list[dict]:
    lowered = [str(x).lower() for x in requirement_texts]
    results = []
    for i, left in enumerate(lowered):
        for j in range(i + 1, len(lowered)):
            right = lowered[j]
            for group_a, group_b, explanation in CONFLICT_RULES:
                if (any(t in left for t in group_a) and any(t in right for t in group_b)) or \
                   (any(t in right for t in group_a) and any(t in left for t in group_b)):
                    results.append({
                        "requirement_ids": [f"R{i+1}", f"R{j+1}"],
                        "potential_conflict": explanation,
                        "status": "Potential conflict — stakeholder review required"
                    })
    return results

def calculate_readiness(requirements: list[dict], question_rows: list[dict],
                        has_scope: bool = False, has_acceptance_criteria: bool = False,
                        evidence_audits: list[dict] | None = None) -> dict:
    """Transparent checklist score; it is not a prediction of project success."""
    total = len(requirements)
    reviewed = sum(str(r.get("Reviewer decision", r.get("reviewer_decision", "Pending"))) in
                   ("Approved", "Edited", "Rejected") for r in requirements)
    if evidence_audits is None:
        evidence_valid = 0
    else:
        evidence_valid = sum(bool(a.get("quote_exists_exactly")) and not bool(a.get("negation_mismatch"))
                             for a in evidence_audits)
    answered = sum(bool(str(q.get("client_answer", q.get("Client answer", ""))).strip())
                   for q in question_rows)
    selected_q = len(question_rows)
    checks = [
        ("Requirements reviewed", reviewed, total),
        ("Evidence quotes attached", evidence_valid, total),
        ("Clarification questions answered", answered, selected_q),
        ("Scope documented", int(bool(has_scope)), 1),
        ("Acceptance criteria documented", int(bool(has_acceptance_criteria)), 1)
    ]
    percentages = [(100.0 if denom == 0 else 100.0 * num / denom) for _, num, denom in checks]
    score = round(sum(percentages) / len(percentages))
    return {
        "score": score,
        "label": "Checklist completion — not project readiness certification",
        "checks": [{"item": n, "completed": a, "total": b,
                    "completion_percent": round(p)} for (n, a, b), p in zip(checks, percentages)],
        "interpretation": "Use this score to identify unfinished review work. It does not prove requirements are correct, complete or approved."
    }
