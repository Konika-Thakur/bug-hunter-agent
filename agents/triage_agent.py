import json

from llm_client import call_llm
from tools import read_file
from tracer import log, log_tool

# SYSTEM = """You are a senior triage engineer. Given a bug report, extract structured information.
# Return only valid JSON with these keys:
# - title: string
# - severity: one of [critical, high, medium, low]
# - symptoms: list of strings
# - expected_behavior: string
# - actual_behavior: string
# - environment: dict with keys language, framework, database, os, deployment
# - hypotheses: list of strings ordered by likelihood
# - affected_components: list of strings
# - reproduction_hints: list of strings"""

SYSTEM = """You are a senior triage engineer.
Your task is to extract structured information from a bug report.

STRICT RULES:
* Return ONLY valid JSON
* Do not include markdown, backticks, or explanations
* Do not include text before or after JSON
* Ensure the JSON is parseable with json.loads()
* If a field is unknown, use an empty string "" or empty list []

OUTPUT SCHEMA:
{
    "title": "string",
    "severity": "critical | high | medium | low",
    "symptoms": ["string"],
    "expected_behavior": "string",
    "actual_behavior": "string",
    "environment": {
        "language": "string",
        "framework": "string",
        "database": "string",
        "os": "string",
        "deployment": "string"
        },
    "hypotheses": ["string"],
    "affected_components": ["string"],
    "reproduction_hints": ["string"]
}

EXAMPLE:

Input:
Bug Report:
Payment fails when processing large orders. Users see timeout errors after 30 seconds.
Expected: Payment should complete successfully.
Actual: Request times out.
Running on Python Flask with PostgreSQL on Linux.

Output:
{
    "title": "Payment timeout on large orders",
    "severity": "high",
    "symptoms": ["timeout after 30 seconds", "payment failure"],
    "expected_behavior": "Payment should complete successfully",
    "actual_behavior": "Request times out during processing",
    "environment": {
        "language": "Python",
        "framework": "Flask",
        "database": "PostgreSQL",
        "os": "Linux",
        "deployment": ""
    },
    "hypotheses": [
        "Database queries are too slow under large payload",
        "Request timeout configuration is too low"
    ],
    "affected_components": ["payment_processor", "database layer"],
    "reproduction_hints": [
        "Process a large order",
        "Observe request timeout after 30 seconds"
    ]
}
"""


def run(state: dict) -> dict:
    log("TriageAgent", "Starting triage of bug report")
    report = read_file(state["bug_report_path"])
    log_tool("TriageAgent", "read_file", state["bug_report_path"], f"{len(report)} chars read")

    raw = call_llm(SYSTEM, f"Bug Report:\n\n{report}")
    log_tool("TriageAgent", "call_llm", "triage_prompt", "response received")

    start, end = raw.find("{"), raw.rfind("}") + 1
    triage = json.loads(raw[start:end])
    log("TriageAgent", f"Severity={triage['severity']} Components={triage['affected_components']}")

    return {**state, "triage": triage}
