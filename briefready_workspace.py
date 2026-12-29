"""Pure workspace, brief and export helpers used by BriefReady UI and tests."""
from __future__ import annotations
import json
import re
from io import BytesIO
import pandas as pd
from briefready_engine import (evidence_audit, derive_deliverables, adaptive_followups,
    detect_dependencies, detect_conflicts, calculate_readiness, build_decision_log)

REQ_COLUMNS = ["ID", "Requirement wording (editable)", "Evidence quote (editable)", "Requirement type", "Draft classification", "Ambiguity flags", "Reviewer decision", "Reviewer notes", "Evidence support decision", "Evidence review notes", "Clarification evidence"]
Q_COLUMNS = ["ID", "Include", "Topic", "Question", "Linked requirement IDs", "Clarification status", "Client answer", "Reviewer decision", "Reviewer notes"]


def infer_primary_users(source: str) -> str:
    """Infer only user groups explicitly named in the client request."""
    low = str(source).lower()
    groups = []
    if re.search(r"\bcustomer(s)?\b|\bbuyer(s)?\b|\bshopper(s)?\b", low):
        groups.append("Customers / shoppers")
    if re.search(r"\badmin(istrator)?s?\b", low):
        groups.append("Administrators")
    if re.search(r"\bstaff\b|\bmanager(s)?\b", low):
        groups.append("Staff / managers")
    return ", ".join(dict.fromkeys(groups))

def normalize_requirement_rows(rows: list[dict]) -> list[dict]:
    """Backfill fields introduced in later releases without overwriting reviewer data."""
    defaults = {
        "ID": "", "Requirement wording (editable)": "", "Evidence quote (editable)": "",
        "Requirement type": "Needs review", "Draft classification": "Needs review",
        "Ambiguity flags": "", "Reviewer decision": "Pending", "Reviewer notes": "",
        "Evidence support decision": "Pending human review", "Evidence review notes": "",
        "Clarification evidence": "",
    }
    normalized = []
    for source_row in rows:
        row = dict(source_row)
        for key, default in defaults.items():
            value = row.get(key)
            if key not in row or value is None or (key in {"Requirement type", "Draft classification", "Reviewer decision", "Evidence support decision"} and not str(value).strip()):
                row[key] = default
        normalized.append(row)
    return normalized


def normalize_question_rows(rows: list[dict]) -> list[dict]:
    """Backfill clarification lifecycle fields for workspaces saved by older versions."""
    defaults = {
        "ID": "", "Include": True, "Topic": "General", "Question": "",
        "Linked requirement IDs": "", "Clarification status": "Open", "Client answer": "",
        "Reviewer decision": "Pending", "Reviewer notes": "",
    }
    normalized = []
    for source_row in rows:
        row = dict(source_row)
        for key, default in defaults.items():
            value = row.get(key)
            if key not in row or value is None or (key in {"Clarification status", "Reviewer decision"} and not str(value).strip()):
                row[key] = default
        row["answer_history"] = list(row.get("answer_history", []) or [])
        legacy_answer = str(row.get("Client answer", "")).strip()
        if legacy_answer and row.get("Clarification status") == "Open":
            decision = str(row.get("Reviewer decision", "Pending"))
            try:
                row["Clarification status"] = clarification_status_for_decision(decision)
            except ValueError:
                row["Clarification status"] = "Answered"
        if legacy_answer and not row["answer_history"]:
            row["answer_history"].append({
                "round": 1, "recorded_at": "", "legacy_timestamp_unavailable": True,
                "client_answer": legacy_answer,
                "reviewer_decision": str(row.get("Reviewer decision", "Pending")),
                "reviewer_notes": str(row.get("Reviewer notes", "")),
                "linked_requirement_ids": str(row.get("Linked requirement IDs", "")),
            })
        normalized.append(row)
    return normalized


def _ensure_sequential_ids(rows: list[dict], prefix: str) -> tuple[list[dict], bool]:
    """Preserve valid stable IDs and assign unique IDs to blank/duplicate editor rows."""
    copied = [dict(row) for row in rows]
    used: set[str] = set()
    changed = False
    pattern = re.compile(rf"{re.escape(prefix)}(\d+)$")
    next_number = max((int(match.group(1)) for row in copied
                       if (match := pattern.fullmatch(str(row.get("ID", "")).strip()))), default=0) + 1
    for row in copied:
        current = str(row.get("ID", "")).strip()
        if current and pattern.fullmatch(current) and current not in used:
            row["ID"] = current
            used.add(current)
            continue
        while f"{prefix}{next_number}" in used:
            next_number += 1
        row["ID"] = f"{prefix}{next_number}"
        used.add(row["ID"])
        next_number += 1
        changed = True
    return copied, changed


def ensure_requirement_ids(rows: list[dict]) -> tuple[list[dict], bool]:
    return _ensure_sequential_ids(rows, "R")


def ensure_question_ids(rows: list[dict]) -> tuple[list[dict], bool]:
    return _ensure_sequential_ids(rows, "Q")


def candidate_rows(result: dict) -> list[dict]:
    rows=[]
    for i, item in enumerate(result.get("candidate_statements", []), 1):
        rows.append({"ID": f"R{i}", "Requirement wording (editable)": item.get("candidate_text", ""),
            "Evidence quote (editable)": item.get("evidence_quote", ""),
            "Requirement type": item.get("requirement_type", "Needs review"),
            "Draft classification": item.get("draft_classification", "Needs review"),
            "Ambiguity flags": ", ".join(item.get("ambiguity_flags", [])) or "No automatic flag; review completeness",
            "Reviewer decision": "Pending", "Reviewer notes": "", "Evidence support decision": "Pending human review", "Evidence review notes": "", "Clarification evidence": ""})
    return rows

def _question_requirement_links(topic: str, question: str, candidates: list[dict]) -> str:
    import re
    topic_text = f"{topic} {question}".lower()
    topic_key = str(topic).lower()
    if "payment" in topic_key or "checkout" in topic_key:
        terms = ("payment", "checkout")
    elif "fulfilment" in topic_key or "fulfillment" in topic_key:
        terms = ("place order", "delivery address", "delivery location", "shipping", "fulfilment", "fulfillment", "collect", "pickup")
    elif "catalogue" in topic_key or "catalog" in topic_key or "stock" in topic_key:
        terms = ("admin dashboard", "add products", "edit products", "delete products", "manage products", "stock", "inventory")
    elif "order lifecycle" in topic_key or "cancellation" in topic_key or "refund" in topic_key:
        terms = ("place order", "view customer orders", "manage customer orders",
                 "update order statuses", "track their order status",
                 "order cancellation", "cancel order", "refund")
    elif any(x in topic_key for x in ("role", "permission", "identity", "access")):
        terms = ("admin", "login", "register", "user", "role")
    else:
        terms = tuple(re.findall(r"[a-z0-9]+", topic_text))
    matched = []
    for i, item in enumerate(candidates, 1):
        candidate = str(item.get("candidate_text", "")).lower()
        for term in terms:
            if ("add products" in term or "edit products" in term or "delete products" in term or "manage products" in term) and not any(actor in candidate for actor in ("administrator", "admin")):
                continue
            pattern = r"(?<![a-z0-9])" + re.escape(term).replace(r"\ ", r"\s+") + ("" if term.endswith("s") else "s?") + r"(?![a-z0-9])"
            if re.search(pattern, candidate):
                matched.append(f"R{i}")
                break
    return ", ".join(matched)


def question_rows(result: dict) -> list[dict]:
    rows=[]
    candidates = result.get("candidate_statements", [])
    for i, q in enumerate(result.get("clarification_question_candidates", []), 1):
        topic = q.get("topic", "General")
        question = q.get("question", "")
        rows.append({"ID": f"Q{i}", "Include": True, "Topic": topic,
            "Question": question, "Linked requirement IDs": _question_requirement_links(topic, question, candidates),
            "Clarification status": "Open", "Client answer": "",
            "Reviewer decision": "Pending", "Reviewer notes": "", "answer_history": []})
    return rows


def invalid_question_requirement_links(questions: list[dict], requirements: list[dict]) -> list[dict]:
    """Return clarification rows that reference requirement IDs absent from the current workspace."""
    known = {str(row.get("ID", "")).strip().upper() for row in requirements if str(row.get("ID", "")).strip()}
    invalid = []
    for question in questions:
        linked = [part.strip().upper() for part in str(question.get("Linked requirement IDs", "")).split(",") if part.strip()]
        missing = [item for item in linked if item not in known]
        if missing:
            invalid.append({"question_id": question.get("ID", ""), "missing_requirement_ids": missing})
    return invalid


def clarification_status_for_decision(decision: str) -> str:
    """Map a recorded reviewer decision to an unambiguous clarification status."""
    statuses = {
        "Accepted": "Resolved",
        "Needs follow-up": "Needs follow-up",
        "Rejected": "Rejected",
        "Pending": "Answered",
    }
    if decision not in statuses:
        raise ValueError(f"Unsupported clarification reviewer decision: {decision}")
    return statuses[decision]


def analysis_matches_inputs(result: dict | None, source: str, domain: str) -> bool:
    """Return true only when analysis was generated for the current request and domain."""
    return bool(result and result.get("original_request", source) == source
                and result.get("domain", domain) == domain)


def evidence_review_flag(audit: dict, support_decision: str, clarification_evidence: str = "") -> str:
    """Explain where a human evidence decision needs attention without auto-judging semantics."""
    decision = str(support_decision or "Pending human review").strip()
    has_clarification = bool(str(clarification_evidence or "").strip())
    if audit.get("audit_status") == "Invalid evidence quote":
        if has_clarification:
            return "Original quote is not an exact source excerpt; review the separately recorded accepted clarification before approval."
        return "Review required: quote is empty or not an exact source excerpt."
    if audit.get("negation_mismatch"):
        return "High priority: requirement and source quote differ in negation; inspect for contradiction."
    if decision == "Pending human review":
        return "Review required: no human evidence-support decision has been recorded."
    if decision == "Directly supported":
        if audit.get("audit_status") == "Weak lexical match" and audit.get("objective_context_status") != "Strong objective-level alignment":
            return "Check justification: little wording overlap supports the direct-support decision."
        if audit.get("objective_context_status") == "Strong objective-level alignment":
            return "Context heuristic aligns; this is not semantic proof. Retain a human rationale."
        return "Human decision recorded; automated checks do not prove semantic support."
    if decision == "Partially supported":
        return "Review required: identify which details are supported and which remain assumptions."
    if decision in {"Inferred", "Unsupported", "Contradicted"}:
        if has_clarification:
            return "Original quote does not fully support this item; accepted clarification is recorded separately. Reassess the requirement against that answer before treating it as confirmed."
        return "Do not present as client-confirmed; keep in the human-review section."
    return "Review the evidence decision and rationale."


def apply_accepted_clarification(requirements: list[dict], question: dict, answer: str, round_number: int) -> list[dict]:
    """Attach an accepted client answer to explicitly linked requirements without overwriting original evidence."""
    updated = [dict(row) for row in requirements]
    linked = {part.strip().upper() for part in str(question.get("Linked requirement IDs", "")).split(",") if part.strip()}
    if not linked:
        return updated
    evidence_line = f"{question.get('ID', 'Q?')} · Round {round_number}: {answer.strip()}"
    for row in updated:
        if str(row.get("ID", "")).upper() not in linked:
            continue
        existing = str(row.get("Clarification evidence", "")).strip()
        entries = [x.strip() for x in existing.split("\n") if x.strip()]
        if evidence_line not in entries:
            entries.append(evidence_line)
        row["Clarification evidence"] = "\n".join(entries)
        row["Draft classification"] = "Clarified by client"
        # Accepted clarification changes the evidence set; both support and approval
        # decisions must be reviewed again against the updated requirement context.
        row["Reviewer decision"] = "Pending"
        row["Evidence support decision"] = "Pending human review"
        evidence_note = f"Accepted clarification {question.get('ID', 'Q?')} round {round_number} added; re-review evidence support against the original quote and clarification evidence."
        old_evidence_note = str(row.get("Evidence review notes", "")).strip()
        if evidence_note not in old_evidence_note:
            row["Evidence review notes"] = (old_evidence_note + "\n" + evidence_note).strip()
        note = "Accepted client clarification attached. Update the requirement wording if needed, then review evidence support and approval again."
        old_note = str(row.get("Reviewer notes", "")).strip()
        if note not in old_note:
            row["Reviewer notes"] = (old_note + "\n" + note).strip()
    return updated

def build_workspace(title: str, domain: str, users: str, source: str, result: dict,
                    requirements: list[dict], questions: list[dict], brief_text: str,
                    summary: str, scope: str, acceptance: str, assumptions: str,
                    llm_result: dict | None = None, deliverables: list[dict] | None = None, scope_guard: dict | None = None, semantic_reviews: dict | None = None) -> dict:
    reqs = [{c: r.get(c, "") for c in REQ_COLUMNS} for r in requirements]
    qs = [{**{c: q.get(c, "") for c in Q_COLUMNS},
           "answer_history": list(q.get("answer_history", []) or [])} for q in questions]
    audits=[]
    for r in reqs:
        a=evidence_audit(str(r["Requirement wording (editable)"]),str(r["Evidence quote (editable)"]),source,
                         str(r.get("Requirement type", "")))
        support_decision = str(r.get("Evidence support decision", "Pending human review"))
        audits.append({"ID":r["ID"], **a,
            "evidence_support_decision": support_decision,
            "evidence_review_notes": str(r.get("Evidence review notes", "")),
            "evidence_review_flag": evidence_review_flag(a, support_decision, r.get("Clarification evidence", ""))})
    selected=[q for q in qs if bool(q.get("Include", True))]
    answer_records=[]
    for q in selected:
        history = q.get("answer_history", []) or []
        if history:
            for event in history:
                answer = str(event.get("client_answer", "")).strip()
                if answer:
                    answer_records.append({"question": q["Question"], "client_answer": answer,
                        "linked_requirement_ids": event.get("linked_requirement_ids", q.get("Linked requirement IDs", "")),
                        "question_id": q.get("ID", ""), "reviewer_decision": event.get("reviewer_decision", "Pending")})
        else:
            answer = str(q.get("Client answer", "")).strip()
            if answer:
                answer_records.append({"question": q["Question"], "client_answer": answer,
                    "linked_requirement_ids": q.get("Linked requirement IDs", ""), "question_id": q.get("ID", ""),
                    "reviewer_decision": q.get("Reviewer decision", "Pending")})
    followups=adaptive_followups(answer_records,[q["Question"] for q in selected])
    texts=[r["Requirement wording (editable)"] for r in reqs]
    requirement_ids=[str(r.get("ID", f"R{i+1}")) for i,r in enumerate(reqs)]
    dependencies=detect_dependencies(texts, requirement_ids); conflicts=detect_conflicts(texts, requirement_ids)
    resolved_users = str(users).strip() or infer_primary_users(source)
    readiness=calculate_readiness(reqs,selected,bool(scope.strip()),bool(acceptance.strip()), audits,
                                  primary_users=resolved_users, deliverables=deliverables or [])
    for followup in followups:
        source_answer = next((a for a in answer_records if a.get("question") == followup.get("triggered_by_answer")), {})
        followup["linked_requirement_ids"] = source_answer.get("linked_requirement_ids", "")
        followup["trigger_question_id"] = source_answer.get("question_id", "")
    semantic_decisions = {str(r.get("ID", "")): {
        "decision": r.get("Evidence support decision", "Pending human review"),
        "notes": r.get("Evidence review notes", ""),
        "clarification_evidence": r.get("Clarification evidence", "")
    } for r in reqs}
    decisions=build_decision_log(reqs,[{"question":q["Question"],"client_answer":q["Client answer"],
        "reviewer_decision":q["Reviewer decision"],"reviewer_notes":q["Reviewer notes"]} for q in selected])
    clarification_history=[]
    for q in selected:
        for event in q.get("answer_history", []):
            clarification_history.append({"Question ID":q.get("ID"), "Topic":q.get("Topic"),
                "Question":q.get("Question"), **event})
    return {"schema_version":2,"brief":{"title":title,"domain":domain,"primary_users":resolved_users,
        "original_request":source,"editable_client_ready_brief":brief_text,"summary":summary,"scope":scope,
        "acceptance_criteria":acceptance,"assumptions":assumptions},
        "analysis_result":result,"requirements":reqs,"client_clarifications":qs,
        "deliverables":deliverables or [],"evidence_audit":audits,
        "adaptive_followups":followups,"dependencies":dependencies,"potential_conflicts":conflicts,
        "readiness_checklist":readiness,"decision_log":decisions,"llm_result":llm_result,
        "limitation":result.get("important_note", ""), "scope_guard":scope_guard or {},
        "semantic_reviews":semantic_reviews or {}, "semantic_evidence_decisions":semantic_decisions,
        "clarification_history":clarification_history}

def sync_generated_brief(current_text: str, previous_generated_text: str,
                         new_generated_text: str) -> tuple[str, str, bool]:
    """Refresh an untouched generated brief while preserving any manual edits.

    Returns (text_to_show, latest_generated_baseline, was_refreshed).
    A non-empty brief with no known generated baseline is treated as user-owned
    text (for example, a brief restored from an older saved workspace).
    """
    current = str(current_text or "")
    previous = str(previous_generated_text or "")
    generated = str(new_generated_text or "")
    if not current.strip() or (previous and current == previous):
        return generated, generated, True
    return current, previous, False


def render_brief(title: str, domain: str, users: str, source: str, requirements: list[dict],
                 questions: list[dict], deliverables: list[str], manual_text: str = "") -> str:
    def block(rows):
        lines=[]
        for r in rows:
            line=f'- [{r.get("Requirement type", "Needs review")}] {r.get("Requirement wording (editable)", "")}'
            quote=str(r.get("Evidence quote (editable)", "")).strip()
            support=str(r.get("Evidence support decision", "Pending human review"))
            notes=str(r.get("Evidence review notes", "")).strip()
            clarification=str(r.get("Clarification evidence", "")).strip()
            if quote:
                line += f'\n  Original source: "{quote}"'
            line += f'\n  Evidence support review: {support}'
            if notes:
                line += f'\n  Evidence review note: {notes}'
            if clarification:
                line += f'\n  Accepted clarification evidence: {clarification.replace(chr(10), " | ")}'
            lines.append(line)
        return "\n".join(lines) or "- None identified by current checks; human review remains necessary."

    explicit=[]; clarified=[]; unclear=[]; review=[]; suggested=[]; constraints=[]
    for r in requirements:
        cls=str(r.get("Draft classification", "")).lower()
        txt=str(r.get("Requirement wording (editable)", ""))
        support=str(r.get("Evidence support decision", "Pending human review"))
        is_constraint=any(k in txt.lower() for k in ["budget","project cost","deadline","delivery timeline","completed within","within one month","within a month","weeks","months"])
        if cls == "clarified by client":
            clarified.append(r)
            if support in ("Inferred", "Unsupported", "Contradicted"):
                review.append(r)
        elif support in ("Inferred", "Unsupported", "Contradicted"):
            review.append(r)
        elif cls in ("explicitly stated", "project constraint"):
            (constraints if (is_constraint or cls=="project constraint") else explicit).append(r)
        elif cls == "unclear": unclear.append(r)
        elif cls == "suggested": suggested.append(r)
        else: review.append(r)

    qlines=[]
    for q in questions:
        if not q.get("Include", True):
            continue
        status = str(q.get("Clarification status", "Open")).strip().lower()
        decision = str(q.get("Reviewer decision", "Pending")).strip().lower()
        if status == "resolved" and decision == "accepted":
            continue
        line=f'- {q.get("Topic", "General")}: {q.get("Question", "")} [{q.get("Clarification status", "Open")}]'
        if str(q.get("Client answer", "")).strip():
            line += f'\n  Client answer: {q.get("Client answer", "")} ({q.get("Reviewer decision", "Pending")})'
        qlines.append(line)
    approval=[f'- {r.get("ID")}: {r.get("Reviewer decision","Pending")} — {r.get("Requirement wording (editable)")}' + (f'\n  Reviewer note: {r.get("Reviewer notes","")}' if str(r.get("Reviewer notes","")).strip() else "") for r in requirements]
    resolved_users = str(users).strip() or infer_primary_users(source)
    return f"""PROJECT BRIEF: {title}
DOMAIN: {domain}
PRIMARY USERS: {resolved_users or 'To be confirmed'}

ORIGINAL CLIENT REQUEST
{source}

EXPLICITLY STATED REQUIREMENT CANDIDATES — NOT AUTOMATICALLY APPROVED
{block(explicit)}

CLIENT-CLARIFIED REQUIREMENTS — RE-REVIEW BEFORE APPROVAL
{block(clarified)}

PROJECT CONSTRAINTS — CONFIRM FEASIBILITY
{block(constraints)}

UNCLEAR REQUIREMENTS
{block(unclear)}

MISSING DECISIONS / QUESTIONS FOR THE CLIENT
{chr(10).join(qlines) or '- Review whether key decisions are missing.'}

ITEMS REQUIRING HUMAN REVIEW (INCLUDING INFERRED OR UNSUPPORTED ITEMS)
{block(review)}

REQUIREMENT REVIEW DECISIONS
{chr(10).join(approval) or '- No requirement candidates available.'}

OPTIONAL SUGGESTIONS — NOT CLIENT REQUIREMENTS
{block(suggested)}

DELIVERABLES CHECKLIST — EDIT AND CONFIRM
{chr(10).join('- [ ] '+d for d in deliverables) or '- [ ] Identify deliverables with the client.'}

IMPORTANT: This is an AI-assisted draft. Explicitly stated means present in the original request, not approved or independently verified. Original evidence and accepted clarification evidence are kept separate. Lexical overlap does not prove semantic support. Human evidence review and stakeholder approval are required before development."""

def export_xlsx(payload: dict) -> bytes:
    b=BytesIO(); brief=payload["brief"]
    with pd.ExcelWriter(b,engine="openpyxl") as w:
        pd.DataFrame([brief]).to_excel(w,index=False,sheet_name="Brief")
        for key,sheet in [("requirements","Requirements"),("evidence_audit","Evidence Audit"),("client_clarifications","Client Clarifications"),("clarification_history","Clarification History"),("deliverables","Deliverables"),("adaptive_followups","Adaptive Follow-ups"),("dependencies","Dependencies"),("potential_conflicts","Potential Conflicts"),("decision_log","Decision Log")]:
            pd.DataFrame(payload.get(key,[])).to_excel(w,index=False,sheet_name=sheet)
        semantic=payload.get("semantic_reviews",{}) or {}
        pd.DataFrame([{"ID":k, **v} for k,v in semantic.items()]).to_excel(w,index=False,sheet_name="Semantic Reviews")
        scope=payload.get("scope_guard",{}) or {}
        pd.DataFrame(scope.get("requirements",[])).to_excel(w,index=False,sheet_name="Scope Baseline")
        history=[]
        for batch in scope.get("history",[]):
            for decision in batch.get("decisions",[]):
                history.append({"recorded_at":batch.get("recorded_at"),"version_from":batch.get("version_from"),"change_request":batch.get("change_request"),**decision})
        pd.DataFrame(history).to_excel(w,index=False,sheet_name="Scope Change History")
        pd.DataFrame(payload.get("readiness_checklist",{}).get("checks",[])).to_excel(w,index=False,sheet_name="Readiness Checklist")
    return b.getvalue()

def export_json(payload: dict) -> str:
    return json.dumps(payload,ensure_ascii=False,indent=2,default=str)
