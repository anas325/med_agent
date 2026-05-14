# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

A multi-agent clinical triage workflow built with **LangGraph**. The system:
1. Collects patient information
2. Produces a preliminary clinical summary
3. Integrates human-in-the-loop validation by a treating physician
4. Generates a structured final report

## Environment

- Python 3.12, managed via `.python-version`
- Virtual environment at `.venv/` (activate with `.venv\Scripts\activate.ps1` on Windows)
- Package manager: `uv` (pyproject.toml-based, no lock file yet)

## Common Commands

```powershell
# Install dependencies
uv add langgraph langchain-anthropic

# Run the application
uv run python main.py

# Run a specific test file
uv run pytest tests/test_graph.py -v

# Run all tests
uv run pytest
```

## Intended Architecture

The app should be structured as a LangGraph `StateGraph` with the following nodes and flow:

```
intake_agent → summary_agent → [human_review interrupt] → report_agent
```

**State** (`AgentState`): a `TypedDict` holding patient data, clinical summary, physician feedback, and final report.

**Nodes:**
- `intake_agent` — collects and validates patient information (symptoms, history, vitals)
- `summary_agent` — produces a preliminary clinical summary from the intake data
- `human_review` — `interrupt()` checkpoint where the treating physician reviews and annotates the summary
- `report_agent` — generates a structured final report incorporating physician feedback

**Human-in-the-loop:** use LangGraph's `interrupt()` / `Command(resume=...)` pattern (not the deprecated `interrupt_before`). The graph must be compiled with a `MemorySaver` checkpointer to support interrupts.

**Entry point:** `main.py` → builds and runs the graph, handles the interrupt/resume loop for physician input.
