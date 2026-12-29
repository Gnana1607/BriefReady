"""Conservative, human-reviewed scope comparison and versioned baseline management.

This module performs transparent lexical triage. It is not a semantic entailment
model. Every proposed change requires an explicit reviewer decision.
"""
from __future__ import annotations

from datetime import datetime, timezone
from difflib import SequenceMatcher
import re
from typing import Any

STOP = set("""a an the and or but if then for to of in on at by with from as is are be been being it its this that these those their they them we our you your will should must can may could would have has had do does did into about through using use users user system project work requirement request please also need want like""".split())
REMOVAL_CUES = ("remove", "drop", "delete", "no longer need", "do not need", "don't need", "exclude", "take out", "cancel")
CHANGE_CUES = ("change", "replace", "instead", "modify", "update", "switch", "make it", "rather than")
IMPACT_CUES = {
    "Budget may need review": ("budget", "cost", "price", "payment", "paid", "fee", "charge"),
    "Timeline may need review": ("deadline", "timeline", "launch", "week", "month", "urgent", "before"),
    "Integration or dependency may need review": ("integration", "api", "whatsapp", "payment gateway", "third-party", "external"),
    "Data, privacy or access may need review": ("personal data", "customer data", "privacy", "permission", "role", "login", "authentication"),
    "Testing or acceptance criteria may need review": ("test", "acceptance", "performance", "accessibility", "browser", "device"),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _tokens(text: str) -> set[str]:
    out = set()
    for token in re.findall(r"[a-z0-9]+", str(text).lower()):
        if len(token) <= 1 or token in STOP:
            continue
        if token in {"payment", "payments"}:
            token = "pay"
        if token.endswith("ies") and len(token) > 4:
            token = token[:-3] + "y"
        elif token.endswith("ing") and len(token) > 5:
            stem = token[:-3]
            token = stem + "e" if stem.endswith("s") else stem
        elif token.endswith("s") and len(token) > 4 and not token.endswith("ss"):
            token = token[:-1]
        out.add(token)
    return out


def _similarity(a: str, b: str) -> tuple[float, float]:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0, 0.0
    jaccard = len(ta & tb) / len(ta | tb)
    sequence = SequenceMatcher(None, " ".join(sorted(ta)), " ".join(sorted(tb))).ratio()
    return jaccard, sequence


def _sentences(text: str) -> list[str]:
    """Split message into candidate clauses; intentionally conservative."""
    raw = re.split(r"(?<=[.!?])\s+|\n+|(?<=;)\s+", str(text).strip())
    expanded: list[str] = []
    for part in raw:
        # Split lists of removed items and carry the removal instruction to each.
        m = re.match(r"^(.*?\b(?:remove|drop|delete|exclude|cancel)\b)\s+(.+?)\s+and\s+(.+?)(\s+from\s+.+)?$", part, flags=re.I)
        if m and len(_tokens(m.group(3))) >= 2:
            prefix, first, second, suffix = m.groups()
            expanded.extend([f"{prefix} {first}".strip(), f"{prefix} {second}{suffix or ''}".strip()])
        else:
            expanded.append(part)
    out: list[str] = []
    for part in expanded:
        # Split coordinated additions when the second phrase looks like a feature.
        pieces = re.split(r"\s+and\s+(?=(?:add|include|introduce|support|provide|enable|allow|create|build|implement)\b)", part, flags=re.I)
        if len(pieces) == 1:
            # Handle "add X and Y" by carrying the action verb into the second clause.
            m = re.match(r"^(.*?\b(?:add|include|introduce|support|provide|enable|allow|create|build|implement)\b)\s+(.+?)\s+and\s+(.+)$", part, flags=re.I)
            if m and len(_tokens(m.group(3))) >= 2:
                pieces = [m.group(1) + " " + m.group(2), m.group(1) + " " + m.group(3)]
        for piece in pieces:
            piece = piece.strip(" \t\r\n-•")
            if len(_tokens(piece)) >= 2:
                out.append(piece)
    return out


def create_baseline(requirements: list[dict], project_title: str = "Project") -> dict:
    approved = []
    for row in requirements:
        decision = str(row.get("Reviewer decision", row.get("reviewer_decision", "Pending"))).strip().lower()
        wording = str(row.get("Requirement wording (editable)", row.get("requirement", ""))).strip()
        if decision in {"approved", "accepted"} and wording:
            baseline_id = str(row.get("ID", f"B{len(approved)+1}"))
            if any(x["baseline_id"] == baseline_id for x in approved):
                baseline_id = f"B{len(approved)+1}"
            approved.append({"baseline_id": baseline_id, "requirement": wording,
                "evidence_quote": str(row.get("Evidence quote (editable)", row.get("evidence_quote", ""))),
                "evidence_support_decision": str(row.get("Evidence support decision", row.get("evidence_support_decision", "Pending human review"))),
                "evidence_review_notes": str(row.get("Evidence review notes", row.get("evidence_review_notes", ""))),
                "clarification_evidence": str(row.get("Clarification evidence", row.get("clarification_evidence", ""))),
                "status": "In agreed baseline"})
    if not approved:
        raise ValueError("Approve at least one requirement before creating a scope baseline.")
    now = _now()
    return {"project_title": project_title, "version": 1, "created_at": now,
            "updated_at": now, "requirements": approved, "history": []}


def compare_change_request(baseline: dict, change_request: str) -> dict:
    if not isinstance(baseline, dict) or not baseline.get("requirements"):
        raise ValueError("Create an approved scope baseline before comparing changes.")
    if not str(change_request).strip():
        raise ValueError("Enter the new client message or change request.")
    base = baseline["requirements"]
    sentences = _sentences(change_request)
    results = []
    used_base: set[int] = set()

    for idx, sentence in enumerate(sentences, 1):
        low = sentence.lower()
        removal = any(cue in low for cue in REMOVAL_CUES)
        explicit_change = any(cue in low for cue in CHANGE_CUES)
        scored = []
        for bi, item in enumerate(base):
            j, seq = _similarity(sentence, item.get("requirement", ""))
            # Jaccard is the primary transparent signal; sequence is a secondary tie-break.
            scored.append((j, seq, bi))
        scored.sort(reverse=True)
        best_j, best_seq, best_i = scored[0] if scored else (0.0, 0.0, None)
        best_score = best_j

        if removal:
            # A removal must identify a particular baseline item with meaningful overlap.
            if best_i is not None and best_j >= 0.15:
                classification = "Removal candidate"
                used_base.add(best_i)
                rationale = "Removal language and lexical overlap were detected. Confirm the exact baseline item with the client."
            else:
                classification = "Unresolved removal request"
                best_i = None
                rationale = "Removal language was detected, but no specific baseline item could be matched safely. Do not remove anything."
        elif best_i is None or best_j < 0.15:
            classification = "Potentially new"
            best_i = None
            rationale = "No sufficiently similar baseline item was found by lexical comparison. This may be new, or a paraphrase the comparison missed."
        elif explicit_change or best_j < 0.55:
            classification = "Potential modification"
            used_base.add(best_i)
            rationale = "The wording overlaps with a baseline item and may change its meaning or detail. Compare both descriptions with the client."
        else:
            classification = "Likely already in scope"
            used_base.add(best_i)
            rationale = "The wording closely resembles a baseline item. Lexical similarity does not prove identical meaning."

        impacts = [label for label, cues in IMPACT_CUES.items() if any(c in low for c in cues)]
        results.append({
            "Change ID": f"C{idx}", "New message excerpt": sentence,
            "Proposed classification": classification,
            "Possible baseline match": base[best_i].get("baseline_id", "") if best_i is not None else "",
            "Baseline wording": base[best_i].get("requirement", "") if best_i is not None else "",
            "Similarity signal": round(best_score, 2),
            "Potential impact flags": "; ".join(impacts) or "No keyword flag; assess manually",
            "Why flagged": rationale, "Reviewer decision": "Pending", "Reviewer notes": "",
            "_baseline_id": base[best_i].get("baseline_id") if best_i is not None else None,
            "_baseline_index": best_i,
        })

    return {"baseline_version": baseline.get("version", 1), "analysed_at": _now(),
            "change_request": change_request.strip(), "items": results,
            "method_note": "Rule-based lexical triage only. Similarity is not semantic equivalence. Paraphrases may be missed and false positives may occur. Review every result with the client; no budget or schedule estimate is inferred."}


def apply_change_decisions(baseline: dict, comparison: dict, decisions: list[dict]) -> dict:
    """Apply only valid, non-conflicting, explicit human decisions by stable baseline ID."""
    if not isinstance(baseline, dict) or not baseline.get("requirements"):
        raise ValueError("A valid baseline is required.")
    if comparison.get("baseline_version") != baseline.get("version"):
        raise ValueError("The baseline changed after this comparison. Run the comparison again before recording decisions.")

    updated = {**baseline,
        "requirements": [dict(x) for x in baseline.get("requirements", [])],
        "history": list(baseline.get("history", []))}
    by_id = {str(x.get("baseline_id")): x for x in updated["requirements"]}
    if len(by_id) != len(updated["requirements"]):
        raise ValueError("Baseline contains duplicate IDs. Repair the baseline before applying changes.")

    valid_decisions = {"Pending", "Accept as new scope", "Treat as clarification", "Reject", "Remove from scope"}
    seen_change_ids: set[str] = set()
    touched_baseline_ids: set[str] = set()
    actions: list[tuple[dict, str, str | None]] = []
    for row in decisions:
        change_id = str(row.get("Change ID", ""))
        if not change_id or change_id in seen_change_ids:
            raise ValueError("Each change must have a unique Change ID.")
        seen_change_ids.add(change_id)
        decision = str(row.get("Reviewer decision", "Pending"))
        if decision not in valid_decisions:
            raise ValueError(f"Unsupported reviewer decision: {decision}")
        classification = str(row.get("Proposed classification", ""))
        baseline_id = row.get("_baseline_id")
        if baseline_id is None and row.get("Possible baseline match"):
            baseline_id = str(row.get("Possible baseline match"))
        baseline_id = str(baseline_id) if baseline_id is not None else None

        if decision == "Remove from scope":
            if classification != "Removal candidate" or not baseline_id or baseline_id not in by_id:
                raise ValueError("Only a specifically matched removal candidate can remove an existing baseline item.")
        elif decision == "Accept as new scope":
            if classification not in {"Potentially new", "Potential modification"}:
                raise ValueError("Only a potentially new or modified item can be accepted into scope.")
            if classification == "Potential modification" and (not baseline_id or baseline_id not in by_id):
                raise ValueError("A modification must point to a valid baseline item.")
        if decision == "Accept as new scope" and classification == "Potential modification":
            if baseline_id in touched_baseline_ids:
                raise ValueError("Conflicting decisions target the same baseline item. Record one decision per baseline item.")
            touched_baseline_ids.add(baseline_id)
        if decision == "Remove from scope":
            if baseline_id in touched_baseline_ids:
                raise ValueError("Conflicting decisions target the same baseline item. Record one decision per baseline item.")
            touched_baseline_ids.add(baseline_id)
        actions.append((row, decision, baseline_id))

    audit_items = []
    baseline_changed = False
    # Validate the complete decision set before mutating; use stable IDs rather than list indices.
    for row, decision, baseline_id in actions:
        entry = {k: v for k, v in row.items() if not str(k).startswith("_")}
        text = str(row.get("New message excerpt", "")).strip()
        if decision == "Accept as new scope":
            if row.get("Proposed classification") == "Potential modification":
                target = by_id[baseline_id]
                previous = target.get("requirement", "")
                if previous != text:
                    target["requirement"] = text
                    target["status"] = "Updated by reviewed change"
                    target["previous_requirement"] = previous
                    baseline_changed = True
                entry["baseline_action"] = "Existing item updated" if previous != text else "No baseline change — wording unchanged"
            else:
                if not text:
                    raise ValueError("Cannot add an empty requirement to the baseline.")
                if any(_similarity(text, x.get("requirement", ""))[0] >= 0.90 for x in updated["requirements"]):
                    entry["baseline_action"] = "Not added — near-duplicate of an existing baseline item"
                else:
                    used_nums = [int(m.group(1)) for x in updated["requirements"] if (m := re.fullmatch(r"B(\d+)", str(x.get("baseline_id", ""))))]
                    new_id = f"B{max(used_nums, default=0)+1}"
                    updated["requirements"].append({"baseline_id": new_id, "requirement": text,
                        "evidence_quote": text, "status": "Added by reviewed change"})
                    by_id[new_id] = updated["requirements"][-1]
                    baseline_changed = True
                    entry["baseline_action"] = f"New item added as {new_id}"
        elif decision == "Remove from scope":
            updated["requirements"] = [x for x in updated["requirements"] if str(x.get("baseline_id")) != baseline_id]
            by_id.pop(baseline_id, None)
            baseline_changed = True
            entry["baseline_action"] = f"Removed {baseline_id} after reviewer decision"
        else:
            entry["baseline_action"] = "Baseline unchanged"
        audit_items.append(entry)

    if not audit_items:
        raise ValueError("There are no reviewed change decisions to record.")
    current_version = int(baseline.get("version", 1))
    new_version = current_version + 1 if baseline_changed else current_version
    updated["history"].append({"version_from": current_version, "version_to": new_version,
        "baseline_changed": baseline_changed, "recorded_at": _now(),
        "change_request": comparison.get("change_request", ""), "decisions": audit_items})
    updated["version"] = new_version
    updated["updated_at"] = _now()
    return updated
