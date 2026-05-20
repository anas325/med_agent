import os
from functools import lru_cache

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.types import interrupt

from .prompts import QUESTION_SYSTEM_PROMPT, SYNTHESIS_SYSTEM_PROMPT
from .state import DiagnosticState


@lru_cache(maxsize=1)
def _get_llm() -> BaseChatModel:
    provider = os.getenv("INFERENCE_PROVIDER", "ollama")

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.2"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        )

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6"),
        )

    raise ValueError(f"Unknown INFERENCE_PROVIDER '{provider}'. Choose 'ollama' or 'anthropic'.")


def generate_question_node(state: DiagnosticState) -> dict:
    """Generate the next contextual question and store it in state."""
    llm = _get_llm()
    question_number = state["question_count"] + 1

    messages = [SystemMessage(content=QUESTION_SYSTEM_PROMPT)]
    for qa in state["qa_pairs"]:
        messages.extend([
            AIMessage(content=qa["question"]),
            HumanMessage(content=qa["answer"]),
        ])
    messages.append(HumanMessage(content=f"Generate question {question_number} of 5."))

    response = llm.invoke(messages)
    return {"current_question": response.content.strip()}


def collect_answer_node(state: DiagnosticState) -> dict:
    """Interrupt to collect the patient's answer, then record the Q&A pair."""
    question = state["current_question"]
    user_answer = interrupt(question)

    return {
        "qa_pairs": state["qa_pairs"] + [{"question": question, "answer": user_answer}],
        "question_count": state["question_count"] + 1,
        "current_question": None,
        "messages": [AIMessage(content=question), HumanMessage(content=user_answer)],
    }


def synthesize_node(state: DiagnosticState) -> dict:
    """Generate a structured preliminary clinical synthesis from all Q&A pairs."""
    llm = _get_llm()

    transcript = "\n\n".join(
        f"Q{i + 1}: {qa['question']}\nA: {qa['answer']}"
        for i, qa in enumerate(state["qa_pairs"])
    )

    messages = [
        SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
        HumanMessage(content=f"Diagnostic interview:\n\n{transcript}"),
    ]

    response = llm.invoke(messages)
    return {"synthesis": response.content.strip()}
