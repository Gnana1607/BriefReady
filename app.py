from __future__ import annotations
import json
import os
from pathlib import Path
import pandas as pd
import streamlit as st
import joblib
from briefready_config import apply_streamlit_secrets
from briefready_engine import analyse_request, evidence_audit, derive_deliverables, adaptive_followups
from briefready_llm import configured as llm_configured, extract_requirements, verify_evidence
from briefready_store import (save_project, list_projects, load_project, delete_project, init_store, database_backend, migrate_to_public_demo_workspace,
    create_client_invite, get_client_invite, submit_client_response, list_client_responses, mark_client_response_integrated)
from briefready_workspace import (candidate_rows, question_rows, build_workspace,
    render_brief, export_xlsx, export_json, REQ_COLUMNS, Q_COLUMNS, apply_accepted_clarification,
    evidence_review_flag, clarification_status_for_decision, analysis_matches_inputs,
    ensure_requirement_ids, ensure_question_ids, normalize_requirement_rows, normalize_question_rows,
    invalid_question_requirement_links, sync_generated_brief)
from scopeguard import create_baseline, compare_change_request, apply_change_decisions

# Streamlit Community Cloud stores configured values in st.secrets; load them
# before the database engine is initialized. Explicit process env vars win.
try:
    apply_streamlit_secrets(st.secrets, os.environ)
except Exception:
    pass

ROOT=Path(__file__).parent
DOMAINS=["E-commerce","Education","Healthcare","Food services","Travel","Personal finance","Other"]
try: MODEL=joblib.load(ROOT/"briefready_ambiguity_baseline.joblib")
except Exception: MODEL=None

# Public judge/demo mode: no account, login, signup, or OTP is required.
# All browser visitors share the public demo workspace (owner_id=0).
AUTH_REQUIRED = False
migrate_to_public_demo_workspace()

st.set_page_config(page_title="BriefReady — Evidence-to-agreement workspace",page_icon="🧭",layout="wide",initial_sidebar_state="expanded")
if st.session_state.pop("_clear_client_portal_answer", False):
    st.session_state.pop("client_portal_answer", None)

# A client invite is a narrowly scoped bearer link: it exposes only open
# clarification questions, never the private workspace or reviewer decisions.
client_token = st.query_params.get("client", "")
if client_token:
    st.title("BriefReady · Client clarification")
    invite = get_client_invite(client_token)
    if not invite:
        st.error("This client link is invalid, expired or revoked. Ask the project owner for a new link.")
    else:
        st.subheader(invite["project_title"])
        st.caption(f"{invite['domain']} · Link expires {invite['expires_at'][:10]}")
        st.write("Please answer the open project questions below. Your response will be sent to the project owner for review; it will not automatically change the agreed scope.")
        if st.session_state.pop("client_portal_last_submission", False):
            st.success("Your answer has been submitted to the project owner for review.")
        st.info("This link provides access only to the clarification questions. Do not include passwords, payment details or other confidential information.")
        if invite["questions"]:
            question_options = {f"{q['id']} · {q['topic']}": q for q in invite["questions"]}
            selected_question = st.selectbox("Question", list(question_options), key="client_portal_question")
            question = question_options[selected_question]
            st.markdown(f"**{question['question']}**")
            client_answer = st.text_area("Your answer", key="client_portal_answer", height=150,
                                         placeholder="Enter your answer or decision...")
            if st.button("Submit answer", type="primary", disabled=not client_answer.strip()):
                try:
                    submit_client_response(client_token, question["id"], client_answer)
                    st.session_state["client_portal_last_submission"] = True
                    st.session_state["_clear_client_portal_answer"] = True
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        else:
            st.success("There are no open clarification questions on this project.")
    st.stop()

# Owner 0 is the shared, unauthenticated public demo workspace. The store maps
# legacy unowned projects to this same owner so existing demo data remains visible.
OWNER_ID = 0

st.markdown("""
<style>
.brand-lockup{display:flex;align-items:center;gap:12px;margin:0 0 1.2rem 0;padding:4px 0 16px;border-bottom:1px solid #E4E8F1}
.brand-mark{width:38px;height:38px;display:grid;place-items:center;border-radius:12px;background:linear-gradient(145deg,#315CF5,#6D83FF);color:#fff;font-size:21px;font-weight:800;box-shadow:0 6px 18px rgba(49,92,245,.20)}
.brand-name{font-size:18px;font-weight:750;letter-spacing:-.5px;color:#172033;line-height:1.15}
.brand-subtitle,.sidebar-kicker,.section-eyebrow,.hero-kicker{font-size:10px;font-weight:750;letter-spacing:1.25px;color:#64708A}
.hero-note{padding:18px 20px;border:1px solid #E1E7F4;border-radius:16px;background:linear-gradient(145deg,#FFFFFF,#F0F4FF);color:#24314D;line-height:1.55}
.hero-note strong{display:inline-block;margin:6px 0 2px;font-size:18px;letter-spacing:-.3px;color:#172033}
.hero-note span:last-child{font-size:12px;color:#64708A}
.section-eyebrow{margin-bottom:6px;color:#315CF5}
.sidebar-kicker{margin:0 0 8px;color:#64708A}
/* Clear, compact workspace navigation */
.stTabs [data-baseweb="tab-list"]{gap:8px;border-bottom:1px solid #E5E9F2;padding:0 2px;overflow-x:auto;scrollbar-width:thin}
.stTabs [data-baseweb="tab"]{height:46px;padding:0 14px;border-radius:10px 10px 0 0;background:transparent;color:#526078;font-size:14px;font-weight:600;white-space:nowrap;border-bottom:3px solid transparent}
.stTabs [data-baseweb="tab"]:hover{color:#315CF5;background:#F4F6FF}
.stTabs [aria-selected="true"]{color:#315CF5!important;background:#F2F5FF!important;border-bottom:3px solid #315CF5!important}
.stTabs [data-baseweb="tab-highlight"]{background:#315CF5;height:3px}
.stTabs [data-baseweb="tab-border"]{background:#E5E9F2}
@media(max-width:800px){.hero-note{margin-top:12px}.brand-lockup{margin-bottom:.6rem}.stTabs [data-baseweb="tab"]{padding:0 10px;font-size:13px}}
</style>
""", unsafe_allow_html=True)

# Session state is the active workspace; SQLite stores versioned snapshots of every editable field.
DEFAULTS={"domain_input":"E-commerce","title_input":"Project brief","users_input":"","request_input":"",
 "active_project_id":None,"analysis_result":None,"requirements_data":None,"questions_data":None,
 "brief_text":"","brief_generated_text":"","summary_text":"","scope_text":"","acceptance_text":"","assumptions_text":"","deliverables_data":None,"llm_result":None,"semantic_reviews":{},"scope_guard":{},"scope_change_result":None}
for k,v in DEFAULTS.items():
    if k not in st.session_state: st.session_state[k]=v
# Widget state resets requested by a previous interaction are applied before widgets are instantiated.
if st.session_state.pop("_reset_requirements_editor", False):
    st.session_state.pop("requirements_editor", None)
if st.session_state.pop("_reset_questions_editor", False):
    st.session_state.pop("questions_editor_v4", None)
if st.session_state.pop("_reset_response_fields", False):
    for response_key in ("clarification_response_text", "clarification_response_note", "clarification_response_decision"):
        st.session_state.pop(response_key, None)

def load_selected_callback(labels):
    label=st.session_state.get("project_choice","— Select —")
    if label=="— Select —" or label not in labels: return
    record=load_project(labels[label], owner_id=OWNER_ID)
    if record:
        hydrate(record["payload"],record["id"])
        st.session_state["load_notice"]=f"Complete workspace #{record['id']} restored."

def start_new_callback():
    st.session_state.pop("client_invite_url", None)
    st.session_state.pop("client_invite_expires", None)
    for k,v in DEFAULTS.items(): st.session_state[k]=v
    st.session_state["project_choice"] = "— Select —"
    st.session_state.pop("load_notice", None)
    reset_editor_keys()

def reset_editor_keys():
    for k in ["requirements_editor", "questions_editor_v4", "deliverables_editor", "brief_editor",
              "summary_editor", "scope_editor", "acceptance_editor", "assumptions_editor",
              "semantic_requirement_choice", "scope_change_input", "scopeguard_review_editor",
              "clarification_response_question", "clarification_response_text",
              "clarification_response_note", "clarification_response_decision",
              "client_response_review_choice", "client_response_review_decision", "client_response_review_note"]:
        st.session_state.pop(k, None)



def hydrate(payload, project_id):
    st.session_state.pop("client_invite_url", None)
    st.session_state.pop("client_invite_expires", None)
    b=payload.get("brief",{})
    st.session_state["active_project_id"]=project_id
    st.session_state["domain_input"]=b.get("domain","Other")
    st.session_state["title_input"]=b.get("title","Project brief")
    st.session_state["users_input"]=b.get("primary_users","")
    st.session_state["request_input"]=b.get("original_request","")
    st.session_state["analysis_result"]=payload.get("analysis_result") or {
        "schema_version":"restored","domain":b.get("domain","Other"),"original_request":b.get("original_request",""),
        "candidate_statements":[{"candidate_text":r.get("Requirement wording (editable)",""),"evidence_quote":r.get("Evidence quote (editable)",""),
          "draft_classification":r.get("Draft classification","Needs review"),"ambiguity_flags":str(r.get("Ambiguity flags","")).split(", ")}
          for r in payload.get("requirements",[])],
        "clarification_question_candidates":[{"topic":q.get("Topic","General"),"question":q.get("Question","")} for q in payload.get("client_clarifications",[])],
        "important_note":payload.get("limitation","")}
    st.session_state["requirements_data"]=payload.get("requirements",[])
    st.session_state["questions_data"]=payload.get("client_clarifications",[])
    st.session_state["brief_text"]=b.get("editable_client_ready_brief","")
    # Older saved briefs may contain manual edits; do not overwrite them automatically.
    st.session_state["brief_generated_text"]=""
    st.session_state["summary_text"]=b.get("summary","")
    st.session_state["scope_text"]=b.get("scope","")
    st.session_state["acceptance_text"]=b.get("acceptance_criteria","")
    st.session_state["assumptions_text"]=b.get("assumptions","")
    st.session_state["llm_result"]=payload.get("llm_result")
    st.session_state["semantic_reviews"]=payload.get("semantic_reviews", {}) or {}
    st.session_state["deliverables_data"]=payload.get("deliverables")
    st.session_state["scope_guard"]=payload.get("scope_guard", {}) or {}
    st.session_state["scope_change_result"]=None
    reset_editor_keys()

# Apply workspace hydration only at the start of a rerun, before any widgets
# using these session-state keys are instantiated.
pending_hydration = st.session_state.pop("_pending_workspace_hydration", None)
if pending_hydration:
    hydrate(pending_hydration["payload"], pending_hydration["project_id"])

# Product shell: calm, editorial hierarchy with a focused workspace canvas.
st.markdown("""
<div class="brand-lockup">
  <div class="brand-mark">B</div>
  <div><div class="brand-name">BriefReady</div><div class="brand-subtitle">EVIDENCE-TO-AGREEMENT WORKSPACE</div></div>
</div>
""", unsafe_allow_html=True)
hero_left, hero_right = st.columns([5, 2], vertical_alignment="center")
with hero_left:
    st.title("Clarify the brief. Protect the agreed scope.")
    st.markdown("Turn informal client requests into evidence-linked scope, then review later changes against what was agreed.")
with hero_right:
    st.markdown("<div class='hero-note'><span class='hero-kicker'>HUMAN-IN-THE-LOOP</span><br><strong>Evidence first.</strong><br><span>AI-assisted drafts. Human-reviewed scope decisions.</span></div>", unsafe_allow_html=True)
st.caption("BriefReady creates reviewable drafts, not verified specifications. Stakeholder validation remains essential.")

with st.sidebar:
    st.markdown("<div class='sidebar-kicker'>WORKSPACE SETTINGS</div>", unsafe_allow_html=True)
    st.subheader("Project context")
    st.selectbox("Domain",DOMAINS,key="domain_input")
    st.text_input("Brief title",key="title_input")
    st.text_input("Primary users",key="users_input",placeholder="Optional")
    st.divider(); st.subheader("Saved workspaces")
    projects=list_projects(owner_id=OWNER_ID)
    if projects:
        labels={f"#{p['id']} · {p['title']} · {p['domain']}":p["id"] for p in projects}
        chosen=st.selectbox("Select a saved project",["— Select —"]+list(labels),key="project_choice")
        c1,c2=st.columns(2)
        with c1:
            st.button("Load",disabled=chosen=="— Select —",use_container_width=True,on_click=load_selected_callback,args=(labels,))
        with c2:
            if st.button("Delete",disabled=chosen=="— Select —",use_container_width=True):
                delete_project(labels[chosen], owner_id=OWNER_ID); st.success("Project deleted."); st.rerun()
        if st.session_state.get("load_notice"):
            st.success(st.session_state.pop("load_notice"))
    else: st.caption("No saved workspaces yet.")
    if st.session_state.get("active_project_id"):
        st.caption(f"Active project: #{st.session_state['active_project_id']}")
    st.button("Start a new workspace",use_container_width=True,on_click=start_new_callback)

with st.container(border=True):
    st.markdown("<div class='section-eyebrow'>START HERE · 01</div>", unsafe_allow_html=True)
    st.subheader("Paste the client's request")
    st.caption("Keep the original wording intact. BriefReady will turn it into editable candidate requirements and clarification prompts.")
    source=st.text_area("Original client request",height=190,placeholder="Example: I need an e-commerce website where customers can browse products, add items to a cart and pay online...",key="request_input",label_visibility="collapsed")
    intake_left, intake_right = st.columns([3, 1], vertical_alignment="center")
    with intake_left:
        use_llm=st.checkbox("Use optional external LLM extraction",help="Requires BRIEFREADY_LLM_BASE_URL, BRIEFREADY_LLM_API_KEY and BRIEFREADY_LLM_MODEL. Do not submit confidential data without reviewing provider terms.")
    with intake_right:
        analyse_clicked=st.button("Analyse request  →",type="primary",width="stretch")
    if use_llm and not llm_configured(): st.warning("External LLM is not configured. Deterministic extraction remains available.")
    if analyse_clicked:
        try:
            result=analyse_request(source,st.session_state["domain_input"],MODEL)
            llm=None
            if use_llm and llm_configured():
                try: llm=extract_requirements(source,st.session_state["domain_input"])
                except Exception as e: st.warning(f"LLM draft unavailable; deterministic analysis is retained. Details: {e}")
            st.session_state["analysis_result"]=result
            st.session_state["requirements_data"]=candidate_rows(result)
            st.session_state["questions_data"]=question_rows(result)
            st.session_state["deliverables_data"]=[{"Include":True,"Deliverable":d,"Reviewer notes":""} for d in derive_deliverables(source,st.session_state["domain_input"])]
            st.session_state["llm_result"]=llm
            st.session_state["active_project_id"]=None
            st.session_state["brief_text"]=""
            st.session_state["brief_generated_text"]=""
            reset_editor_keys(); st.success("Analysis complete. Review each candidate before saving or exporting."); st.rerun()
        except ValueError as e: st.error(str(e))

result=st.session_state.get("analysis_result")
analysis_is_current=analysis_matches_inputs(result, source, st.session_state["domain_input"])
if result:
    if not analysis_is_current:
        st.warning("The request text or project domain has changed since the last analysis. Re-analyse it before saving or exporting so extracted requirements and source evidence stay consistent.")
    tab_requirements, tab_evidence, tab_questions, tab_deliverables, tab_brief, tab_readiness, tab_support, tab_scopeguard, tab_export = st.tabs([
        "1  Requirements", "2  Evidence", "3  Clarifications", "4  Deliverables",
        "5  Project brief", "6  Readiness", "7  Analysis support", "8  ScopeGuard", "9  Save & export"
    ])
    with tab_requirements:
        st.subheader("1 · Candidate requirements and human decisions")
        st.caption("Explicitly stated means the wording appears in the request. It does not mean the client has approved it or that it is sufficiently specified.")
        req_init=(st.session_state["requirements_data"] if st.session_state.get("requirements_data") is not None
                  else candidate_rows(result))
        req_init = normalize_requirement_rows(req_init)
        req_init, initial_requirement_ids_changed = ensure_requirement_ids(req_init)
        if initial_requirement_ids_changed:
            st.session_state["requirements_data"] = req_init
            st.session_state["_reset_requirements_editor"] = True
            st.rerun()
        req_df=pd.DataFrame(req_init).reindex(columns=REQ_COLUMNS).fillna("")
        edited=st.data_editor(req_df,key="requirements_editor",hide_index=True,use_container_width=True,num_rows="dynamic",
          column_config={
           "ID":st.column_config.TextColumn(disabled=True),
           "Requirement type":st.column_config.SelectboxColumn(options=["Project objective","Functional requirement","Non-functional requirement","Business rule","Project constraint","Needs review"],required=True),
           "Draft classification":st.column_config.SelectboxColumn(options=["Explicitly stated","Project constraint","Clarified by client","Unclear","Missing","Suggested","Needs review"],required=True),
           "Reviewer decision":st.column_config.SelectboxColumn(options=["Pending","Approved","Edited","Rejected"],required=True),
           "Requirement wording (editable)":st.column_config.TextColumn(width="large"),
           "Evidence quote (editable)":st.column_config.TextColumn(width="large"),
           "Reviewer notes":st.column_config.TextColumn(width="large"),
           "Evidence support decision":st.column_config.SelectboxColumn(options=["Pending human review","Directly supported","Partially supported","Inferred","Unsupported","Contradicted"],required=True,help="Human semantic-support decision; separate from quote matching."),
           "Evidence review notes":st.column_config.TextColumn(width="large",help="Explain why the evidence does or does not support the requirement."),
           "Clarification evidence":st.column_config.TextColumn(width="large",disabled=True,help="Accepted client clarification is appended here; original evidence remains unchanged.")})
        req_records, requirement_ids_changed = ensure_requirement_ids(edited.to_dict("records"))
        if requirement_ids_changed:
            st.session_state["requirements_data"] = req_records
            st.session_state["_reset_requirements_editor"] = True
            st.rerun()
        st.session_state["requirements_data"]=req_records
        audits=[]
        for r in req_records:
            a=evidence_audit(str(r.get("Requirement wording (editable)","")),str(r.get("Evidence quote (editable)","")),source,
                             str(r.get("Requirement type", "")))
            support_decision = str(r.get("Evidence support decision", "Pending human review"))
            audits.append({"ID":r.get("ID",""),"Exact quote exists":a["quote_exists_exactly"],"Term coverage":a["requirement_term_coverage"],"Audit status":a["audit_status"],"Overlapping terms":", ".join(a["overlapping_terms"]),"Explanation":a["explanation"],"Objective context status":a["objective_context_status"],"Objective context coverage":a["objective_context_coverage"],"Objective context terms":", ".join(a["objective_context_terms"]),"Objective context explanation":a["objective_context_explanation"],"Human support decision":support_decision,"Evidence review flag":evidence_review_flag(a, support_decision, r.get("Clarification evidence", "")),"Reviewer rationale":r.get("Evidence review notes", "")})
    with tab_evidence:
        st.subheader("2 · Evidence audit")
        st.dataframe(pd.DataFrame(audits),hide_index=True,use_container_width=True)
        st.caption("Lexical overlap checks wording, while objective-level contextual alignment checks a narrow set of project-creation concepts. Neither proves semantic entailment. Record a human support decision in the Requirements tab for every item; no external API is required for this review.")
        support_rows=[{"ID":r.get("ID",""),"Requirement":r.get("Requirement wording (editable)",""),"Original evidence":r.get("Evidence quote (editable)",""),"Support decision":r.get("Evidence support decision","Pending human review"),"Review notes":r.get("Evidence review notes",""),"Clarification evidence":r.get("Clarification evidence","")} for r in req_records]
        st.dataframe(pd.DataFrame(support_rows),hide_index=True,use_container_width=True)
        st.info("The human support decision is separate from requirement approval. An item marked Inferred, Unsupported or Contradicted must not be presented as a client-confirmed requirement.")
        semantic_reviews=st.session_state.setdefault("semantic_reviews", {})
        if not llm_configured():
            st.caption("Optional automated semantic review is not configured. BriefReady will not claim that an automated semantic model has verified entailment.")
        elif req_records:
            req_options={f"{r.get('ID','?')} · {str(r.get('Requirement wording (editable)',''))[:90]}":r for r in req_records}
            chosen_req=st.selectbox("Requirement to review",list(req_options),key="semantic_requirement_choice")
            target=req_options[chosen_req]
            semantic_key=str(target.get("ID",""))
            if st.button("Run semantic evidence review",type="primary",key="run_semantic_review"):
                try:
                    review=verify_evidence(source,str(target.get("Requirement wording (editable)","")),str(target.get("Evidence quote (editable)","")))
                    semantic_reviews[semantic_key]={**review,"requirement":str(target.get("Requirement wording (editable)","")),"evidence_quote":str(target.get("Evidence quote (editable)",""))}
                    st.session_state["semantic_reviews"]=semantic_reviews
                    st.success("Advisory semantic review recorded. Check the explanation and make the human decision in Requirements.")
                except Exception as e:
                    st.error(f"Semantic review failed; no result was recorded: {e}")
            if semantic_reviews:
                review_rows=[{"ID":rid,"Requirement":v.get("requirement",""),"Evidence quote":v.get("evidence_quote",""),"Semantic assessment":v.get("evidence_support","unknown"),"Reason":v.get("reason",""),"Human review required":v.get("human_review_required",True)} for rid,v in semantic_reviews.items()]
                st.dataframe(pd.DataFrame(review_rows),hide_index=True,use_container_width=True)
                st.caption("These assessments are advisory, tied to the exact requirement and quote reviewed. Re-run after editing either field.")

    with tab_questions:
        st.subheader("3 · Client clarification lifecycle")
        st.caption("Link each open decision to the requirement it affects. Record every client response as a separate round; do not overwrite earlier answers. The project owner can share a client-only answer link and review submissions in Save and Export.")
        q_init=(st.session_state["questions_data"] if st.session_state.get("questions_data") is not None
                else question_rows(result))
        suggested_link_by_topic={str(q.get("Topic","")):q.get("Linked requirement IDs","") for q in question_rows(result)}
        # Backward-compatible migration for workspaces created before clarification tracking.
        migrated=normalize_question_rows(q_init)
        for row in migrated:
            if not str(row.get("Linked requirement IDs", "")).strip():
                row["Linked requirement IDs"] = suggested_link_by_topic.get(str(row.get("Topic", "")), "")
        migrated, _ = ensure_question_ids(migrated)
        q_df = pd.DataFrame(migrated).reindex(columns=Q_COLUMNS)

        # Normalize editor columns so legacy numeric/null values are editable as text.
        text_columns = [
            "ID", "Topic", "Question", "Linked requirement IDs",
            "Clarification status", "Client answer", "Reviewer decision", "Reviewer notes",
        ]
        for col in text_columns:
            if col in q_df.columns:
                q_df[col] = q_df[col].fillna("").astype(str)

        valid_statuses = [
            "Open", "Awaiting client", "Answered", "Needs follow-up", "Resolved", "Rejected"
        ]
        valid_decisions = ["Pending", "Accepted", "Needs follow-up", "Rejected"]
        q_df["Clarification status"] = q_df["Clarification status"].apply(
            lambda value: value if value in valid_statuses else "Open"
        )
        q_df["Reviewer decision"] = q_df["Reviewer decision"].apply(
            lambda value: value if value in valid_decisions else "Pending"
        )

        # Use explicit Yes/No strings instead of a checkbox to avoid legacy dtype conflicts.
        q_df["Include"] = q_df["Include"].apply(
            lambda value: "Yes" if str(value).strip().lower() in {"true", "1", "1.0", "yes", "y", "on"} else "No"
        ).astype(str)

        qedited = st.data_editor(
            q_df,
            key="questions_editor_v4",
            hide_index=True,
            use_container_width=True,
            num_rows="dynamic",
            column_config={
                "ID": st.column_config.TextColumn(disabled=True),
                "Include": st.column_config.SelectboxColumn(options=["Yes", "No"], required=True),
                "Linked requirement IDs": st.column_config.TextColumn(
                    help="Enter requirement IDs separated by commas, e.g. R1, R3."
                ),
                "Clarification status": st.column_config.SelectboxColumn(
                    options=valid_statuses, required=True
                ),
                "Client answer": st.column_config.TextColumn(
                    width="large",
                    help="Latest recorded response. Use the response recorder below to preserve each round."
                ),
                "Reviewer decision": st.column_config.SelectboxColumn(
                    options=valid_decisions, required=True
                ),
                "Reviewer notes": st.column_config.TextColumn(width="large"),
            },
        )
        q_records, question_ids_changed = ensure_question_ids(qedited.to_dict("records"))
        if question_ids_changed:
            st.session_state["questions_data"] = q_records
            st.session_state["_reset_questions_editor"] = True
            st.rerun()
        # Keep non-editor history attached to each stable question ID.
        old_by_id={str(q.get("ID")):q for q in migrated}
        for q in q_records:
            old=old_by_id.get(str(q.get("ID")), {})
            q["answer_history"]=list(old.get("answer_history", []) or [])
        st.session_state["questions_data"]=q_records
        broken_links = invalid_question_requirement_links(q_records, req_records)
        if broken_links:
            details = "; ".join(f"{item['question_id']}: {', '.join(item['missing_requirement_ids'])}" for item in broken_links)
            st.warning(f"Some clarification questions refer to requirement IDs that no longer exist ({details}). Update those links before relying on the clarification history.")
        selected=[q for q in q_records if q.get("Include", True) in (True, "Yes", "yes", "YES", 1, "1")]
        answered=sum(str(q.get("Clarification status")) in ("Answered","Resolved") for q in selected)
        open_count=sum(str(q.get("Clarification status")) in ("Open","Awaiting client","Needs follow-up") for q in selected)
        m1,m2,m3=st.columns(3)
        m1.metric("Selected decisions",len(selected)); m2.metric("Answered / resolved",f"{answered} / {len(selected)}"); m3.metric("Still open",open_count)
        st.markdown("#### Record a client response")
        if selected:
            q_lookup={f"{q.get('ID')} · {q.get('Question','')[:100]}":q for q in selected}
            chosen_label=st.selectbox("Question receiving this response",list(q_lookup),key="clarification_response_question")
            target_q=q_lookup[chosen_label]
            response_text=st.text_area("Client's latest response",key="clarification_response_text",height=110,placeholder="Paste the client's exact answer or decision...")
            response_decision=st.selectbox("Reviewer assessment of this response",["Pending","Accepted","Needs follow-up","Rejected"],key="clarification_response_decision")
            reviewer_note=st.text_input("Reviewer note (optional)",key="clarification_response_note")
            if st.button("Record response as a new round",type="primary",disabled=not response_text.strip(),key="record_clarification_round"):
                import datetime
                history=list(target_q.get("answer_history",[]) or [])
                event={"round":len(history)+1,"recorded_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       "client_answer":response_text.strip(),"reviewer_decision":response_decision,"reviewer_notes":reviewer_note.strip(),
                       "linked_requirement_ids":target_q.get("Linked requirement IDs", "")}
                history.append(event)
                target_q["answer_history"]=history
                target_q["Client answer"]=response_text.strip()
                target_q["Reviewer decision"]=response_decision
                target_q["Clarification status"] = clarification_status_for_decision(response_decision)
                if response_decision == "Accepted":
                    current_requirements = st.session_state.get("requirements_data", req_records)
                    st.session_state["requirements_data"] = apply_accepted_clarification(current_requirements, target_q, response_text.strip(), len(history))
                    st.session_state["_reset_requirements_editor"] = True
                st.session_state["questions_data"]=q_records
                st.session_state["_reset_questions_editor"] = True
                st.session_state["_reset_response_fields"] = True
                st.success(f"Response round {len(history)} recorded for {target_q.get('ID')}.")
                st.rerun()
        else:
            st.info("Add or include a clarification question to record a client response.")
        st.caption("A response is not automatically accepted. Only the reviewer's explicit decision changes the clarification status.")
        for q in selected:
            history=q.get("answer_history",[]) or []
            if history:
                with st.expander(f"{q.get('ID')} · Response history ({len(history)} rounds)"):
                    for event in history:
                        recorded_at = event.get("recorded_at") or ("legacy record; timestamp unavailable" if event.get("legacy_timestamp_unavailable") else "timestamp unavailable")
                        st.markdown(f"**Round {event.get('round','?')} · {recorded_at} · {event.get('reviewer_decision','Pending')}**")
                        st.write(event.get("client_answer", ""))
                        if event.get("reviewer_notes"): st.caption(f"Reviewer note: {event['reviewer_notes']}")
        answer_records_for_followups=[]
        for q in selected:
            for event in (q.get("answer_history", []) or []):
                if str(event.get("client_answer", "")).strip():
                    answer_records_for_followups.append({"question":q.get("Question", ""),"client_answer":event.get("client_answer", ""),
                        "linked_requirement_ids":event.get("linked_requirement_ids", q.get("Linked requirement IDs", "")),
                        "question_id":q.get("ID", ""),"reviewer_decision":event.get("reviewer_decision", "Pending")})
        suggestions=adaptive_followups(answer_records_for_followups,[q.get("Question", "") for q in selected])
        if suggestions:
            st.markdown("#### Suggested next questions from client answers")
            st.caption("These are rule-based follow-up suggestions, not automatically sent to the client. Review and add only relevant questions.")
            st.dataframe(pd.DataFrame(suggestions),hide_index=True,use_container_width=True)
            if st.button("Add suggested questions to clarification queue",key="add_adaptive_followups"):
                existing_text={str(q.get("Question","")).strip().lower() for q in q_records}
                next_num=max([int(str(q.get("ID","Q0")).replace("Q","") or 0) for q in q_records if str(q.get("ID","Q")).startswith("Q") and str(q.get("ID","Q")).replace("Q","").isdigit()] or [0])+1
                for suggestion in suggestions:
                    question_text=str(suggestion.get("follow_up_question", suggestion.get("question", ""))).strip()
                    if not question_text or question_text.lower() in existing_text:
                        continue
                    q_records.append({"ID":f"Q{next_num}","Include":True,"Topic":suggestion.get("topic","Follow-up"),"Question":question_text,
                        "Linked requirement IDs":suggestion.get("linked_requirement_ids",""),"Clarification status":"Open","Client answer":"",
                        "Reviewer decision":"Pending","Reviewer notes":"Generated from a prior client answer; reviewer must confirm relevance.","answer_history":[]})
                    existing_text.add(question_text.lower()); next_num+=1
                st.session_state["questions_data"]=q_records
                st.session_state["_reset_questions_editor"] = True
                st.success("Suggested follow-up questions added. Review their wording and requirement links before sending.")
                st.rerun()

    with tab_deliverables:
        st.subheader("4 · Deliverables checklist")
        deliverable_init=st.session_state.get("deliverables_data")
        if deliverable_init is None:
            deliverable_init=[{"Include":True,"Deliverable":d,"Reviewer notes":""} for d in derive_deliverables(source,result.get("domain",st.session_state["domain_input"]))]
        deliverable_df=pd.DataFrame(deliverable_init,columns=["Include","Deliverable","Reviewer notes"])
        deliverable_edited=st.data_editor(deliverable_df,key="deliverables_editor",hide_index=True,use_container_width=True,num_rows="dynamic",
           column_config={"Include":st.column_config.CheckboxColumn(),"Deliverable":st.column_config.TextColumn(width="large"),"Reviewer notes":st.column_config.TextColumn(width="large")})
        deliverable_records=deliverable_edited.to_dict("records")
        st.session_state["deliverables_data"]=deliverable_records
        deliverables=[str(d.get("Deliverable","")).strip() for d in deliverable_records if d.get("Include",True) and str(d.get("Deliverable","")).strip()]

    with tab_brief:
        st.subheader("5 · Consolidated editable project brief")
        draft=render_brief(st.session_state["title_input"],result.get("domain",st.session_state["domain_input"]),st.session_state["users_input"],source,req_records,selected,deliverables)
        current_brief=st.session_state.get("brief_editor",st.session_state.get("brief_text", ""))
        synced_brief, generated_baseline, refreshed = sync_generated_brief(
            current_brief, st.session_state.get("brief_generated_text", ""), draft)
        if refreshed:
            st.session_state["brief_text"] = synced_brief
            st.session_state["brief_generated_text"] = generated_baseline
            st.session_state["brief_editor"] = synced_brief
        elif draft != current_brief:
            st.info("The structured review data has changed since this brief was generated. Your manual edits are preserved; use ‘Regenerate brief from current review’ to refresh the generated sections.")
        if st.button("Regenerate brief from current review",help="Rebuilds the draft using the latest requirement decisions, client answers and deliverables. Your manual edits to the brief will be replaced."):
            st.session_state["brief_editor"]=draft
            st.session_state["brief_text"]=draft
            st.session_state["brief_generated_text"]=draft
        brief_text=st.text_area("Edit the complete brief",height=420,key="brief_editor",value=st.session_state["brief_text"])
        st.session_state["brief_text"]=brief_text
        with st.expander("Preview brief"): st.code(brief_text,language="text")

    with tab_readiness:
        st.subheader("6 · Project definition and readiness checklist")
        c1,c2=st.columns(2)
        with c1: summary=st.text_area("Project summary",key="summary_editor",value=st.session_state["summary_text"] or f"Project in the {result.get('domain','other')} domain.")
        with c2: scope=st.text_area("In scope / out of scope",key="scope_editor",value=st.session_state["scope_text"])
        c3,c4=st.columns(2)
        with c3: acceptance=st.text_area("Acceptance criteria / definition of done",key="acceptance_editor",value=st.session_state["acceptance_text"])
        with c4: assumptions=st.text_area("Assumptions requiring stakeholder confirmation",key="assumptions_editor",value=st.session_state["assumptions_text"])
        st.session_state.update(summary_text=summary,scope_text=scope,acceptance_text=acceptance,assumptions_text=assumptions)
        workspace=build_workspace(st.session_state["title_input"],result.get("domain",st.session_state["domain_input"]),st.session_state["users_input"],source,result,req_records,q_records,brief_text,summary,scope,acceptance,assumptions,st.session_state.get("llm_result"),deliverable_records, st.session_state.get("scope_guard"), st.session_state.get("semantic_reviews", {}))
        readiness=workspace["readiness_checklist"]
        c1,c2,c3=st.columns(3)
        c1.metric("Checklist completion",f"{readiness['score']}%")
        c2.metric("Requirements approved",f"{sum(r.get('Reviewer decision')=='Approved' for r in req_records)} / {len(req_records)}")
        c3.metric("Evidence quotes valid",f"{sum(a['quote_exists_exactly'] for a in workspace['evidence_audit'])} / {len(workspace['evidence_audit'])}")
        st.dataframe(pd.DataFrame(readiness["checks"]),hide_index=True,use_container_width=True)
        st.caption(readiness["interpretation"])

    with tab_support:
        st.subheader("7 · Analysis support")
        col1,col2=st.columns(2)
        with col1:
            st.markdown("**Potential dependencies**")
            st.dataframe(pd.DataFrame(workspace["dependencies"]) if workspace["dependencies"] else pd.DataFrame(columns=["Status"]),hide_index=True,use_container_width=True)
        with col2:
            st.markdown("**Potential conflicts**")
            st.dataframe(pd.DataFrame(workspace["potential_conflicts"]) if workspace["potential_conflicts"] else pd.DataFrame(columns=["Status"]),hide_index=True,use_container_width=True)
        if workspace["adaptive_followups"]:
            st.markdown("**Adaptive follow-up suggestions**")
            st.dataframe(pd.DataFrame(workspace["adaptive_followups"]),hide_index=True,use_container_width=True)
        if st.session_state.get("llm_result"):
            with st.expander("Optional LLM extraction draft — advisory only"):
                st.json(st.session_state["llm_result"])

    with tab_scopeguard:
        st.subheader("8 · ScopeGuard — compare new requests with agreed scope")
        st.markdown("Use this after the client and freelancer have reviewed and approved the initial scope. ScopeGuard compares a later message with that saved baseline and proposes items for human review.")
        st.warning("ScopeGuard uses transparent lexical similarity and keyword cues. It does not understand intent reliably, calculate price or schedule impact, or make client decisions. Review every result.")
        baseline=st.session_state.get("scope_guard", {}) or {}
        if not baseline.get("requirements"):
            st.info("No agreed scope baseline exists yet. Approve the relevant requirements in the Requirements tab, then create a baseline here.")
            approved_rows = [r for r in req_records if str(r.get("Reviewer decision", "")).strip() == "Approved"]
            evidence_attention = [r for r in approved_rows if str(r.get("Evidence support decision", "Pending human review")) != "Directly supported"]
            if evidence_attention:
                st.warning(f"{len(evidence_attention)} approved requirement(s) are not marked Directly supported. Their evidence-support decisions and notes will be retained in the baseline; review them carefully before treating the baseline as agreed scope.")
            if st.button("Create baseline from approved requirements", type="primary", disabled=not analysis_is_current):
                try:
                    st.session_state["scope_guard"]=create_baseline(req_records, st.session_state["title_input"])
                    st.session_state["scope_change_result"]=None
                    st.success("Scope baseline v1 created from approved requirements.")
                    st.rerun()
                except ValueError as e: st.error(str(e))
        else:
            st.metric("Current agreed scope baseline", f"Version {baseline.get('version',1)}", help="Only explicit reviewer decisions can change this baseline.")
            st.caption(f"{len(baseline.get('requirements',[]))} baseline items · Last updated: {baseline.get('updated_at', baseline.get('created_at',''))}")
            with st.expander("View current baseline", expanded=False):
                st.dataframe(pd.DataFrame(baseline.get("requirements",[])), hide_index=True, use_container_width=True)
            change_text=st.text_area("Paste the new client message or requested change", key="scope_change_input", height=140,
                placeholder="Example: Can we also add a loyalty points system and WhatsApp order notifications before launch?")
            if st.button("Compare with agreed scope", type="primary", disabled=not bool(change_text.strip())):
                try:
                    st.session_state["scope_change_result"]=compare_change_request(baseline, change_text)
                    st.rerun()
                except ValueError as e: st.error(str(e))
            comparison=st.session_state.get("scope_change_result")
            if comparison:
                st.markdown("#### Proposed change analysis")
                st.caption(comparison.get("method_note", ""))
                rows=comparison.get("items", [])
                if rows:
                    change_df=pd.DataFrame(rows)
                    display_cols=[c for c in ["Change ID","New message excerpt","Proposed classification","Possible baseline match","Baseline wording","Similarity signal","Potential impact flags","Why flagged","Reviewer decision","Reviewer notes"] if c in change_df.columns]
                    edited_changes=st.data_editor(change_df[display_cols], key="scopeguard_review_editor", hide_index=True, use_container_width=True, num_rows="fixed",
                        column_config={"Reviewer decision":st.column_config.SelectboxColumn(options=["Pending","Accept as new scope","Treat as clarification","Reject","Remove from scope"], required=True),
                            "Reviewer notes":st.column_config.TextColumn(width="large"), "New message excerpt":st.column_config.TextColumn(width="large"), "Why flagged":st.column_config.TextColumn(width="large")})
                    if st.button("Record reviewed decisions", type="primary"):
                        try:
                            merged=[]
                            edited_records=edited_changes.to_dict("records")
                            for original, edited_row in zip(rows, edited_records):
                                merged.append({**original, "Reviewer decision":edited_row.get("Reviewer decision","Pending"), "Reviewer notes":edited_row.get("Reviewer notes","")})
                            st.session_state["scope_guard"]=apply_change_decisions(baseline, comparison, merged)
                            st.session_state["scope_change_result"]=None
                            st.success("Decisions recorded. The baseline was updated only for explicitly accepted additions, modifications or removals.")
                            st.rerun()
                        except ValueError as e: st.error(str(e))
                else:
                    st.info("No analysable statements were found in this message. Add a little more context and try again.")
            history=baseline.get("history", [])
            if history:
                with st.expander(f"Scope decision history ({len(history)} recorded change sets)"):
                    for item in reversed(history):
                        version_label=f"baseline v{item.get('version_from','?')} → v{item.get('version_to',item.get('version_from','?'))}" if item.get("baseline_changed") else f"baseline unchanged at v{item.get('version_from','?')}"
                        st.markdown(f"**Recorded {item.get('recorded_at','')} · {version_label}**")
                        st.write(item.get("change_request", ""))
                        st.dataframe(pd.DataFrame(item.get("decisions",[])), hide_index=True, use_container_width=True)
        workspace["scope_guard"]=st.session_state.get("scope_guard", {}) or {}

    with tab_export:
        workspace["scope_guard"]=st.session_state.get("scope_guard", {}) or {}
        st.subheader("9 · Save and export")
        st.caption("Save stores the complete current workspace: source, analysis, edits, evidence, reviewer decisions, client answers, brief, scope, acceptance criteria and derived review records.")
        if st.session_state.get("active_project_id"):
            client_responses = list_client_responses(st.session_state["active_project_id"], OWNER_ID)
            if client_responses:
                st.markdown("#### Client-submitted answers awaiting review")
                response_options = {f"#{r['id']} · {r['question_id']} · {r['submitted_at'][:19]}": r for r in client_responses}
                selected_response_label = st.selectbox("Submitted response", list(response_options), key="client_response_review_choice")
                selected_response = response_options[selected_response_label]
                question_for_response = next((q for q in workspace.get("client_clarifications", []) if str(q.get("ID")) == str(selected_response["question_id"])), None)
                st.write(selected_response["answer"])
                if question_for_response is None:
                    st.error("The original clarification question no longer exists. Restore or reconcile the question before integrating this answer.")
                else:
                    response_decision = st.selectbox("Review this client response", ["Accepted", "Needs follow-up", "Rejected"], key="client_response_review_decision")
                    response_note = st.text_input("Reviewer note", key="client_response_review_note")
                    if st.button("Apply response and save workspace", type="primary", key="apply_client_response"):
                        try:
                            history = list(question_for_response.get("answer_history", []) or [])
                            existing_event = next((event for event in history if str(event.get("client_response_id")) == str(selected_response["id"])), None)
                            if existing_event is None:
                                existing_event = {"round": len(history) + 1, "recorded_at": selected_response["submitted_at"],
                                                  "client_answer": selected_response["answer"], "linked_requirement_ids": question_for_response.get("Linked requirement IDs", ""),
                                                  "source": "client_portal", "client_response_id": int(selected_response["id"])}
                                history.append(existing_event)
                            existing_event["reviewer_decision"] = response_decision
                            existing_event["reviewer_notes"] = response_note.strip()
                            question_for_response["answer_history"] = history
                            question_for_response["Client answer"] = selected_response["answer"]
                            question_for_response["Reviewer decision"] = response_decision
                            question_for_response["Reviewer notes"] = response_note.strip()
                            question_for_response["Clarification status"] = clarification_status_for_decision(response_decision)
                            if response_decision == "Accepted":
                                workspace["requirements"] = apply_accepted_clarification(workspace.get("requirements", []), question_for_response,
                                                                                          selected_response["answer"], len(history))
                            brief_data = workspace["brief"]
                            workspace = build_workspace(brief_data["title"], brief_data["domain"], brief_data["primary_users"], source,
                                result, workspace["requirements"], workspace["client_clarifications"],
                                brief_data["editable_client_ready_brief"], brief_data["summary"], brief_data["scope"],
                                brief_data["acceptance_criteria"], brief_data["assumptions"], workspace.get("llm_result"),
                                workspace.get("deliverables"), workspace.get("scope_guard"), workspace.get("semantic_reviews"))
                            pid = save_project(st.session_state["title_input"], result.get("domain", st.session_state["domain_input"]),
                                                source, workspace, st.session_state.get("active_project_id"), owner_id=OWNER_ID)
                            if not mark_client_response_integrated(int(selected_response["id"]), OWNER_ID, response_decision, response_note):
                                raise RuntimeError("The response was saved, but its review state could not be finalized. Reopen the workspace and verify before retrying.")
                            st.session_state["_pending_workspace_hydration"] = {"payload": workspace, "project_id": pid}
                            st.success("Client response reviewed and the complete workspace saved.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not integrate the client response: {exc}")
            else:
                st.caption("No client-portal answers are waiting for review.")

        if st.button("Save and create client answer link", type="secondary", use_container_width=True, disabled=not analysis_is_current):
            try:
                pid = save_project(st.session_state["title_input"], result.get("domain", st.session_state["domain_input"]),
                                   source, workspace, st.session_state.get("active_project_id"), owner_id=OWNER_ID)
                st.session_state["active_project_id"] = pid
                token, expires_at = create_client_invite(pid, OWNER_ID, ttl_days=7)
                base_url = str(st.context.url).split("?", 1)[0].rstrip("/")
                invite_url = f"{base_url}/?client={token}"
                st.session_state["client_invite_url"] = invite_url
                st.session_state["client_invite_expires"] = expires_at
                st.success("Workspace saved and a seven-day client clarification link created. Any previous link for this project has been revoked.")
            except Exception as exc:
                st.error(f"Could not create client link: {exc}")
        if st.session_state.get("client_invite_url"):
            st.text_input("Share this client-only answer link", value=st.session_state["client_invite_url"], disabled=True)
            st.caption(f"Expires: {st.session_state.get('client_invite_expires', '')[:10]}. Anyone with this link can submit answers to the open questions; they cannot view the workspace.")

        if st.button("Save complete workspace",type="primary",use_container_width=True,disabled=not analysis_is_current):
            try:
                pid=save_project(st.session_state["title_input"],result.get("domain",st.session_state["domain_input"]),source,workspace,st.session_state.get("active_project_id"), owner_id=OWNER_ID)
                st.session_state["active_project_id"]=pid
                st.success(f"Complete workspace saved as project #{pid}.")
            except Exception as e: st.error(f"Save failed: {e}")
        xlsx=export_xlsx(workspace); js=export_json(workspace)
        d1,d2=st.columns(2)
        with d1: st.download_button("Download complete Excel workbook",data=xlsx,file_name="BriefReady_Reviewed_Export.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True,disabled=not analysis_is_current)
        with d2: st.download_button("Download structured JSON",data=js,file_name="BriefReady_Reviewed_Export.json",mime="application/json",use_container_width=True,disabled=not analysis_is_current)

else:
    st.info("Start by pasting a client request and selecting Analyse request. Your analysis will appear here for review.")