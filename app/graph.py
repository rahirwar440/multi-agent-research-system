"""
THE GRAPH — this is where the multi-agent workflow is actually assembled.

Flow:
    researcher -> analyst -> coder -> writer -> validator
                                          ^         |
                                          |         v
                                   (if rejected) (if approved -> END)

This conditional edge (validator -> writer OR validator -> END) is what
makes this a true "agentic" system rather than a static chain: the graph
decides its own path at runtime based on the validator's judgment.
"""
from langgraph.graph import StateGraph, END
from app.state import AgentState
from app.agents.researcher import researcher_node
from app.agents.analyst import analyst_node
from app.agents.coder import coder_node
from app.agents.writer import writer_node
from app.agents.validator import validator_node


def route_after_validation(state: AgentState) -> str:
    """Decides where to go after the validator runs."""
    if state.get("is_approved"):
        return "end"
    return "revise"


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("researcher", researcher_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("coder", coder_node)
    graph.add_node("writer", writer_node)
    graph.add_node("validator", validator_node)

    graph.set_entry_point("researcher")

    graph.add_edge("researcher", "analyst")
    graph.add_edge("analyst", "coder")
    graph.add_edge("coder", "writer")
    graph.add_edge("writer", "validator")

    graph.add_conditional_edges(
        "validator",
        route_after_validation,
        {
            "end": END,
            "revise": "writer",
        },
    )

    return graph.compile()


# Compiled graph, ready to invoke or stream
agent_graph = build_graph()
