from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
import streamlit as st
import joblib
from briefready_engine import analyse_request, evidence_audit, derive_deliverables
from briefready_llm import configured as llm_configured, extract_requirements
from briefready_store import save_project, list_projects, load_project, delete_project
from briefready_workspace import (candidate_rows, question_rows, build_workspace,
    render_brief, export_xlsx, export_json, REQ_COLUMNS, Q_COLUMNS)
from scopeguard import create_baseline, compare_change_request, apply_change_decisions

ROOT=Path(__file__).parent
DOMAINS=["E-commerce","Education","Healthcare","Food services","Travel","Personal finance","Other"]
try: MODEL=joblib.load(ROOT/"briefready_ambiguity_baseline.joblib")
except Exception: MODEL=None

st.set_page_config(page_title="BriefReady — Project scoping workspace",page_icon="🧭",layout="wide",initial_sidebar_state="expanded")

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
 "brief_text":"","summary_text":"","scope_text":"","acceptance_text":"","assumptions_text":"","deliverables_data":None,"llm_result":None,"scope_guard":{},"scope_change_result":None}
for k,v in DEFAULTS.items():
    if k not in st.session_state: st.session_state[k]=v

def load_selected_callback(labels):
    label=st.session_state.get("project_choice","— Select —")
    if label=="— Select —" or label not in labels: return
    record=load_project(labels[label])
    if record:
        hydrate(record["payload"],record["id"])
        st.session_state["load_notice"]=f"Complete workspace #{record['id']} restored."

def start_new_callback():
    for k,v in DEFAULTS.items(): st.session_state[k]=v
    reset_editor_keys()

def reset_editor_keys():
    for k in ["requirements_editor","questions_editor","deliverables_editor","brief_editor","summary_editor","scope_editor","acceptance_editor","assumptions_editor"]:
        st.session_state.pop(k,None)

def hydrate(payload, project_id):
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
    st.session_state["summary_text"]=b.get("summary","")
    st.session_state["scope_text"]=b.get("scope","")
    st.session_state["acceptance_text"]=b.get("acceptance_criteria","")
    st.session_state["assumptions_text"]=b.get("assumptions","")
    st.session_state["llm_result"]=payload.get("llm_result")
    st.session_state["deliverables_data"]=payload.get("deliverables")
    st.session_state["scope_guard"]=payload.get("scope_guard", {}) or {}
    st.session_state["scope_change_result"]=None
    reset_editor_keys()

# Product shell: calm, editorial hierarchy with a focused workspace canvas.
st.markdown("""
<div class="brand-lockup">
  <div class="brand-mark">B</div>
  <div><div class="brand-name">BriefReady</div><div class="brand-subtitle">PROJECT SCOPING & SCOPE CHANGE REVIEW</div></div>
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
    projects=list_projects()
    if projects:
        labels={f"#{p['id']} · {p['title']} · {p['domain']}":p["id"] for p in projects}
        chosen=st.selectbox("Select a saved project",["— Select —"]+list(labels),key="project_choice")
        c1,c2=st.columns(2)
        with c1:
            st.button("Load",disabled=chosen=="— Select —",use_container_width=True,on_click=load_selected_callback,args=(labels,))
        with c2:
            if st.button("Delete",disabled=chosen=="— Select —",use_container_width=True):
                delete_project(labels[chosen]); st.success("Project deleted."); st.rerun()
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
            reset_editor_keys(); st.success("Analysis complete. Review each candidate before saving or exporting."); st.rerun()
        except ValueError as e: st.error(str(e))

result=st.session_state.get("analysis_result")
analysis_is_current=bool(result and result.get("original_request",source)==source)
if result:
    if not analysis_is_current:
        st.warning("The request text has changed since the last analysis. Re-analyse it before saving or exporting so source evidence cannot become mismatched.")
    tab_requirements, tab_evidence, tab_questions, tab_deliverables, tab_brief, tab_readiness, tab_support, tab_scopeguard, tab_export = st.tabs([
        "1  Requirements", "2  Evidence", "3  Clarifications", "4  Deliverables",
        "5  Project brief", "6  Readiness", "7  Analysis support", "8  ScopeGuard", "9  Save & export"
    ])
    with tab_requirements:
        st.subheader("1 · Candidate requirements and human decisions")
        st.caption("Explicitly stated means the wording appears in the request. It does not mean the client has approved it or that it is sufficiently specified.")
        req_init=st.session_state.get("requirements_data") or candidate_rows(result)
        req_df=pd.DataFrame(req_init).reindex(columns=REQ_COLUMNS).fillna("")
        edited=st.data_editor(req_df,key="requirements_editor",hide_index=True,use_container_width=True,num_rows="dynamic",
          column_config={
           "Draft classification":st.column_config.SelectboxColumn(options=["Explicitly stated","Project constraint","Unclear","Missing","Suggested","Needs review"],required=True),
           "Reviewer decision":st.column_config.SelectboxColumn(options=["Pending","Approved","Edited","Rejected"],required=True),
           "Requirement wording (editable)":st.column_config.TextColumn(width="large"),
           "Evidence quote (editable)":st.column_config.TextColumn(width="large"),
           "Reviewer notes":st.column_config.TextColumn(width="large")})
        req_records=edited.to_dict("records")
        st.session_state["requirements_data"]=req_records
        audits=[]
        for r in req_records:
            a=evidence_audit(str(r.get("Requirement wording (editable)","")),str(r.get("Evidence quote (editable)","")),source)
            audits.append({"ID":r.get("ID",""),"Exact quote exists":a["quote_exists_exactly"],"Term coverage":a["requirement_term_coverage"],"Audit status":a["audit_status"],"Overlapping terms":", ".join(a["overlapping_terms"]),"Explanation":a["explanation"]})
    with tab_evidence:
        st.subheader("2 · Evidence audit")
        st.dataframe(pd.DataFrame(audits),hide_index=True,use_container_width=True)
        st.caption("This is an exact-quote and lexical-overlap audit. It does not establish semantic entailment, factual truth or client intent.")

    with tab_questions:
        st.subheader("3 · Client clarification")
        q_init=st.session_state.get("questions_data") or question_rows(result)
        q_df=pd.DataFrame(q_init).reindex(columns=Q_COLUMNS).fillna("")
        if not q_df.empty: q_df["Include"]=q_df["Include"].astype(bool)
        qedited=st.data_editor(q_df,key="questions_editor",hide_index=True,use_container_width=True,num_rows="dynamic",
           column_config={"Include":st.column_config.CheckboxColumn(),"Client answer":st.column_config.TextColumn(width="large"),
           "Reviewer decision":st.column_config.SelectboxColumn(options=["Pending","Accepted","Needs follow-up","Rejected"],required=True)})
        q_records=qedited.to_dict("records")
        st.session_state["questions_data"]=q_records
        selected=[q for q in q_records if q.get("Include",True)]
        answered=sum(bool(str(q.get("Client answer","")).strip()) for q in selected)
        st.metric("Selected questions answered",f"{answered} / {len(selected)}")
        st.caption("Client answers are evidence to review; they do not automatically approve requirements.")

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
        if not st.session_state.get("brief_text"): st.session_state["brief_text"]=draft
        if st.button("Regenerate brief from current review",help="Rebuilds the draft using the latest requirement decisions, client answers and deliverables. Your manual edits to the brief will be replaced."):
            st.session_state["brief_editor"]=draft
            st.session_state["brief_text"]=draft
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
        workspace=build_workspace(st.session_state["title_input"],result.get("domain",st.session_state["domain_input"]),st.session_state["users_input"],source,result,req_records,q_records,brief_text,summary,scope,acceptance,assumptions,st.session_state.get("llm_result"),deliverable_records)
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
        if st.button("Save complete workspace",type="primary",use_container_width=True,disabled=not analysis_is_current):
            try:
                pid=save_project(st.session_state["title_input"],result.get("domain",st.session_state["domain_input"]),source,workspace,st.session_state.get("active_project_id"))
                st.session_state["active_project_id"]=pid
                st.success(f"Complete workspace saved as project #{pid}.")
            except Exception as e: st.error(f"Save failed: {e}")
        xlsx=export_xlsx(workspace); js=export_json(workspace)
        d1,d2=st.columns(2)
        with d1: st.download_button("Download complete Excel workbook",data=xlsx,file_name="BriefReady_Reviewed_Export.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True,disabled=not analysis_is_current)
        with d2: st.download_button("Download structured JSON",data=js,file_name="BriefReady_Reviewed_Export.json",mime="application/json",use_container_width=True,disabled=not analysis_is_current)

else:
    st.info("Start by pasting a client request and selecting Analyse request. Your analysis will appear here for review.")
