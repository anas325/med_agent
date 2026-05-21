from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    qa_pairs: list[dict]
    question_count: int
    current_question: str | None
    synthesis: str | None
    interim_care: str | None
    physician_notes: str | None
    physician_approved: bool
    report_html: str | None
    next_step: str | None


DEFAULT_STATE: AgentState = {
    "messages": [],
    "qa_pairs": [],
    "question_count": 0,
    "current_question": None,
    "synthesis": None,
    "interim_care": None,
    "physician_notes": None,
    "physician_approved": False,
    "report_html": None,
    "next_step": None,
}
