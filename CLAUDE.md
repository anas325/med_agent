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

## Architecture

### Diagnostic agent (`med_agent/`)

```
START → generate_question → collect_answer ──(count < 5)──→ generate_question
                                           └─(count == 5)──→ synthesize → END
```

**State** (`DiagnosticState` in `state.py`): `messages` (LangChain reducer), `qa_pairs` (list of `{question, answer}`), `question_count`, `current_question`, `synthesis`.

**Nodes** (`nodes.py`):
- `generate_question` — calls the LLM with full Q&A history to produce the next contextual question; stores it in `state["current_question"]`
- `collect_answer` — calls `interrupt(current_question)`; on resume stores the Q&A pair and increments `question_count`
- `synthesize` — builds a structured clinical synthesis from all 5 pairs

**Why two separate nodes for question + answer?** If `interrupt()` and the LLM call lived in the same node, the LLM would re-execute on resume (LangGraph re-enters the node from the top), producing a different question than was shown to the user. Splitting them makes the LLM call run once, then the interrupt node is idempotent.

**Human-in-the-loop:** `interrupt()` / `Command(resume=...)` pattern (langgraph ≥ 0.2). Graph compiled with `MemorySaver`. `main.py` polls `graph.get_state(config).tasks[*].interrupts` after each `invoke` call.

**LLM:** `ChatAnthropic`, defaults to `claude-sonnet-4-6`, overridable via `ANTHROPIC_MODEL` env var. Requires `ANTHROPIC_API_KEY` in the environment.
