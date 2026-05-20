from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class DiagnosticState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    qa_pairs: list[dict]       # [{"question": str, "answer": str}]
    question_count: int
    current_question: str | None
    synthesis: str | None
