"""Pure workspace, brief and export helpers used by BriefReady UI and tests."""
from __future__ import annotations
import json
from io import BytesIO
import pandas as pd
from briefready_engine import (evidence_audit, derive_deliverables, adaptive_followups,
    detect_dependencies, detect_conflicts, calculate_readiness, build_decision_log)

REQ_COLUMNS = ["ID", "Requirement wording (editable)", "Evidence quote (editable)", "Draft classification", "Ambiguity flags", "Reviewer decision", "Reviewer notes"]
Q_COLUMNS = ["Include", "Topic", "Question", "Client answer", "Reviewer decision", "Reviewer notes"]

def candidate_rows(result: dict) -> list[dict]:
    rows=[]
    for i, item in enumerate(result.get("candidate_statements", []), 1):
        rows.append({"ID": f"R{i}", "Requirement wording (editable)": item.get("candidate_text", ""),
            "Evidence quote (editable)": item.get("evidence_quote", ""),
            "Draft classification": item.get("draft_classification", "Needs review"),
            "Ambiguity flags": ", ".join(item.get("ambiguity_flags", [])) or "No automatic flag; review completeness",
            "Reviewer decision": "Pending", "Reviewer notes": ""})
    return rows

def question_rows(result: dict) -> list[dict]:
    return [{"Include": True, "Topic": q.get("topic", "General"), "Question": q.get("question", ""),
             "Client answer": "", "Reviewer decision": "Pending", "Reviewer notes": ""}
            for q in result.get("clarification_question_candidates", [])]

def build_workspace(title: str, domain: str, users: str, source: str, result: dict,
                    requirements: list[dict], questions: list[dict], brief_text: str,
                    summary: str, scope: str, acceptance: str, assumptions: str,
                    llm_result: dict | None = None, deliverables: list[dict] | None = None, scope_guard: dict | None = None) -> dict:
    reqs = [{c: r.get(c, "") for c in REQ_COLUMNS} for r in requirements]
    qs = [{c: q.get(c, "") for c in Q_COLUMNS} for q in questions]
    audits=[]
    for r in reqs:
        a=evidence_audit(str(r["Requirement wording (editable)"]),str(r["Evidence quote (editable)"]),source)
        audits.append({"ID":r["ID"], **a})
    selected=[q for q in qs if bool(q.get("Include", True))]
    answer_records=[{"question":q["Question"],"client_answer":q["Client answer"]} for q in selected]
    followups=adaptive_followups(answer_records,[q["Question"] for q in selected])
    texts=[r["Requirement wording (editable)"] for r in reqs]
    dependencies=detect_dependencies(texts); conflicts=detect_conflicts(texts)
    readiness=calculate_readiness(reqs,answer_records,bool(scope.strip()),bool(acceptance.strip()), audits)
    decisions=build_decision_log(reqs,[{"question":q["Question"],"client_answer":q["Client answer"],
        "reviewer_decision":q["Reviewer decision"],"reviewer_notes":q["Reviewer notes"]} for q in selected])
    return {"schema_version":2,"brief":{"title":title,"domain":domain,"primary_users":users,
        "original_request":source,"editable_client_ready_brief":brief_text,"summary":summary,"scope":scope,
        "acceptance_criteria":acceptance,"assumptions":assumptions},
        "analysis_result":result,"requirements":reqs,"client_clarifications":qs,
        "deliverables":deliverables or [],"evidence_audit":audits,
        "adaptive_followups":followups,"dependencies":dependencies,"potential_conflicts":conflicts,
        "readiness_checklist":readiness,"decision_log":decisions,"llm_result":llm_result,
        "limitation":result.get("important_note", ""), "scope_guard":scope_guard or {}}

def render_brief(title: str, domain: str, users: str, source: str, requirements: list[dict],
                 questions: list[dict], deliverables: list[str], manual_text: str = "") -> str:
    def block(rows):
        return "\n".join(f'- {r.get("Requirement wording (editable)","")}\n  Source: "{r.get("Evidence quote (editable)","")}"' for r in rows) or "- None identified by current checks; human review remains necessary."
    explicit=[]; unclear=[]; review=[]; suggested=[]; constraints=[]
    for r in requirements:
        cls=str(r.get("Draft classification", "")).lower()
        txt=str(r.get("Requirement wording (editable)", ""))
        is_constraint=any(k in txt.lower() for k in ["budget","cost","price","deadline","within one month","within a month","weeks","months"])
        if cls in ("explicitly stated", "project constraint"): (constraints if (is_constraint or cls=="project constraint") else explicit).append(r)
        elif cls=="unclear": unclear.append(r)
        elif cls=="suggested": suggested.append(r)
        elif cls in ("needs review","missing"): review.append(r)
    qlines=[f'- {q.get("Topic", "General")}: {q.get("Question", "")}'+(f'\n  Client answer: {q.get("Client answer", "")}' if str(q.get("Client answer","")).strip() else "") for q in questions if q.get("Include",True)]
    approval=[f'- {r.get("ID")}: {r.get("Reviewer decision","Pending")} — {r.get("Requirement wording (editable)")}' + (f'\n  Reviewer note: {r.get("Reviewer notes","")}' if str(r.get("Reviewer notes","")).strip() else "") for r in requirements]
    return f"""PROJECT BRIEF: {title}\nDOMAIN: {domain}\nPRIMARY USERS: {users or 'To be confirmed'}\n\nORIGINAL CLIENT REQUEST\n{source}\n\nEXPLICITLY STATED REQUIREMENTS — STAKEHOLDER APPROVAL STATUS SHOWN BELOW\n{block(explicit)}\n\nPROJECT CONSTRAINTS — CONFIRM FEASIBILITY\n{block(constraints)}\n\nUNCLEAR REQUIREMENTS\n{block(unclear)}\n\nMISSING DECISIONS / QUESTIONS FOR THE CLIENT\n{chr(10).join(qlines) or '- Review whether key decisions are missing.'}\n\nITEMS REQUIRING HUMAN REVIEW\n{block(review)}\n\nREQUIREMENT REVIEW DECISIONS\n{chr(10).join(approval) or '- No requirement candidates available.'}\n\nOPTIONAL SUGGESTIONS — NOT CLIENT REQUIREMENTS\n{block(suggested)}\n\nDELIVERABLES CHECKLIST — EDIT AND CONFIRM\n{chr(10).join('- [ ] '+d for d in deliverables) or '- [ ] Identify deliverables with the client.'}\n\nIMPORTANT: This is an AI-assisted draft. Explicitly stated means present in the request, not approved or independently verified. Quote matching and lexical overlap do not prove semantic correctness. Confirm requirements and decisions with the client before development."""

def export_xlsx(payload: dict) -> bytes:
    b=BytesIO(); brief=payload["brief"]
    with pd.ExcelWriter(b,engine="openpyxl") as w:
        pd.DataFrame([brief]).to_excel(w,index=False,sheet_name="Brief")
        for key,sheet in [("requirements","Requirements"),("evidence_audit","Evidence Audit"),("client_clarifications","Client Clarifications"),("deliverables","Deliverables"),("adaptive_followups","Adaptive Follow-ups"),("dependencies","Dependencies"),("potential_conflicts","Potential Conflicts"),("decision_log","Decision Log")]:
            pd.DataFrame(payload.get(key,[])).to_excel(w,index=False,sheet_name=sheet)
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
