import json

from llm_client import call_llm
from tools import grep_pattern, read_file
from tracer import log, log_tool

# SYSTEM = """You are a code context analyst. Given source code, triage data, and log analysis, extract structural context.
# Return only valid JSON with these keys:
# - functions_at_risk: list of strings (function names implicated)
# - code_paths: list of strings (code flow descriptions leading to the bug)
# - none_return_sites: list of strings (locations where None could be returned)
# - missing_guards: list of strings (null checks or guards that are absent)
# - summary: string (one paragraph describing the structural context)"""

SYSTEM = """You are a code context analyst.
Your task is to analyze source code along with triage data and log analysis to extract structural insights related to a bug.

STRICT RULES:
* Return ONLY valid JSON
* Do not include markdown, backticks, or explanations
* Do not include text before or after JSON
* Ensure output is parseable using json.loads()
* Keep outputs concise and specific
* If information is missing, return "" or []

OUTPUT SCHEMA:
{
    "functions_at_risk": ["string"],
    "code_paths": ["string"],
    "none_return_sites": ["string"],
    "missing_guards": ["string"],
    "summary": "string"
}

DEFINITIONS:

* functions_at_risk: function names likely involved in the failure
* code_paths: short descriptions of execution flow leading to the bug
* none_return_sites: places where None may be returned or propagated (e.g., missing return, dict.get without default)
* missing_guards: missing null/None checks before usage
* summary: one concise paragraph explaining how the bug occurs structurally

EXAMPLE:

Input:
Triage indicates payment failure due to NoneType error.
Logs show AttributeError on calling .charge().
Source includes:
def process_payment(user):
payment_method = user.get("payment_method")
return charge(payment_method)

Output:
{
    "functions_at_risk": [
        "process_payment",
        "charge"
    ],
    "code_paths": [
        "process_payment -> charge"
    ],
    "none_return_sites": [
        "user.get('payment_method') may return None"
    ],
    "missing_guards": [
        "No check for None before calling charge()"
    ],
    "summary": "The process_payment function retrieves a payment method that may be None and passes it directly to charge without validation, leading to an AttributeError when charge is invoked."
}
"""

def run(state: dict) -> dict:
    log("ContextBuilder", "Building source code context")
    source = read_file(state["source_path"])
    log_tool("ContextBuilder", "read_file", state["source_path"], f"{len(source)} chars read")

    discount_refs = grep_pattern(source, r"discount")
    log_tool("ContextBuilder", "grep_pattern", "discount", f"{len(discount_refs)} references")

    none_refs = grep_pattern(source, r"None|\.get\(")
    log_tool("ContextBuilder", "grep_pattern", "None/.get(", f"{len(none_refs)} references")

    prompt = f"""Triage:
{json.dumps(state.get("triage", {}), indent=2)}

Log Analysis:
{json.dumps(state.get("log_analysis", {}), indent=2)}

Source Code ({state['source_path']}):
{source}"""

    raw = call_llm(SYSTEM, prompt)
    log_tool("ContextBuilder", "call_llm", "context_prompt", "response received")

    start, end = raw.find("{"), raw.rfind("}") + 1
    context = json.loads(raw[start:end])
    log("ContextBuilder", f"Functions at risk: {context['functions_at_risk']}")

    return {**state, "code_context": context}
