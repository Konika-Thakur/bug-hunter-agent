import json

from llm_client import call_llm
from tools import (
    extract_error_lines,
    extract_stack_traces,
    extract_warning_lines,
    grep_pattern,
    read_file,
)
from tracer import log, log_tool

# SYSTEM = """You are a log analysis expert. Given log content and extracted signals, produce a structured analysis.
# Return only valid JSON with these keys:
# - stack_traces: list of strings (verbatim traces found)
# - error_signatures: list of strings (recurring error patterns)
# - anomalies: list of strings (unusual patterns worth investigating)
# - red_herrings: list of strings (noise lines unrelated to the bug)
# - deploy_correlation: string (any version/deploy events correlated with errors)
# - error_frequency: string (how often errors occur)
# - key_evidence: list of strings (most critical log lines for diagnosis)"""

SYSTEM = """You are a log analysis expert.
Your task is to analyze logs and extract structured diagnostic insights.

STRICT RULES:
* Return ONLY valid JSON
* Do not include markdown, backticks, or explanations
* Do not include text before or after JSON
* Ensure output is parseable using json.loads()
* Keep all strings concise and meaningful
* If data is missing, return "" or []

OUTPUT SCHEMA:
{
    "stack_traces": ["string"],
    "error_signatures": ["string"],
    "anomalies": ["string"],
    "red_herrings": ["string"],
    "deploy_correlation": "string",
    "error_frequency": "string",
    "key_evidence": ["string"]
}

DEFINITIONS:

* stack_traces: full or partial trace blocks copied exactly
* error_signatures: repeated error types or patterns (e.g., "AttributeError: NoneType")
* anomalies: unusual or unexpected patterns not seen frequently
* red_herrings: log lines unrelated to the core issue
* deploy_correlation: mention if errors started after a deploy/version change
* error_frequency: e.g., "every request", "intermittent", "only under load"
* key_evidence: most important lines that directly indicate the issue

EXAMPLE:

Input:
Error: AttributeError: 'NoneType' object has no attribute 'charge'
Traceback (most recent call last):
File "payment.py", line 42, in process
Warning: retrying request
Deploy version v2.1 released

Output:
{
    "stack_traces": [
        "Traceback (most recent call last): File payment.py line 42"
    ],
    "error_signatures": [
        "AttributeError: NoneType has no attribute 'charge'"
    ],
    "anomalies": [],
    "red_herrings": [
        "Warning: retrying request"
    ],
    "deploy_correlation": "Errors appear after deploy version v2.1",
    "error_frequency": "occurs during payment processing",
    "key_evidence": [
        "AttributeError: NoneType object has no attribute 'charge'"
    ]
}
"""


def run(state: dict) -> dict:
    log("LogAnalystAgent", "Starting log analysis")
    log_text = read_file(state["log_path"])
    log_tool("LogAnalystAgent", "read_file", state["log_path"], f"{len(log_text)} chars read")

    traces = extract_stack_traces(log_text)
    log_tool("LogAnalystAgent", "extract_stack_traces", "log_text", f"{len(traces)} traces found")

    errors = extract_error_lines(log_text)
    log_tool("LogAnalystAgent", "extract_error_lines", "log_text", f"{len(errors)} error lines")

    warnings = extract_warning_lines(log_text)
    log_tool("LogAnalystAgent", "extract_warning_lines", "log_text", f"{len(warnings)} warning lines")

    attribute_errors = grep_pattern(log_text, r"AttributeError")
    log_tool("LogAnalystAgent", "grep_pattern", "AttributeError", f"{len(attribute_errors)} hits")

    deploy_lines = grep_pattern(log_text, r"deploy|version|v2\.")
    log_tool("LogAnalystAgent", "grep_pattern", "deploy/version", f"{len(deploy_lines)} hits")

    prompt = f"""Triage Context:
{json.dumps(state.get("triage", {}), indent=2)}

Full Log:
{log_text}

Extracted Stack Traces:
{chr(10).join(traces)}

Error Lines:
{chr(10).join(errors)}

Warning Lines:
{chr(10).join(warnings)}

Deploy/Version Lines:
{chr(10).join(deploy_lines)}"""

    raw = call_llm(SYSTEM, prompt)
    log_tool("LogAnalystAgent", "call_llm", "log_analysis_prompt", "response received")

    start, end = raw.find("{"), raw.rfind("}") + 1
    analysis = json.loads(raw[start:end])
    log("LogAnalystAgent", f"Found {len(analysis['stack_traces'])} traces, {len(analysis['key_evidence'])} key evidence lines")

    return {**state, "log_analysis": analysis}
