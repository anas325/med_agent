from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from .nodes import (
    collect_answer_node,
    generate_question_node,
    physician_review_node,
    recommend_care_node,
    report_agent_node,
    supervisor_node,
    synthesize_node,
)
from .state import AgentState


def _supervisor_route(state: AgentState) -> str:
    step = state.get("next_step", "diagnostic_agent")
    if step == "end":
        return END
    return step


def _diagnostic_route(state: AgentState) -> str:
    return "generate_question" if state["question_count"] < 5 else "synthesize"


def build_graph():
    builder = StateGraph(AgentState)

    # Nodes
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("generate_question", generate_question_node)
    builder.add_node("collect_answer", collect_answer_node)
    builder.add_node("synthesize", synthesize_node)
    builder.add_node("recommend_care", recommend_care_node)
    builder.add_node("physician_review", physician_review_node)
    builder.add_node("report_agent", report_agent_node)

    # Entry point
    builder.add_edge(START, "supervisor")

    # Supervisor routes to the appropriate agent
    builder.add_conditional_edges(
        "supervisor",
        _supervisor_route,
        {
            "diagnostic_agent": "generate_question",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            END: END,
        },
    )

    # Diagnostic loop: generate → collect (×5) → synthesize → recommend_care → supervisor
    builder.add_edge("generate_question", "collect_answer")
    builder.add_conditional_edges("collect_answer", _diagnostic_route)
    builder.add_edge("synthesize", "recommend_care")
    builder.add_edge("recommend_care", "supervisor")

    # Physician review → supervisor
    builder.add_edge("physician_review", "supervisor")

    # Report agent → supervisor
    builder.add_edge("report_agent", "supervisor")

    return builder.compile(checkpointer=MemorySaver())
