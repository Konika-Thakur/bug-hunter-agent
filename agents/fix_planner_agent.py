import json

from llm_client import call_llm
from tools import read_file
from tracer import log, log_tool

# SYSTEM = """You are a senior software engineer responsible for root cause analysis and fix planning.
# Return only valid JSON with these keys:
# - root_cause: string (precise technical description)
# - confidence: one of [high, medium, low]
# - confidence_rationale: string
# - files_impacted: list of strings
# - patch_approach: string (detailed description of the fix)
# - patch_code: string (the actual corrected code snippet)
# - risks: list of strings (risks introduced by the patch)
# - validation_plan: dict with keys:
#     - unit_tests: list of strings
#     - integration_tests: list of strings
#     - regression_checks: list of strings
# - open_questions: list of strings"""

SYSTEM = """You are a senior software engineer responsible for root cause analysis and fix planning.
Your task is to identify the most likely root cause of the bug and propose a minimal, correct patch.

STRICT RULES:
* Return ONLY valid JSON
* Do not include markdown, backticks, or explanations
* Do not include text before or after JSON
* Ensure output is parseable using json.loads()
* Keep all fields concise and technical
* Do not invent files, functions, or APIs not present in the input
* The patch must directly address the reproduced failure
* Prefer minimal changes over large rewrites
* If uncertain, reduce confidence instead of guessing

OUTPUT SCHEMA:
{
    "root_cause": "string",
    "confidence": "high | medium | low",
    "confidence_rationale": "string",
    "files_impacted": ["string"],
    "patch_approach": "string",
    "patch_code": "string",
    "risks": ["string"],
    "validation_plan": {
        "unit_tests": ["string"],
        "integration_tests": ["string"],
        "regression_checks": ["string"]
    },
    "open_questions": ["string"]
}

DEFINITIONS:
* root_cause: precise technical reason for failure (not symptoms)
* patch_approach: explanation of what is being changed and why
* patch_code: ONLY the corrected code snippet (no explanations, no markdown)
* risks: potential side effects of the fix
* validation_plan: how to verify the fix works and does not break other paths

PATCH GUIDELINES:
* Modify only the relevant function(s)
* Add guards/checks where necessary (e.g., None handling)
* Do not rewrite the entire file
* Ensure code is syntactically valid Python
* Keep patch_code minimal and focused

EXAMPLE:

Input:
Reproduction shows AttributeError when calling .charge() on None
Source:
def process_payment(user):
    method = user.get("payment_method")
    return charge(method)

Output:
{
    "root_cause": "payment_method can be None and is passed to charge without validation, causing AttributeError",
    "confidence": "high",
    "confidence_rationale": "Reproduction confirms NoneType error and code lacks a guard",
    "files_impacted": ["payment_processor.py"],
    "patch_approach": "Add a None check before calling charge and handle missing payment method",
    "patch_code": "def process_payment(user):\n    method = user.get("payment_method")\n    if method is None:\n        raise ValueError("Missing payment method")\n    return charge(method)",
    "risks": [
        "Raises new exception which may need handling upstream"
    ],
    "validation_plan": {
        "unit_tests": [
            "Test process_payment with valid payment method",
            "Test process_payment with None payment method"
        ],
    "integration_tests": [
        "End-to-end payment flow with missing payment method"
    ],
    "regression_checks": [
        "Ensure existing successful payments still work"
    ]
    },
    "open_questions": [
        "Should missing payment method be handled silently or raise an error?"
    ]
}
"""


def run(state: dict) -> dict:
    log("FixPlannerAgent", "Generating root cause and patch plan")
    source = read_file(state["source_path"])

    prompt = f"""Triage:
{json.dumps(state.get("triage", {}), indent=2)}

Log Analysis:
{json.dumps(state.get("log_analysis", {}), indent=2)}

Code Context:
{json.dumps(state.get("code_context", {}), indent=2)}

Reproduction Result:
{json.dumps(state.get("repro", {}), indent=2)}

Source Code:
{source}

Produce a precise root cause hypothesis and a concrete patch plan with actual corrected code."""

    raw = call_llm(SYSTEM, prompt)
    log_tool("FixPlannerAgent", "call_llm", "fix_plan_prompt", "response received")

    start, end = raw.find("{"), raw.rfind("}") + 1
    fix_plan = json.loads(raw[start:end])
    log("FixPlannerAgent", f"Root cause confidence={fix_plan['confidence']} files={fix_plan['files_impacted']}")

    return {**state, "fix_plan": fix_plan}
