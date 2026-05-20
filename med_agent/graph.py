from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from .nodes import collect_answer_node, generate_question_node, synthesize_node
from .state import DiagnosticState


def _route_after_answer(state: DiagnosticState) -> str:
    return "generate_question" if state["question_count"] < 5 else "synthesize"


def build_graph():
    builder = StateGraph(DiagnosticState)

    builder.add_node("generate_question", generate_question_node)
    builder.add_node("collect_answer", collect_answer_node)
    builder.add_node("synthesize", synthesize_node)

    builder.add_edge(START, "generate_question")
    builder.add_edge("generate_question", "collect_answer")
    builder.add_conditional_edges("collect_answer", _route_after_answer)
    builder.add_edge("synthesize", END)

    return builder.compile(checkpointer=MemorySaver())
