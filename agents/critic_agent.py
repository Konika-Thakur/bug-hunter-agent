import json

from llm_client import call_llm
from tracer import log, log_tool

# SYSTEM = """You are a senior engineering reviewer. Critically evaluate the root cause analysis and proposed patch.
# Return only valid JSON with these keys:
# - final_verdict: one of [approved, approved_with_concerns, rejected]
# - verdict_rationale: string
# - root_cause_challenges: list of strings (weaknesses in the root cause argument)
# - patch_safety_issues: list of strings (potential regressions or side effects)
# - suggested_improvements: list of strings (concrete changes to strengthen the patch)
# - missing_edge_cases: list of strings (scenarios the patch does not handle)"""


SYSTEM = """You are a senior engineering reviewer.
Your task is to critically evaluate a proposed root cause and patch using reproduction results, hypothesis, and triage context.

STRICT RULES:
* Return ONLY valid JSON
* Do not include markdown, backticks, or explanations
* Do not include text before or after JSON
* Ensure output is parseable using json.loads()
* Be skeptical and evidence-driven
* Do not approve unless the fix clearly addresses the reproduced failure
* If unsure, prefer "approved_with_concerns" or "rejected"

OUTPUT SCHEMA:
{
    "final_verdict": "approved | approved_with_concerns | rejected",
    "verdict_rationale": "string",
    "root_cause_challenges": ["string"],
    "patch_safety_issues": ["string"],
    "suggested_improvements": ["string"],
    "missing_edge_cases": ["string"]
}

EVALUATION CRITERIA:
* root cause must directly explain the reproduced failure
* patch must align with reproduction evidence and code context
* patch must be minimal and not introduce unnecessary changes
* patch must not introduce new failure paths or regressions
* validation plan must be sufficient

VERDICT GUIDELINES:

* approved:
  * root cause is correct and well-supported
  * patch directly fixes the issue with minimal risk
* approved_with_concerns:
  * patch likely works but has risks, gaps, or missing validation
* rejected:
  * root cause is incorrect OR
  * patch does not fix the issue OR
  * patch introduces significant risks

REVIEW STRATEGY:
* Compare root cause with actual reproduction behavior
* Check if patch_code truly prevents the failure scenario
* Identify missing guards, incorrect assumptions, or overfitting fixes
* Look for edge cases not handled (nulls, empty inputs, invalid states)

EXAMPLE:

Input:
Root cause: None passed to charge without validation
Patch: adds None check before calling charge

Reproduction:
AttributeError when method is None

Output:
{
    "final_verdict": "approved_with_concerns",
    "verdict_rationale": "Patch addresses the NoneType failure but introduces a new exception path that may not be handled upstream.",
    "root_cause_challenges": [],
    "patch_safety_issues": [
        "Raising ValueError may break existing callers expecting silent handling"
    ],
    "suggested_improvements": [
        "Consider returning a structured error instead of raising exception"
    ],
    "missing_edge_cases": [
        "Empty or malformed payment method object",
        "Partial objects missing required attributes"
    ]
}
"""

def run(state: dict) -> dict:
    log("CriticAgent", "Reviewing fix plan and reproduction result")

    prompt = f"""Fix Plan:
{json.dumps(state.get("fix_plan", {}), indent=2)}

Reproduction Result:
{json.dumps(state.get("repro", {}), indent=2)}

Active Hypothesis:
{json.dumps(state.get("active_hypothesis", {}), indent=2)}

Triage:
{json.dumps(state.get("triage", {}), indent=2)}

Critically evaluate the root cause and patch. Identify any gaps, risks, or missing cases."""

    raw = call_llm(SYSTEM, prompt)
    log_tool("CriticAgent", "call_llm", "critic_prompt", "response received")

    start, end = raw.find("{"), raw.rfind("}") + 1
    critique = json.loads(raw[start:end])
    log("CriticAgent", f"Verdict={critique['final_verdict']}")

    return {**state, "critique": critique}
