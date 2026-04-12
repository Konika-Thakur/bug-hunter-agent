import json
import os

from config import FINAL_REPORT, INPUTS, OUTPUT_DIR
from graph import build_graph
from tracer import log


def _initial_state() -> dict:
    return {
        "bug_report_path": INPUTS["bug_report"],
        "log_path": INPUTS["log_file"],
        "source_path": INPUTS["source_file"],
        "triage": {},
        "log_analysis": {},
        "code_context": {},
        "hypotheses": [],
        "active_hypothesis": {},
        "repro": {},
        "repro_attempts": 0,
        "fix_plan": {},
        "critique": {},
        "error": "",
    }


def _assemble_report(state: dict) -> dict:
    triage = state["triage"]
    log_analysis = state["log_analysis"]
    repro = state["repro"]
    fix_plan = state["fix_plan"]
    critique = state["critique"]

    return {
        "bug_summary": {
            "title": triage.get("title", ""),
            "severity": triage.get("severity", ""),
            "symptoms": triage.get("symptoms", []),
            "scope": triage.get("affected_components", []),
        },
        "evidence": {
            "stack_traces": log_analysis.get("stack_traces", []),
            "key_log_lines": log_analysis.get("key_evidence", []),
            "error_frequency": log_analysis.get("error_frequency", ""),
            "deploy_correlation": log_analysis.get("deploy_correlation", ""),
            "red_herrings": log_analysis.get("red_herrings", []),
        },
        "hypotheses": {
            "all": state.get("hypotheses", []),
            "selected": state.get("active_hypothesis", {}),
        },
        "repro": {
            "script_path": repro.get("script_path", ""),
            "run_command": repro.get("run_command", ""),
            "reproduced": repro.get("reproduced", False),
            "not_reproducible": repro.get("not_reproducible", False),
            "attempts": repro.get("attempts", 0),
            "stdout": repro.get("stdout", ""),
            "stderr": repro.get("stderr", ""),
        },
        "root_cause": {
            "hypothesis": fix_plan.get("root_cause", ""),
            "confidence": fix_plan.get("confidence", ""),
            "rationale": fix_plan.get("confidence_rationale", ""),
        },
        "patch_plan": {
            "files_impacted": fix_plan.get("files_impacted", []),
            "approach": fix_plan.get("patch_approach", ""),
            "patch_code": fix_plan.get("patch_code", ""),
            "risks": fix_plan.get("risks", []),
        },
        "validation_plan": fix_plan.get("validation_plan", {}),
        "open_questions": fix_plan.get("open_questions", []),
        "review": {
            "verdict": critique.get("final_verdict", ""),
            "rationale": critique.get("verdict_rationale", ""),
            "root_cause_challenges": critique.get("root_cause_challenges", []),
            "patch_safety_issues": critique.get("patch_safety_issues", []),
            "suggested_improvements": critique.get("suggested_improvements", []),
            "missing_edge_cases": critique.get("missing_edge_cases", []),
        },
    }


def run() -> dict:
    log("Orchestrator", "Pipeline started")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    pipeline = build_graph()
    final_state = pipeline.invoke(_initial_state())

    report = _assemble_report(final_state)
    with open(FINAL_REPORT, "w") as f:
        json.dump(report, f, indent=2)

    log("Orchestrator", f"Final report written to {FINAL_REPORT}")
    return report
