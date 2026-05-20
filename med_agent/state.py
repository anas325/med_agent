from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    qa_pairs: list[dict]         # [{"question": str, "answer": str}]
    question_count: int
    current_question: str | None
    synthesis: str | None
    interim_care: str | None
    physician_notes: str | None
    physician_approved: bool
    report_html: str | None
    next_step: str | None        # set by supervisor each turn
