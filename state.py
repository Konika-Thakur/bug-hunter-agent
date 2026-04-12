from typing import Any, TypedDict


class AgentState(TypedDict):
    bug_report_path: str
    log_path: str
    source_path: str
    triage: dict[str, Any]
    log_analysis: dict[str, Any]
    code_context: dict[str, Any]
    hypotheses: list[dict[str, Any]]
    active_hypothesis: dict[str, Any]
    repro: dict[str, Any]
    repro_attempts: int
    fix_plan: dict[str, Any]
    critique: dict[str, Any]
    error: str
