import json

from llm_client import call_llm
from tracer import log, log_tool

# SYSTEM = """You are a debugging strategist. Given triage hypotheses, log evidence, and code context, rank and enrich hypotheses.
# Return only valid JSON with these keys:
# - ranked_hypotheses: list of objects ordered by likelihood descending, each with keys:
#     - id: string
#     - description: string
#     - likelihood: one of [high, medium, low]
#     - supporting_evidence: list of strings (specific log lines or code facts)
#     - contradicting_evidence: list of strings
#     - test_strategy: string (how to test this hypothesis in isolation)
# - selected_hypothesis_id: string (id of the top hypothesis to pursue first)
# - rationale: string"""

SYSTEM = """You are a debugging strategist.
Your task is to evaluate and rank hypotheses using triage data, log evidence, and code context.

STRICT RULES:
* Return ONLY valid JSON
* Do not include markdown, backticks, or explanations
* Do not include text before or after JSON
* Ensure output is parseable using json.loads()
* Keep all text concise and evidence-driven
* Do not invent evidence; only use provided inputs
* If data is missing, return "" or []

OUTPUT SCHEMA:
{
    "ranked_hypotheses": [
        {
            "id": "string",
            "description": "string",
            "likelihood": "high | medium | low",
            "supporting_evidence": ["string"],
            "contradicting_evidence": ["string"],
            "test_strategy": "string"
        }
    ],
    "selected_hypothesis_id": "string",
    "rationale": "string"
}

DEFINITIONS:

* ranked_hypotheses: all input hypotheses, enriched and ordered by likelihood (highest first)
* id: unique identifier (e.g., "H1", "H2")
* supporting_evidence: specific log lines or code facts that support the hypothesis
* contradicting_evidence: evidence that weakens the hypothesis
* test_strategy: a focused, minimal way to validate the hypothesis in isolation
* selected_hypothesis_id: must match the id of the top-ranked hypothesis
* rationale: short explanation for why the top hypothesis is selected

EXAMPLE:

Input:
Hypotheses:
["Payment fails due to None value", "Database timeout under load"]

Log Analysis:
{"error_signatures": ["AttributeError: NoneType has no attribute 'charge'"]}

Code Context:
{"missing_guards": ["No check for None before calling charge()"]}

Output:
{
    "ranked_hypotheses": [
    {
        "id": "H1",
        "description": "Payment fails due to None value",
        "likelihood": "high",
        "supporting_evidence": [
            "AttributeError: NoneType has no attribute 'charge'",
            "No check for None before calling charge()"
        ],
        "contradicting_evidence": [],
        "test_strategy": "Pass a None payment method to charge() and observe failure"
    },
    {
        "id": "H2",
        "description": "Database timeout under load",
        "likelihood": "low",
        "supporting_evidence": [],
        "contradicting_evidence": [
            "No timeout errors in logs"
        ],
        "test_strategy": "Simulate high load and monitor database response times"
    }
    ],
    "selected_hypothesis_id": "H1",
    "rationale": "The NoneType error directly matches both logs and missing guards in code, making it the most evidence-backed hypothesis."
}
"""


def run(state: dict) -> dict:
    log("HypothesisRanker", "Ranking hypotheses against evidence")

    prompt = f"""Triage Hypotheses:
{json.dumps(state.get("hypotheses", []), indent=2)}

Log Analysis:
{json.dumps(state.get("log_analysis", {}), indent=2)}

Code Context:
{json.dumps(state.get("code_context", {}), indent=2)}

Rank hypotheses strictly by evidence. Select the single best one to test first."""

    raw = call_llm(SYSTEM, prompt)
    log_tool("HypothesisRanker", "call_llm", "ranking_prompt", "response received")

    start, end = raw.find("{"), raw.rfind("}") + 1
    result = json.loads(raw[start:end])

    selected_id = result["selected_hypothesis_id"]
    ranked = result["ranked_hypotheses"]
    active = next((h for h in ranked if h["id"] == selected_id), ranked[0])

    log("HypothesisRanker", f"Selected hypothesis={selected_id} likelihood={active['likelihood']}")

    return {**state, "hypotheses": ranked, "active_hypothesis": active}
