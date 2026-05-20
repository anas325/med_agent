import asyncio
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.types import interrupt

from .prompts import (
    INTERIM_CARE_SYSTEM_PROMPT,
    QUESTION_SYSTEM_PROMPT,
    SUPERVISOR_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
)
from .state import AgentState


@lru_cache(maxsize=1)
def _get_llm() -> BaseChatModel:
    provider = os.getenv("INFERENCE_PROVIDER", "ollama")

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.1:8b"),
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        )

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6"),
        )

    raise ValueError(f"Unknown INFERENCE_PROVIDER '{provider}'. Choose 'ollama' or 'anthropic'.")


# ---------------------------------------------------------------------------
# Supervisor
# ---------------------------------------------------------------------------

def supervisor_node(state: AgentState) -> dict:
    """LLM-based supervisor: examines workflow state and decides the next agent."""
    llm = _get_llm()

    state_summary = (
        f"synthesis present: {bool(state.get('synthesis'))}\n"
        f"interim_care present: {bool(state.get('interim_care'))}\n"
        f"physician_notes present: {bool(state.get('physician_notes'))}\n"
        f"physician_approved: {state.get('physician_approved', False)}\n"
        f"report_html present: {bool(state.get('report_html'))}"
    )

    messages = [
        SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT),
        HumanMessage(content=f"Current workflow state:\n{state_summary}"),
    ]

    response = llm.invoke(messages)
    raw = response.content.strip()

    # Parse JSON response; fall back to deterministic logic on parse error.
    try:
        decision = json.loads(raw)
        next_agent = decision["next_agent"]
        reasoning = decision.get("reasoning", "")
    except Exception:
        next_agent, reasoning = _deterministic_route(state)

    print(f"\n[Supervisor] → {next_agent}  ({reasoning})")
    return {"next_step": next_agent}


def _deterministic_route(state: AgentState) -> tuple[str, str]:
    if not state.get("synthesis") or not state.get("interim_care"):
        return "diagnostic_agent", "Diagnostic phase not complete"
    if not state.get("physician_notes"):
        return "physician_review", "Awaiting physician review"
    if not state.get("report_html"):
        return "report_agent", "Generating final report"
    return "end", "Workflow complete"


# ---------------------------------------------------------------------------
# Diagnostic agent nodes
# ---------------------------------------------------------------------------

def generate_question_node(state: AgentState) -> dict:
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


def collect_answer_node(state: AgentState) -> dict:
    """Interrupt to collect the patient's answer, then record the Q&A pair."""
    question = state["current_question"]
    user_answer = interrupt(question)

    return {
        "qa_pairs": state["qa_pairs"] + [{"question": question, "answer": user_answer}],
        "question_count": state["question_count"] + 1,
        "current_question": None,
        "messages": [AIMessage(content=question), HumanMessage(content=user_answer)],
    }


def synthesize_node(state: AgentState) -> dict:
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


def recommend_care_node(state: AgentState) -> dict:
    """Generate safe interim care recommendations based on the clinical synthesis."""
    llm = _get_llm()

    messages = [
        SystemMessage(content=INTERIM_CARE_SYSTEM_PROMPT),
        HumanMessage(content=f"Clinical synthesis:\n\n{state['synthesis']}"),
    ]

    response = llm.invoke(messages)
    return {"interim_care": response.content.strip()}


# ---------------------------------------------------------------------------
# Physician review (human-in-the-loop)
# ---------------------------------------------------------------------------

def physician_review_node(state: AgentState) -> dict:
    """Interrupt for a physician to review the synthesis and interim care plan."""
    prompt = (
        "\n" + "─" * 56 + "\n"
        "  CLINICAL SYNTHESIS (for physician review)\n"
        + "─" * 56 + "\n\n"
        + (state["synthesis"] or "")
        + "\n\n"
        + "─" * 56 + "\n"
        "  INTERIM CARE RECOMMENDATIONS\n"
        + "─" * 56 + "\n\n"
        + (state["interim_care"] or "")
        + "\n\n"
        "Type APPROVED to validate, or enter your clinical notes / corrections:"
    )

    physician_input: str = interrupt(prompt)

    approved = physician_input.strip().upper() == "APPROVED"
    notes = "Approved without modifications." if approved else physician_input.strip()

    return {
        "physician_notes": notes,
        "physician_approved": approved,
    }


# ---------------------------------------------------------------------------
# Report agent — calls the custom MCP server
# ---------------------------------------------------------------------------

_MCP_SERVER_PATH = Path(__file__).parent.parent / "mcp_server" / "report_server.py"


async def _call_report_mcp(state: AgentState) -> str:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(_MCP_SERVER_PATH)],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "generate_html_report",
                arguments={
                    "synthesis": state["synthesis"] or "",
                    "qa_pairs_json": json.dumps(state["qa_pairs"]),
                    "interim_care": state["interim_care"] or "",
                    "physician_notes": state["physician_notes"] or "",
                    "physician_approved": state["physician_approved"],
                },
            )
            return result.content[0].text


def report_agent_node(state: AgentState) -> dict:
    """Call the MCP report server to generate the final HTML report."""
    print("\n[Report Agent] Generating HTML report via MCP server...")
    html = asyncio.run(_call_report_mcp(state))
    return {"report_html": html}
