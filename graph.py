from langgraph.graph import END, StateGraph

from agents import (
    context_builder,
    critic_agent,
    fix_planner_agent,
    hypothesis_ranker,
    log_analyst_agent,
    reproduction_agent,
    triage_agent,
)
from state import AgentState
from tracer import log


def _route_after_repro(state: AgentState) -> str:
    repro = state.get("repro", {})
    hypotheses = state.get("hypotheses", [])
    active = state.get("active_hypothesis", {})
    remaining = [h for h in hypotheses if h.get("id") != active.get("id")]

    if repro.get("reproduced"):
        log("Graph", "Repro succeeded, routing to fix_planner")
        return "fix_planner"
    if repro.get("not_reproducible") and remaining:
        log("Graph", f"Repro exhausted for hypothesis {active.get('id')}, trying next")
        return "reproduction"
    log("Graph", "All hypotheses exhausted, routing to fix_planner with partial evidence")
    return "fix_planner"


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("triage", triage_agent.run)
    graph.add_node("log_analyst", log_analyst_agent.run)
    graph.add_node("context_builder", context_builder.run)
    graph.add_node("hypothesis_ranker", hypothesis_ranker.run)
    graph.add_node("reproduction", reproduction_agent.run)
    graph.add_node("fix_planner", fix_planner_agent.run)
    graph.add_node("critic", critic_agent.run)

    graph.set_entry_point("triage")
    graph.add_edge("triage", "log_analyst")
    graph.add_edge("log_analyst", "context_builder")
    graph.add_edge("context_builder", "hypothesis_ranker")
    graph.add_edge("hypothesis_ranker", "reproduction")
    graph.add_conditional_edges(
        "reproduction",
        _route_after_repro,
        {"reproduction": "reproduction", "fix_planner": "fix_planner"},
    )
    graph.add_edge("fix_planner", "critic")
    graph.add_edge("critic", END)

    return graph.compile()
