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
        ("Checkout and payments", "Which online payment gateway(s) should be integrated, and should cash on delivery be available for every delivery location?"),
        ("Fulfilment", "Will orders be delivered, collected, or both?"),
        ("Catalogue and stock", "Are administrators solely responsible for product details, prices and stock, or can vendors manage their own listings?"),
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

def _objective_context_audit(requirement: str, quote: str, quote_exists: bool,
                             negation_mismatch: bool) -> dict:
    """Compare project-objective concepts without changing the lexical audit.

    This is a narrow, explainable heuristic for objective wording such as
    "the project shall deliver an e-commerce website" versus "I want to build
    an e-commerce website". It is not semantic entailment or approval.
    """
    if not quote_exists:
        return {
            "objective_context_coverage": 0.0,
            "objective_context_terms": [],
            "objective_context_status": "Not assessed",
            "objective_context_explanation": "Contextual alignment was not assessed because the evidence quote is not an exact source excerpt."
        }
    if negation_mismatch:
        return {
            "objective_context_coverage": 0.0,
            "objective_context_terms": [],
            "objective_context_status": "Not assessed",
            "objective_context_explanation": "Contextual alignment was not assessed because the requirement and quote differ in negation."
        }

    def objective_concepts(value: str) -> tuple[set[str], dict[str, str]]:
        text = re.sub(r"\be[\s-]?commerce\b", "ecommerce", value.lower())
        words = re.findall(r"[a-z0-9]+", text)
        concepts: set[str] = set()
        forms: dict[str, str] = {}
        action_family = {"build", "built", "create", "creates", "created", "develop", "develops",
                         "developed", "deliver", "delivers", "delivered", "implement", "implements",
                         "implemented", "construct", "constructs", "constructed", "launch", "launches", "launched"}
        for word in words:
            if word in action_family:
                concepts.add("create")
                forms.setdefault("create", word)
            elif word == "ecommerce":
                concepts.add("ecommerce")
                forms.setdefault("ecommerce", "e-commerce")
            elif word in {"app", "application"}:
                concepts.add("application")
                forms.setdefault("application", word)
            elif word in {"website", "portal", "platform"}:
                # Deliverable types are deliberately retained here even though
                # some are generic stop words in the legacy lexical calculation.
                concepts.add(word)
                forms.setdefault(word, word)
        return concepts, forms

    req_concepts, req_forms = objective_concepts(requirement)
    quote_concepts, quote_forms = objective_concepts(quote)
    if not req_concepts:
        return {
            "objective_context_coverage": 0.0,
            "objective_context_terms": [],
            "objective_context_status": "Not assessed",
            "objective_context_explanation": "No recognized project-objective concepts were found to compare."
        }

    overlap = req_concepts & quote_concepts
    coverage = len(overlap) / len(req_concepts)
    display_terms = []
    for concept in sorted(overlap):
        if concept == "create":
            display_terms.append(f"project creation intent ({quote_forms.get(concept, 'source action')} ↔ {req_forms.get(concept, 'requirement action')})")
        elif concept == "ecommerce":
            display_terms.append("e-commerce")
        else:
            display_terms.append(concept)

    if coverage >= 0.75:
        status = "Strong objective-level alignment"
        explanation = "The source expresses the same project-creation intent and/or target artefact as the objective. This is contextual alignment only, not proof of semantic entailment."
    elif coverage >= 0.5:
        status = "Partial objective-level alignment"
        explanation = "Some core project-objective concepts align, but the target artefact or creation intent is not fully matched. Human review is required."
    else:
        status = "Weak objective-level alignment"
        explanation = "Few core project-objective concepts align. Human review is required."
    return {
        "objective_context_coverage": round(coverage, 3),
        "objective_context_terms": display_terms,
        "objective_context_status": status,
        "objective_context_explanation": explanation
    }


def evidence_audit(requirement: str, quote: str, original: str,
                   requirement_type: str | None = None) -> dict:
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
    if status == "Weak lexical match" and str(requirement_type or "").strip().lower() == "project objective":
        explanation = "Few requirement terms occur verbatim. This lexical result is inconclusive; review the separate objective-level contextual alignment and human support decision."
    objective_context = (
        _objective_context_audit(requirement, quote, exists, negation_mismatch)
        if str(requirement_type or "").strip().lower() == "project objective"
        else {
            "objective_context_coverage": None,
            "objective_context_terms": [],
            "objective_context_status": "Not assessed",
            "objective_context_explanation": "Contextual alignment is currently assessed only for project objectives."
        }
    )
    return {
        "quote_exists_exactly": exists,
        "requirement_term_coverage": round(coverage, 3),
        "overlapping_terms": overlap,
        "negation_mismatch": negation_mismatch,
        "audit_status": status,
        "explanation": explanation,
        **objective_context,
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
        "Product search / category filtering": ("search by category", "search products", "filter products", "category filter"),
        "Shopping cart": ("shopping cart", "cart", "basket"),
        "Admin dashboard": ("admin dashboard", "administration dashboard"),
        "Product administration": ("add products", "edit products", "delete products", "manage products", "add, edit, and delete products"),
        "Online checkout / payment": ("pay online", "online payment", "checkout", "payment gateway", "payments"),
        "Modern visual design": ("modern design", "visual design", "look and feel"),
        "Mobile-responsive interface": ("mobile", "responsive", "phones", "smartphones"),
        "Customer account creation": ("create accounts", "customer accounts", "user accounts", "register", "sign up"),
        "Order tracking": ("track their orders", "track their order status", "track its status", "track orders", "track order status", "order tracking"),
        "Order placement": ("place orders", "place an order", "placing an order", "submit orders", "placing orders"),
        "Order management": ("manage orders", "manage customer orders", "order management", "view customer orders", "view orders", "update order statuses", "update order status")
    }
    found = [label for label, terms in rules.items() if any(term in text for term in terms)]
    if not found:
        # Generic fallback: retain only source sentences that look like outputs,
        # excluding obvious budget/deadline constraints.
        for sentence in split_source(source):
            low = sentence.lower()
            if any(term in low for term in ("budget", "cost", "within one month", "deadline")) or re.search(r"\bby\s+(?:\d{1,2}|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", low):
                continue
            if any(term in low for term in ("build", "develop", "create", "provide", "support", "website", "system", "app", "platform")):
                found.append(sentence)
    return list(dict.fromkeys(found))

def suggest_questions(domain: str, source: str = "") -> list[dict]:
    """Return domain questions only when the client's request makes the topic relevant."""
    key = domain.strip().lower()
    if key not in DOMAIN_QUESTIONS:
        key = "other"
    text = source.lower()
    topic_relevance = {
        "checkout and payments": ("payment", "checkout", "pay", "cart", "order"),
        "fulfilment": ("order", "delivery", "shipping", "collect", "pickup", "cart"),
        "catalogue and stock": ("product", "catalog", "inventory", "stock", "admin"),
        "order lifecycle": ("order", "booking", "reservation", "cancel", "refund"),
        "roles and permissions": ("role", "permission", "admin", "staff", "user"),
        "curriculum": ("grade", "subject", "course", "curriculum", "lesson"),
        "assessment": ("assignment", "assessment", "grade", "quiz", "exam"),
        "class delivery": ("class", "live", "recorded", "lesson"),
        "identity and access": ("login", "user", "staff", "record", "account"),
        "privacy and retention": ("data", "record", "health", "patient", "privacy"),
        "clinical workflow": ("record", "patient", "review", "clinical"),
        "notifications": ("notification", "alert", "email", "sms"),
        "order type": ("order", "food", "menu", "restaurant", "delivery"),
        "payments": ("payment", "pay", "checkout", "order"),
        "menu availability": ("menu", "food", "item", "price", "availability"),
        "kitchen workflow": ("order", "kitchen", "prepare", "food"),
        "coverage": ("destination", "travel", "trip", "location", "service area"),
        "booking": ("booking", "reservation", "trip", "travel"),
        "commercial rules": ("payment", "cancel", "refund", "booking"),
        "trip documents": ("document", "trip", "travel", "booking"),
        "data source": ("transaction", "account", "import", "data"),
        "privacy": ("data", "privacy", "account", "financial"),
        "currency and reporting": ("currency", "report", "transaction", "finance"),
        "export and backup": ("export", "backup", "data", "delete"),
        "users and permissions": ("user", "role", "permission", "access"),
        "workflow and acceptance": ("workflow", "process", "submit", "approve", "complete"),
        "data and integrations": ("data", "integrate", "connect", "api", "import"),
        "constraints": ("deadline", "budget", "performance", "accessibility", "deploy")
    }
    # E-commerce questions are decision gaps, not a fixed questionnaire.  Do
    # not ask the client to repeat decisions already stated in the brief, and
    # do not introduce vendor/pickup/payment assumptions without evidence.
    if key == "e-commerce" and text:
        rows = []
        has_online_payment = any(term in text for term in (
            "online payment", "online payments", "payment gateway", "pay online", "online checkout"
        ))
        has_named_gateway = any(term in text for term in (
            "razorpay", "stripe", "paypal", "paytm", "phonepe", "cashfree", "ccavenue"
        ))
        has_cod = any(term in text for term in ("cash on delivery", "cod"))
        cod_coverage_explicit = bool(re.search(
            r"cash on delivery.{0,100}(?:all|every) delivery (?:location|locations|area|areas)", text
        )) or bool(re.search(
            r"(?:all|every) delivery (?:location|locations|area|areas).{0,100}cash on delivery", text
        ))
        if has_online_payment and (not has_named_gateway or not has_cod or (has_cod and not cod_coverage_explicit)):
            if has_named_gateway and has_cod:
                question = "Should cash on delivery be available at every delivery location?"
            elif has_named_gateway:
                question = "Should cash on delivery also be available, and should it apply to every delivery location?"
            elif has_cod:
                question = "Which online payment gateway should be integrated, and should cash on delivery be available at every delivery location?"
            else:
                question = "Which online payment gateway should be integrated, and should cash on delivery also be available?"
            rows.append({"topic": "Checkout and payments", "question": question,
                         "status": "Review relevance before asking"})
        elif not has_online_payment and ("checkout" in text or "place orders" in text or "place an order" in text):
            rows.append({"topic": "Checkout and payments",
                         "question": "Which payment methods should customers be able to use?",
                         "status": "Review relevance before asking"})

        has_delivery_address = "delivery address" in text or "shipping address" in text
        has_delivery = any(term in text for term in ("delivery", "deliver", "shipping", "courier"))
        has_collection = any(term in text for term in ("pickup", "pick-up", "collect", "collection"))
        # Ask about the unmentioned fulfilment alternative only when the brief
        # already describes delivery/collection.  Do not ask a redundant
        # delivered/collected/both question when delivery is explicit.
        if has_collection and not has_delivery:
            question = "Should orders also be delivered, or is collection the only fulfilment method?"
            rows.append({"topic": "Fulfilment", "question": question,
                         "status": "Review relevance before asking"})
        elif has_delivery and not has_collection and not has_delivery_address and not cod_coverage_explicit:
            rows.append({"topic": "Fulfilment",
                         "question": "Will customers receive orders by delivery, or should collection/pickup also be supported?",
                         "status": "Review relevance before asking"})
        elif not has_delivery and not has_collection and ("place orders" in text or "place an order" in text):
            rows.append({"topic": "Fulfilment", "question": "Will orders be delivered, collected, or both?",
                         "status": "Review relevance before asking"})

        mentions_vendor = any(term in text for term in ("vendor", "seller", "merchant", "supplier"))
        mentions_product_admin = any(term in text for term in (
            "admin", "administrator", "manage products", "update stock", "update prices", "inventory"
        ))
        if mentions_vendor:
            rows.append({"topic": "Catalogue and stock",
                         "question": "Which product, price and stock changes may vendors make, and which require administrator approval?",
                         "status": "Review relevance before asking"})
        elif not mentions_product_admin and any(term in text for term in ("product", "catalogue", "catalog", "stock", "inventory")):
            rows.append({"topic": "Catalogue and stock",
                         "question": "Who is responsible for maintaining product details, prices and stock levels?",
                         "status": "Review relevance before asking"})

        has_cancellation = "cancel" in text or "cancellation" in text
        has_refund = "refund" in text
        unresolved_rules = any(term in text for term in (
            "need to be finalized", "need to be finalised", "to be finalized", "to be finalised",
            "not yet defined", "not defined", "need to be decided", "to be confirmed"
        ))
        if has_cancellation or has_refund:
            if unresolved_rules:
                question = "Which order statuses are required, and what conditions, time limits and refund rules should apply to cancellations?"
                rows.append({"topic": "Order lifecycle", "question": question,
                             "status": "Review relevance before asking"})
        elif "order status" not in text and ("place orders" in text or "place an order" in text):
            rows.append({"topic": "Order lifecycle",
                         "question": "Which order statuses and cancellation/refund rules should the system support?",
                         "status": "Review relevance before asking"})
        return rows

    rows=[]
    for topic, question in DOMAIN_QUESTIONS[key]:
        cues = topic_relevance.get(topic.lower())
        if text and cues and not any(cue in text for cue in cues):
            continue
        rows.append({"topic": topic, "question": question, "status": "Review relevance before asking"})
    # If the filter would remove every question, keep one general workflow question rather than an empty queue.
    if not rows and DOMAIN_QUESTIONS[key]:
        topic, question = DOMAIN_QUESTIONS[key][0]
        rows.append({"topic": topic, "question": question, "status": "Review relevance before asking"})
    return rows


def _split_actions(tail: str) -> list[str]:
    # Commas inside a single filter criterion list are not separate user
    # actions: "filter products by price, category, and availability" is one
    # capability, not three malformed requirements. This also works when the
    # filter action is the final action in a longer customer-action list.
    filter_match = re.search(
        r"(?:^|,\s*|\s+and\s+)(filter\s+(?:products|items|the catalogue|the catalog)\s+(?:based on|by)\s+.+)$",
        tail, flags=re.IGNORECASE
    )
    if filter_match:
        prefix = tail[:filter_match.start(1)].strip(" ,and")
        filter_action = filter_match.group(1).strip(" ,.")
        verbs = r"add|browse|pay|search|filter|view|create|track|manage|update|delete|download|upload|book|cancel|edit|submit|receive|place|purchase|checkout|work|register|log in|sign in|collect|deliver|remove|enter|complete|provide|support"
        prefix_parts = re.split(r",\s*(?:and\s+)?|\s+and\s+(?=(?:" + verbs + r")\b)", prefix, flags=re.IGNORECASE)
        return [part.strip(" ,.") for part in prefix_parts if part.strip(" ,.")] + [filter_action]
    verbs = r"add|browse|pay|search|filter|view|create|track|manage|update|delete|download|upload|book|cancel|edit|submit|receive|place|purchase|checkout|work|register|log in|sign in|collect|deliver|remove|enter|complete|provide|support"
    parts = re.split(r",\s*(?:and\s+)?|\s+and\s+(?=(?:" + verbs + r")\b)", tail, flags=re.IGNORECASE)
    return [part.strip(" ,.") for part in parts if part.strip(" ,.")]


def _is_analysis_instruction(sentence: str) -> bool:
    """Exclude prompt instructions addressed to the analyzer, not product behavior."""
    text = re.sub(r"\s+", " ", sentence.strip().lower())
    return bool(re.match(
        r"^(?:please\s+)?(?:analy[sz]e|review|summari[sz]e|identify|highlight|extract|generate)\s+(?:this|the)\s+(?:request|brief|requirements?)\b",
        text
    )) or text.startswith("please analyze this request")


def _atomic_phrases(sentence: str) -> list[str]:
    """Create reviewable requirement statements while preserving the full source sentence separately."""
    s = sentence.strip()
    low = s.lower()

    # Separate commercial constraints that are often bundled into one client sentence.
    explicit_budget_timeline = re.match(
        r"^(?:(?:The )?total )?(?:The )?project budget is (.+?),\s*and the expected delivery timeline is (.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if explicit_budget_timeline:
        return [
            f"The project budget is {explicit_budget_timeline.group(1).strip()}.",
            f"The expected delivery timeline is {explicit_budget_timeline.group(2).strip()}."
        ]

    completed_with_budget = re.match(
        r"^(?:the\s+)?project\s+must\s+be\s+completed\s+within\s+(.+?),\s*with\s+a\s+maximum\s+budget\s+of\s+(.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if completed_with_budget:
        return [
            f"The project must be completed within {completed_with_budget.group(1).strip()}.",
            f"The maximum project budget is {completed_with_budget.group(2).strip()}.",
        ]

    budget_deadline = re.match(r"^I have a budget of (.+?) and want the project completed within (.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if budget_deadline:
        return [f"The project budget is {budget_deadline.group(1).strip()}.",
                f"The project shall be completed within {budget_deadline.group(2).strip()}."]
    legacy_constraint = re.match(r"^My budget is (.+?),\s*and I need the project completed (.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if legacy_constraint:
        return [f"The project budget is {legacy_constraint.group(1).strip()}.", "The project must be completed " + legacy_constraint.group(2).rstrip(".") + "."]

    # A project request with an embedded customer workflow is split into objective + actions.
    need_website = re.match(
        r"^(?:(?:I need|I want to build|we need|we want to develop|we want to build)\s+)an?\s+(.+?)\s+where customers can\s+(.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if need_website:
        description = need_website.group(1).strip()
        article = "an" if description[:1].lower() in "aeiou" else "a"
        objective = f"The project shall deliver {article} {description}."
        workflow = need_website.group(2)
        browse_purchase = re.match(r"^browse\s+and\s+purchase\s+(.+)$", workflow, flags=re.IGNORECASE)
        if browse_purchase:
            purchased_object = browse_purchase.group(1).strip().rstrip(".")
            browse_object = re.sub(r"\s+online$", "", purchased_object, flags=re.IGNORECASE)
            actions = [f"browse {browse_object}", f"purchase {purchased_object}"]
        else:
            actions = _split_actions(workflow)
        actions = ["search products" if action.lower() == "search" else action for action in actions]
        actions = ["search products by category" if action.lower() == "search by category" else action for action in actions]
        return [objective] + [f"Customers shall be able to {action.rstrip('.')} .".replace(" .", ".") for action in actions]

    # Device coverage and responsive behaviour are related but independently
    # reviewable quality attributes. Keep the complete device list together.
    responsive_devices = re.match(
        r"^(?:the\s+)?website\s+should\s+be\s+responsive\s+and\s+work\s+(?:properly|well)\s+on\s+(.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if responsive_devices:
        devices = responsive_devices.group(1).strip().rstrip(".")
        return ["The website shall be responsive.", f"The website shall work properly on {devices}."]

    # Convert an explicitly stated quality bundle into separate, testable
    # non-functional requirements without inventing numeric targets.
    expected_quality = re.match(
        r"^(?:we\s+expect\s+)?(?:the\s+)?system\s+to\s+be\s+(.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if expected_quality:
        tail = expected_quality.group(1).strip()
        if "capable of handling" in tail.lower():
            match = re.match(r"^(.*?),\s*and\s*capable of handling\s+(.+)$", tail, flags=re.IGNORECASE)
            if match:
                qualities = re.split(r",\s*(?:and\s+)?|\s+and\s+", match.group(1))
                outputs = [f"The system shall be {q.strip(' ,.')}." for q in qualities if q.strip(" ,.")]
                outputs.append("The system shall support concurrent access by multiple customers.")
                return outputs
        qualities = re.split(r",\s*(?:and\s+)?|\s+and\s+", tail)
        if len(qualities) > 1:
            return [f"The system shall be {q.strip(' ,.')}." for q in qualities if q.strip(" ,.")]

    # Product display fields belong to one coherent product-information
    # capability; preserve the complete list and normalize its modality.
    product_display = re.match(r"^(each\s+product)\s+should\s+display\s+(.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if product_display:
        return [f"Each product shall display {product_display.group(2).strip().rstrip('.')}."]

    cod_availability = re.match(r"^(cash on delivery)\s+should\s+also\s+be\s+available\s+(.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if cod_availability:
        return [f"Cash on delivery shall be available {cod_availability.group(2).strip().rstrip('.')}."]

    address_before_order = re.match(r"^(customers?)\s+must\s+enter\s+(.+?)\s+before\s+placing\s+an?\s+order[.!?]?$", s, flags=re.IGNORECASE)
    if address_before_order:
        return [f"{address_before_order.group(1).capitalize()} shall enter {address_before_order.group(2).strip()} before placing an order."]

    order_confirmation_tracking = re.match(
        r"^after\s+placing\s+an?\s+order,\s+they\s+should\s+receive\s+(.+?)\s+and\s+be\s+able\s+to\s+track\s+(.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if order_confirmation_tracking:
        return [
            f"Customers shall receive {order_confirmation_tracking.group(1).strip()} after placing an order.",
            f"Customers shall be able to track {'their order status' if order_confirmation_tracking.group(2).strip().lower() == 'its status' else order_confirmation_tracking.group(2).strip()}.",
        ]

    cancellation_refunds = re.match(
        r"^(?:the\s+)?system\s+should\s+support\s+(order\s+cancellation\s+and\s+refunds?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if cancellation_refunds:
        return [f"The system shall support {cancellation_refunds.group(1).strip()}."]

    quality_list = re.match(r"^(?:it|the website|the platform|the system)\s+should\s+be\s+(.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if quality_list:
        qualities = re.split(r",\s*(?:and\s+)?|\s+and\s+", quality_list.group(1), flags=re.IGNORECASE)
        qualities = [item.strip(" ,.") for item in qualities if item.strip(" ,.")]
        if len(qualities) > 1 and all(len(item.split()) <= 5 for item in qualities):
            subject = "The website" if s.lower().startswith(("it ", "the website")) else "The system"
            return [f"{subject} shall be {quality}." for quality in qualities]

    # Split common non-functional design and platform statements.
    design_mobile = re.match(r"^(The website should have a modern design) and (work well on mobile devices)[.!?]?$", s, flags=re.IGNORECASE)
    if design_mobile:
        return ["The website shall have a modern design.", "The website shall work well on mobile devices."]

    # A support statement can contain several distinct product capabilities.
    support_list = re.match(
        r"^(?:the\s+)?(platform|system|website|application|app)\s+should\s+support\s+(.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if support_list:
        actor, tail = support_list.group(1), support_list.group(2)
        features = re.split(r",\s*(?:and\s+)?|\s+and\s+(?=(?:customer|user|product|inventory|order|account|profile|catalog|stock)\b)", tail, flags=re.IGNORECASE)
        features = [feature.strip(" ,.") for feature in features if feature.strip(" ,.")]
        if len(features) > 1:
            return [f"The {actor.lower()} shall support {feature}." for feature in features]

    # Separate independent outcomes in a compound order workflow statement.
    confirmation_tracking = re.match(
        r"^(?:the\s+)?system\s+should\s+provide\s+(.+?)\s+and\s+allow\s+(.+?)[.!?]?$",
        s, flags=re.IGNORECASE
    )
    if confirmation_tracking:
        return [
            f"The system shall provide {confirmation_tracking.group(1).strip()}.",
            f"The system shall allow {confirmation_tracking.group(2).strip()}."
        ]

    # Customer/user action lists become individual candidate requirements.
    actor_actions = re.match(r"^(Customers|Users) should be able to (.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if actor_actions:
        actor, tail = actor_actions.group(1), actor_actions.group(2)
        browse_purchase = re.match(r"^browse\s+and\s+purchase\s+(.+)$", tail, flags=re.IGNORECASE)
        if browse_purchase:
            purchased_object = browse_purchase.group(1).strip().rstrip(".")
            browse_object = re.sub(r"\s+online$", "", purchased_object, flags=re.IGNORECASE)
            actions = [f"browse {browse_object}", f"purchase {purchased_object}"]
        else:
            actions = _split_actions(tail)
        actions = ["search products" if action.lower() == "search" else action for action in actions]
        actions = ["search products by category" if action.lower() == "search by category" else action for action in actions]
        if len(actions) > 1:
            return [f"{actor} shall be able to {action.rstrip('.')} .".replace(" .", ".") for action in actions]
        return [f"{actor} shall be able to {tail.rstrip('.')}."]

    # Split admin CRUD/view actions into individually reviewable capabilities.
    dashboard_request = re.match(r"^I also want an admin dashboard where I can (.+?)[.!?]?$", s, flags=re.IGNORECASE)
    admin_actions = re.match(r"^(?:the\s+)?(?:an?\s+)?admin(?:istrator)?s? should be able to (.+?)[.!?]?$", s, flags=re.IGNORECASE)
    if dashboard_request or admin_actions:
        tail = (dashboard_request or admin_actions).group(1).strip()
        output = ["The system shall provide an admin dashboard."] if dashboard_request else []
        leading_remove_crud = re.match(r"^add,\s*edit,\s*and\s*remove\s+([^,]+),\s*(.+)$", tail, flags=re.IGNORECASE)
        if leading_remove_crud:
            object_name, remainder = leading_remove_crud.groups()
            output.extend([
                f"Administrators shall be able to add {object_name.strip()}.",
                f"Administrators shall be able to edit {object_name.strip()}.",
                f"Administrators shall be able to remove {object_name.strip()}.",
            ])
            output.extend(
                f"Administrators shall be able to {action.rstrip('.')} .".replace(" .", ".")
                for action in _split_actions(remainder)
            )
            return output
        # Preserve the shared object in the common "add, edit, and remove products" form.
        remove_crud = re.match(r"^add,\s*edit,\s*and\s*remove\s+(.+?)(?:,\s*(manage .+?))?(?:,\s*(update .+?))?(?:,\s*and\s*(view .+?))?$", tail, flags=re.IGNORECASE)
        if remove_crud:
            object_name = remove_crud.group(1).strip()
            output.extend([
                f"Administrators shall be able to add {object_name}.",
                f"Administrators shall be able to edit {object_name}.",
                f"Administrators shall be able to remove {object_name}."
            ])
            output.extend(f"Administrators shall be able to {action.strip()}." for action in remove_crud.groups()[1:] if action)
            return output

        # Preserve the shared object for CRUD lists such as "add, edit, and delete products".
        full_admin_list = re.match(
            r"^add,\s*edit,\s*and\s*delete\s+([^,]+?),\s*manage\s+([^,]+?),\s*view\s+([^,]+?),\s*and\s*update\s+(.+)$",
            tail, flags=re.IGNORECASE
        )
        if full_admin_list:
            output.extend([
                f"Administrators shall be able to {verb} {full_admin_list.group(1).strip()}."
                for verb in ("add", "edit", "delete")
            ])
            output.append(f"Administrators shall be able to manage {full_admin_list.group(2).strip()}.")
            output.append(f"Administrators shall be able to view {full_admin_list.group(3).strip()}.")
            output.append(f"Administrators shall be able to update {full_admin_list.group(4).strip()}.")
            return output
        simple_crud = re.match(r"^(add),\s*(edit),\s*and\s*(delete)\s+(.+?)\s+and\s+(view|manage|update)\s+(.+)$", tail, flags=re.IGNORECASE)
        if simple_crud:
            output.extend([f"Administrators shall be able to {verb.lower()} {simple_crud.group(4).strip()}."
                           for verb in (simple_crud.group(1), simple_crud.group(2), simple_crud.group(3))])
            output.append(f"Administrators shall be able to {simple_crud.group(5).lower()} {simple_crud.group(6).strip()}.")
            return output
        crud = re.match(r"^(add),\s*(edit),\s*and\s*(delete)\s+(.+?)(?:,\s*(manage .+?))?(?:,\s*(view .+?))?(?:,\s*and\s*(update .+?))?$", tail, flags=re.IGNORECASE)
        if crud:
            output.extend([f"Administrators shall be able to {verb.lower()} {crud.group(4).strip()}."
                           for verb in (crud.group(1), crud.group(2), crud.group(3))])
            output.extend(f"Administrators shall be able to {action.strip()}."
                          for action in crud.groups()[4:] if action)
            return output
        actions = _split_actions(tail)
        if len(actions) > 1:
            output.extend([f"Administrators shall be able to {action.rstrip('.')} .".replace(" .", ".") for action in actions])
        elif actions:
            output.append(f"Administrators shall be able to {actions[0].rstrip('.') }.")
        return output or [s]

    # Normalize common first-person wording into testable candidate wording.
    if re.match(r"^(?:I want to build|we want to develop|we want to build) an? ", s, flags=re.IGNORECASE):
        return [re.sub(r"^(?:I want to build|we want to develop|we want to build) an? ", "The project shall deliver an ", s, flags=re.IGNORECASE)]
    if re.match(r"^The website should ", s, flags=re.IGNORECASE):
        return [re.sub(r"^The website should ", "The website shall ", s, flags=re.IGNORECASE)]
    if re.match(r"^I want the website to ", s, flags=re.IGNORECASE):
        return [re.sub(r"^I want the website to ", "The website shall ", s, flags=re.IGNORECASE)]
    return [s]


def is_project_constraint(sentence: str) -> bool:
    low = sentence.lower()
    explicit_terms = ("budget", "cost", "within one month", "within a month", "deadline", "completed within", "project completed")
    return any(term in low for term in explicit_terms) or bool(re.search(r"\bby\s+(?:\d{1,2}\b|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)", low))

def classify_requirement_type(requirement: str, source_sentence: str = "") -> str:
    """Classify the engineering nature of a candidate separately from its evidence status."""
    text = str(requirement).lower()
    if is_project_constraint(source_sentence or requirement):
        return "Project constraint"
    if text.startswith(("the project shall deliver", "the project is to deliver", "the project shall develop")):
        return "Project objective"
    nfr_cues = ("mobile", "desktop", "tablet", "responsive", "modern design", "performance", "secure", "security", "accessible", "availability", "reliable", "compatible", "usability", "easy to use", "navigate", "concurrent", "simultaneous", "multiple customers", "multiple users")
    if any(cue in text for cue in ("concurrent", "simultaneous", "multiple customers", "multiple users")):
        return "Non-functional requirement"
    # Explicit system capabilities are functional even when the sentence uses "support".
    if any(cue in text for cue in ("shall be able to", "shall provide", "shall support", "shall allow", "shall display", "shall enable", "shall offer")):
        return "Functional requirement"
    business_cues = ("refund", "cancellation policy", "return policy", "rules need to be finalized", "rules need to be finalised", "must be approved", "only if", "eligibility", "business hours")
    if any(cue in text for cue in business_cues):
        return "Business rule"
    if any(cue in text for cue in nfr_cues):
        # A secure sign-in is a functional authentication capability; the
        # security qualifier does not turn the whole action into an NFR.
        if "shall be able to log in" in text or "shall be able to sign in" in text:
            return "Functional requirement"
        return "Non-functional requirement"
    if any(cue in text for cue in ("shall enter", "shall receive", "shall be available", "shall be required to")):
        return "Functional requirement"
    return "Needs review"


def analyse_request(source: str, domain: str = "other", model: Any = None) -> dict:
    if not source or not source.strip():
        raise ValueError("A non-empty original request is required.")
    candidates = []
    for sentence in split_source(source):
        if _is_analysis_instruction(sentence):
            continue
        for phrase in _atomic_phrases(sentence):
            item = classify_candidate(phrase, model)
            item["draft_classification"] = "Project constraint" if is_project_constraint(sentence) else "Explicitly stated"
            item["requirement_type"] = classify_requirement_type(phrase, sentence)
            item["evidence_quote"] = sentence
            item["evidence_audit"] = evidence_audit(phrase, sentence, source, item["requirement_type"])
            candidates.append(item)
    return {
        "schema_version": "3.0", "domain": domain, "original_request": source,
        "candidate_statements": candidates,
        "clarification_question_candidates": suggest_questions(domain, source),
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
    (("upi", "credit card", "debit card", "net banking", "payment gateway", "cash on delivery", "cod", "razorpay", "stripe", "paypal", "paytm", "phonepe", "google pay", "gpay"),
     "Payments", "Should payments be captured immediately, authorised and captured later, or handled offline?"),
    (("delivery", "deliver", "shipping", "courier", "pickup", "pick up"),
     "Fulfilment", "Which delivery or collection locations, charges and expected timelines should apply?"),
    (("admin", "dashboard", "manage products", "manage orders", "staff role"),
     "Administration", "Which staff roles can manage products, orders, refunds and user accounts?"),
    (("login", "sign in", "authentication", "otp", "passwordless"),
     "Identity", "Which sign-in methods are required, and is multi-factor authentication needed?"),
    (("notification", "email", "sms", "whatsapp", "push notification"),
     "Notifications", "Which events trigger notifications, and which channels should be used?"),
    (("report", "analytics", "dashboard metric", "sales report"),
     "Reporting", "Which metrics, filters and export formats should the reports provide?"),
    (("mobile", "android", "ios", "mobile app", "desktop app"),
     "Platforms", "Which platforms and minimum device or OS versions must be supported?"),
    (("deadline", "launch", "asap", "soon", "by 1st", "by january", "by february"),
     "Schedule", "What is the target date, and which deliverables are mandatory for the first release?")
]


def _contains_phrase(text: str, phrase: str) -> bool:
    """Match a phrase on token boundaries, not as an arbitrary substring."""
    import re
    normalized = str(phrase).lower()
    escaped = re.escape(normalized).replace(r"\ ", r"\s+")
    plural_suffix = "" if normalized.endswith("s") else "s?"
    pattern = r"(?<![a-z0-9])" + escaped + plural_suffix + r"(?![a-z0-9])"
    return re.search(pattern, str(text).lower()) is not None


def adaptive_followups(answer_rows: list[dict], already_asked: list[str] | None = None) -> list[dict]:
    """Suggest a next question from client-answer content; suggestions require reviewer approval."""
    already = {str(q).strip().lower() for q in (already_asked or [])}
    suggestions = []
    for row in answer_rows:
        decision = str(row.get("reviewer_decision", row.get("Reviewer decision", "Accepted")))
        if decision not in ("Accepted", "Needs follow-up"):
            continue
        raw_answer = str(row.get("client_answer", row.get("Client answer", ""))).strip()
        answer = raw_answer.lower()
        if not answer:
            continue
        for triggers, topic, question in FOLLOW_UP_RULES:
            if any(_contains_phrase(answer, t) for t in triggers) and question.lower() not in already:
                # Do not ask payment-method follow-ups when the client explicitly excludes online payments.
                if topic == "Payments" and any(_contains_phrase(answer, x) for x in ("no online payment", "not support online payment", "cash only", "no digital payment")):
                    continue
                suggestions.append({
                    "triggered_by_answer": str(row.get("question", row.get("Question", ""))),
                    "answer_excerpt": raw_answer[:180],
                    "topic": topic, "follow_up_question": question,
                    "linked_requirement_ids": row.get("linked_requirement_ids", ""),
                    "trigger_question_id": row.get("question_id", ""),
                    "status": "Suggested — reviewer must approve"
                })
                already.add(question.lower())
    return suggestions

DEPENDENCY_RULES = [
    (("complete checkout", "complete the checkout", "checkout process", "place an order", "place orders", "purchase online", "pay online", "online payment", "online payments", "payment gateway"),
     ("cart", "basket", "product catalogue", "browse products", "product selection"),
     "Payment/checkout depends on a product selection and cart flow being defined."),
    (("refund", "return", "cancel order", "cancel orders"),
     ("order management", "manage customer orders", "view customer orders", "order status", "order statuses", "update order statuses", "order lifecycle"),
     "Refund/return/cancellation rules depend on an order lifecycle and ownership being defined."),
    (("delivery", "shipping", "courier"),
     ("address", "delivery location", "fulfilment", "fulfillment"),
     "Delivery requires a delivery address/coverage and fulfilment process."),
    (("notification", "email alert", "sms alert", "push notification"),
     ("event", "trigger", "status change", "order status"),
     "Notifications require the events or state changes that trigger them."),
    (("analytics", "report", "reporting"),
     ("data source", "metric", "event", "record"),
     "Reports require defined data sources and metric definitions.")
]


def detect_dependencies(requirement_texts: list[str], requirement_ids: list[str] | None = None) -> list[dict]:
    lowered = [str(x).lower() for x in requirement_texts]
    ids = requirement_ids if requirement_ids and len(requirement_ids) == len(lowered) else [f"R{i+1}" for i in range(len(lowered))]
    results = []
    for i, text in enumerate(lowered):
        # Budget/deadline statements mentioning "delivery" are not fulfilment requirements.
        if is_project_constraint(text):
            continue
        # A project objective describes the product at a high level; it is not
        # itself an implementation-level checkout/payment dependency.
        if text.startswith(("the project shall deliver", "the project is to deliver", "the project shall develop")):
            continue
        for dependent_terms, prerequisite_terms, explanation in DEPENDENCY_RULES:
            if not any(_contains_phrase(text, term) for term in dependent_terms):
                continue
            # A statement that the rules remain to be finalized is a decision
            # gap, not a second executable cancellation/refund dependency.
            if "need to be finalized" in text or "need to be finalised" in text or "to be finalized" in text or "to be finalised" in text:
                continue
            # If the same requirement already states the prerequisite, do not report it as missing.
            if any(_contains_phrase(text, term) for term in prerequisite_terms):
                continue
            matched = [j + 1 for j, other in enumerate(lowered)
                       if j != i and any(_contains_phrase(other, p) for p in prerequisite_terms)]
            results.append({
                "requirement_id": ids[i],
                "dependency": explanation,
                "possible_prerequisite_ids": [ids[j-1] for j in matched],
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


def detect_conflicts(requirement_texts: list[str], requirement_ids: list[str] | None = None) -> list[dict]:
    lowered = [str(x).lower() for x in requirement_texts]
    ids = requirement_ids if requirement_ids and len(requirement_ids) == len(lowered) else [f"R{i+1}" for i in range(len(lowered))]
    results = []
    for i, left in enumerate(lowered):
        for j in range(i + 1, len(lowered)):
            right = lowered[j]
            for group_a, group_b, explanation in CONFLICT_RULES:
                if (any(_contains_phrase(left, t) for t in group_a) and any(_contains_phrase(right, t) for t in group_b)) or \
                   (any(_contains_phrase(right, t) for t in group_a) and any(_contains_phrase(left, t) for t in group_b)):
                    results.append({
                        "requirement_ids": [ids[i], ids[j]],
                        "potential_conflict": explanation,
                        "status": "Potential conflict — stakeholder review required"
                    })
    return results

def calculate_readiness(requirements: list[dict], question_rows: list[dict],
                        has_scope: bool = False, has_acceptance_criteria: bool = False,
                        evidence_audits: list[dict] | None = None,
                        primary_users: str = "", deliverables: list[dict] | None = None) -> dict:
    """Transparent definition-completeness checklist; never a prediction of project success."""
    total = len(requirements)
    reviewed = sum(str(r.get("Reviewer decision", r.get("reviewer_decision", "Pending"))) in
                   ("Approved", "Edited", "Edited and approved", "Rejected") for r in requirements)
    support_assessed = sum(str(r.get("Evidence support decision", "Pending human review")) != "Pending human review"
                           for r in requirements)
    if evidence_audits is None:
        evidence_valid = 0
    else:
        evidence_valid = sum(bool(a.get("quote_exists_exactly")) and not bool(a.get("negation_mismatch"))
                             for a in evidence_audits)
    resolved = sum(str(q.get("Clarification status", "Open")) == "Resolved" or
                   str(q.get("Reviewer decision", "Pending")) == "Accepted" for q in question_rows)
    selected_q = len(question_rows)
    deliverable_rows = [d for d in (deliverables or []) if bool(d.get("Include", True)) and str(d.get("Deliverable", "")).strip()]
    checks = [
        ("Requirements reviewed", reviewed, total),
        ("Evidence support decisions recorded", support_assessed, total),
        ("Evidence quotes attached", evidence_valid, total),
        ("Client clarifications resolved", resolved, selected_q),
        ("Primary user groups defined", int(bool(str(primary_users).strip())), 1),
        ("Deliverables listed", int(bool(deliverable_rows)), 1),
        ("Scope documented", int(bool(has_scope)), 1),
        ("Acceptance criteria documented", int(bool(has_acceptance_criteria)), 1)
    ]
    percentages = [None if denom == 0 else 100.0 * num / denom for _, num, denom in checks]
    applicable = [p for p in percentages if p is not None]
    score = round(sum(applicable) / len(applicable)) if applicable else 0
    return {
        "score": score,
        "label": "Definition checklist completion — not project readiness certification",
        "checks": [{"item": n, "completed": a, "total": b,
                    "completion_percent": None if p is None else round(p),
                    "status": "Not applicable" if p is None else "In progress" if p < 100 else "Complete"}
                   for (n, a, b), p in zip(checks, percentages)],
        "interpretation": "Use this score to locate unfinished definition and review work. It does not prove requirements are correct, complete, feasible or approved. Categories with no applicable items are excluded from the score rather than treated as completed."
    }
