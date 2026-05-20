# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Purpose

A multi-agent clinical triage workflow built with **LangGraph**. The system:
1. Collects patient information via a 5-question diagnostic interview
2. Synthesizes findings and recommends safe interim care
3. Routes to a physician for human-in-the-loop validation
4. Generates a structured HTML report via a custom MCP server

## Environment

- Python 3.12, managed via `.python-version`
- Virtual environment at `.venv/` (activate with `.venv\Scripts\activate.ps1` on Windows)
- Package manager: `uv` (pyproject.toml-based)
- LLM provider: `ollama` (default) or `anthropic`, controlled by `INFERENCE_PROVIDER` env var

## Common Commands

```powershell
# Install dependencies
uv sync

# Run the application
uv run python main.py

# Run the MCP report server standalone (for testing)
uv run python mcp_server/report_server.py

# Run tests
uv run pytest
uv run pytest tests/test_graph.py -v
```

## Environment Variables

| Variable            | Default              | Purpose                                      |
|---------------------|----------------------|----------------------------------------------|
| `INFERENCE_PROVIDER`| `ollama`             | LLM backend: `ollama` or `anthropic`         |
| `OLLAMA_MODEL`      | `llama3.2`           | Model name when using Ollama                 |
| `OLLAMA_BASE_URL`   | `http://localhost:11434` | Ollama server URL                        |
| `ANTHROPIC_MODEL`   | `claude-sonnet-4-6`  | Model name when using Anthropic              |
| `ANTHROPIC_API_KEY` | —                    | Required when `INFERENCE_PROVIDER=anthropic` |

## Architecture

### Full workflow

```
START
  │
  ▼
Supervisor ──────────────────────────────────────────────────────────┐
  │                                                                   │
  ▼ (stage: diagnostic)                                              │
generate_question → collect_answer ──(count < 5)──→ generate_question│
                                   └─(count == 5)──→ synthesize       │
                                                         │            │
                                                         ▼            │
                                                   recommend_care     │
                                                         │            │
                                                         └────────────┤
  ┌──────────────────────────────────────────────────────┘            │
  ▼ (stage: physician_review)                                         │
physician_review (interrupt)                                          │
  │                                                                   │
  └────────────────────────────────────────────────────────────────► │
  ▼ (stage: report)                                                   │
report_agent (calls MCP server)                                       │
  │                                                                   │
  └────────────────────────────────────────────────────────────────► │
  ▼ (stage: end)                                                      │
END                                                                   │
```

### State (`AgentState` in `state.py`)

| Field              | Type            | Description                                      |
|--------------------|-----------------|--------------------------------------------------|
| `messages`         | `list[BaseMessage]` | Full message history (LangChain add_messages reducer) |
| `qa_pairs`         | `list[dict]`    | `[{question, answer}]` from the interview        |
| `question_count`   | `int`           | Number of Q&A rounds completed (max 5)           |
| `current_question` | `str \| None`   | Question generated, waiting for patient answer   |
| `synthesis`        | `str \| None`   | Structured clinical synthesis                    |
| `interim_care`     | `str \| None`   | Safe interim care recommendations                |
| `physician_notes`  | `str \| None`   | Physician review notes or approval text          |
| `physician_approved` | `bool`        | True if physician typed APPROVED                 |
| `report_html`      | `str \| None`   | Final HTML report content                        |
| `next_step`        | `str \| None`   | Routing decision set by supervisor each turn     |

### Nodes (`nodes.py`)

**Supervisor**
- `supervisor_node` — LLM call with a structured JSON prompt that examines state fields and decides `next_step`. Falls back to deterministic routing if LLM response cannot be parsed. Prints its decision to stdout.

**Diagnostic agent nodes**
- `generate_question` — calls the LLM with full Q&A history; stores next question in `current_question`
- `collect_answer` — calls `interrupt(current_question)`; on resume stores the Q&A pair and increments `question_count`
- `synthesize` — builds a structured clinical synthesis from all 5 pairs
- `recommend_care` — generates safe, non-prescriptive interim care measures (rest, hydrate, see a doctor, etc.)

**Why two separate nodes for question + answer?** If `interrupt()` and the LLM call lived in the same node, the LLM would re-execute on resume (LangGraph re-enters the node from the top), producing a different question than was shown. Splitting ensures the LLM call runs once, then the interrupt node is idempotent.

**Physician review**
- `physician_review_node` — `interrupt()` showing synthesis + interim care to the physician. Typing `APPROVED` sets `physician_approved = True`; any other input is stored as `physician_notes`.

**Report agent**
- `report_agent_node` — opens `mcp_server/report_server.py` as a subprocess via MCP stdio transport, calls the `generate_html_report` tool, stores returned HTML in `report_html`.

### MCP Report Server (`mcp_server/report_server.py`)

A standalone **FastMCP** server exposing one tool:

```
generate_html_report(synthesis, qa_pairs_json, interim_care, physician_notes, physician_approved)
  → str  (full HTML document)
```

The server is launched as a subprocess by `report_agent_node` using `mcp.client.stdio.stdio_client`. It can also be run standalone for testing.

The generated report includes: Q&A interview table, clinical synthesis, interim care list, physician review section, and an urgency badge (Routine / Urgent / Emergency) derived from the synthesis text.

### Human-in-the-loop

Two interrupt points use the `interrupt()` / `Command(resume=...)` pattern (langgraph ≥ 0.2):
- `collect_answer` — patient answers; `main.py` detects this via `snapshot.tasks[0].name == "collect_answer"`
- `physician_review` — physician input; detected via `snapshot.tasks[0].name == "physician_review"`

Graph is compiled with `MemorySaver`. `main.py` polls `graph.get_state(config).tasks[*].interrupts` after each `invoke` call and routes accordingly.

### Output

Final HTML report is saved to `reports/report_<8-char-id>.html` and auto-opened in the default browser on Windows.
