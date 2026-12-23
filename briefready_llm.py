"""Optional OpenAI-compatible LLM adapter. No credentials are bundled."""
import json, os, urllib.request, urllib.error

SYSTEM = """Extract only requirements supported by the supplied client request.
Never invent facts. Return JSON with summary, requirements, questions, risks.
Each requirement has text, classification, evidence_quote, rationale,
clarification_question. Classifications: confirmed, unclear, missing, suggested.
For evidence review use evidence_support: supported, partial, unsupported,
or contradictory, with a short reason. Be conservative and require human review."""

def configured():
    return all(os.getenv(k) for k in (
        "BRIEFREADY_LLM_BASE_URL", "BRIEFREADY_LLM_API_KEY", "BRIEFREADY_LLM_MODEL"))

def _call(task):
    if not configured():
        raise RuntimeError("Configure BRIEFREADY_LLM_BASE_URL, BRIEFREADY_LLM_API_KEY and BRIEFREADY_LLM_MODEL.")
    base=os.environ["BRIEFREADY_LLM_BASE_URL"].rstrip("/")
    url=base if base.endswith("/chat/completions") else base+"/chat/completions"
    body={"model":os.environ["BRIEFREADY_LLM_MODEL"],"temperature":0,
          "response_format":{"type":"json_object"},
          "messages":[{"role":"system","content":SYSTEM},
                      {"role":"user","content":json.dumps(task)}]}
    req=urllib.request.Request(url,data=json.dumps(body).encode(),
        headers={"Authorization":"Bearer "+os.environ["BRIEFREADY_LLM_API_KEY"],
                 "Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=45) as r: data=json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"LLM provider returned HTTP {e.code}.") from e
    except urllib.error.URLError as e:
        raise RuntimeError("Could not reach configured LLM provider.") from e
    try: return json.loads(data["choices"][0]["message"]["content"])
    except Exception as e: raise RuntimeError("Provider returned invalid JSON.") from e

def extract_requirements(original_request, domain="Other"):
    result=_call({"task":"Analyse this request.","domain":domain,"original_request":original_request})
    if not isinstance(result.get("requirements"),list):
        raise RuntimeError("LLM response has no requirements array.")
    for item in result["requirements"]:
        quote=str(item.get("evidence_quote",""))
        item["exact_quote_exists"]=bool(quote) and quote in original_request
        item["human_review_required"]=True
        if not item["exact_quote_exists"] and item.get("classification")=="confirmed":
            item["classification"]="unclear"
            item["rationale"]="Evidence quote is not an exact source substring; review required."
    result["advisory_only"]=True
    return result

def verify_evidence(original_request, requirement, evidence_quote):
    if not evidence_quote or evidence_quote not in original_request:
        return {"evidence_support":"unsupported",
                "reason":"Evidence quote is not an exact substring of the original request.",
                "human_review_required":True}
    result=_call({"task":"Does the quote support the requirement without adding unstated meaning?",
                  "original_request":original_request,"requirement":requirement,
                  "evidence_quote":evidence_quote})
    support=result.get("evidence_support","partial")
    if support not in ("supported","partial","unsupported","contradictory"): support="partial"
    return {"evidence_support":support,"reason":str(result.get("reason","")),
            "human_review_required":True,"advisory_only":True}
