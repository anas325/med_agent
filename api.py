import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

load_dotenv()
from med_agent import build_graph  # noqa: E402

_graph = build_graph(checkpointer=MemorySaver())
app = FastAPI(title="Medical Triage Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_INITIAL_STATE = {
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


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class SessionResponse(BaseModel):
    thread_id: str


class StartConsultationRequest(BaseModel):
    thread_id: str


class ResumeConsultationRequest(BaseModel):
    thread_id: str
    answer: str = Field(..., min_length=1)


class ConsultationStatusResponse(BaseModel):
    thread_id: str
    status: str
    interrupted_node: Optional[str] = None
    prompt: Optional[str] = None
    question_count: Optional[int] = None
    report_saved_to: Optional[str] = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _save_report(html: str) -> Path:
    out_dir = Path("reports")
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"report_{uuid.uuid4().hex[:8]}.html"
    path.write_text(html, encoding="utf-8")
    return path


def _advance_until_interrupt(config: dict) -> None:
    """Loop graph.invoke(None) until the graph is at an interrupt or is done."""
    while True:
        snapshot = _graph.get_state(config)
        if not snapshot.next:
            return
        interrupts = [i for task in snapshot.tasks for i in task.interrupts]
        if interrupts:
            return
        _graph.invoke(None, config)


def _build_status_response(
    thread_id: str,
    config: dict,
    report_saved_to: Optional[str] = None,
) -> dict:
    snapshot = _graph.get_state(config)

    if not snapshot.values:
        return {
            "thread_id": thread_id,
            "status": "not_started",
            "interrupted_node": None,
            "prompt": None,
            "question_count": None,
            "report_saved_to": None,
        }

    if not snapshot.next:
        return {
            "thread_id": thread_id,
            "status": "complete",
            "interrupted_node": None,
            "prompt": None,
            "question_count": None,
            "report_saved_to": report_saved_to,
        }

    interrupts = [i for task in snapshot.tasks for i in task.interrupts]
    interrupted_node = snapshot.tasks[0].name
    prompt = interrupts[0].value if interrupts else None

    if interrupted_node == "collect_answer":
        status = "awaiting_patient_answer"
        q_count = snapshot.values.get("question_count", 0) + 1
    else:
        status = "awaiting_physician_review"
        q_count = None

    return {
        "thread_id": thread_id,
        "status": status,
        "interrupted_node": interrupted_node,
        "prompt": prompt,
        "question_count": q_count,
        "report_saved_to": None,
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/sessions/start", response_model=SessionResponse, status_code=201)
async def start_session() -> SessionResponse:
    return SessionResponse(thread_id=str(uuid.uuid4()))


@app.post("/consultation/start", response_model=ConsultationStatusResponse)
async def start_consultation(body: StartConsultationRequest) -> ConsultationStatusResponse:
    config = {"configurable": {"thread_id": body.thread_id}}

    snapshot = _graph.get_state(config)
    if snapshot.values:
        raise HTTPException(
            status_code=409,
            detail=f"Consultation for thread '{body.thread_id}' has already started.",
        )

    def _run_start() -> None:
        _graph.invoke(_INITIAL_STATE, config)
        _advance_until_interrupt(config)

    await run_in_threadpool(_run_start)
    return ConsultationStatusResponse(**_build_status_response(body.thread_id, config))


@app.post("/consultation/resume", response_model=ConsultationStatusResponse)
async def resume_consultation(body: ResumeConsultationRequest) -> ConsultationStatusResponse:
    config = {"configurable": {"thread_id": body.thread_id}}

    snapshot = _graph.get_state(config)
    if not snapshot.values:
        raise HTTPException(status_code=404, detail=f"Thread '{body.thread_id}' not found.")
    if not snapshot.next:
        raise HTTPException(
            status_code=409,
            detail=f"Consultation '{body.thread_id}' is already complete.",
        )
    interrupts = [i for task in snapshot.tasks for i in task.interrupts]
    if not interrupts:
        raise HTTPException(
            status_code=409,
            detail=f"Consultation '{body.thread_id}' is not currently awaiting input.",
        )

    report_saved_to: Optional[str] = None

    def _run_resume() -> None:
        nonlocal report_saved_to
        _graph.invoke(Command(resume=body.answer), config)
        _advance_until_interrupt(config)
        final = _graph.get_state(config)
        if not final.next:
            html = final.values.get("report_html", "")
            if html:
                path = _save_report(html)
                report_saved_to = str(path.resolve())

    await run_in_threadpool(_run_resume)
    return ConsultationStatusResponse(
        **_build_status_response(body.thread_id, config, report_saved_to=report_saved_to)
    )


@app.get("/consultation/{thread_id}", response_model=ConsultationStatusResponse)
async def get_consultation_status(thread_id: str) -> ConsultationStatusResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = _graph.get_state(config)

    if not snapshot.values:
        raise HTTPException(status_code=404, detail=f"Thread '{thread_id}' not found.")

    return ConsultationStatusResponse(**_build_status_response(thread_id, config))


@app.get("/consultation/{thread_id}/report")
async def get_report(thread_id: str) -> HTMLResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = _graph.get_state(config)

    if not snapshot.values:
        raise HTTPException(status_code=404, detail=f"Thread '{thread_id}' not found.")
    if snapshot.next:
        raise HTTPException(
            status_code=409,
            detail=f"Consultation '{thread_id}' is not yet complete.",
        )

    html = snapshot.values.get("report_html", "")
    if not html:
        raise HTTPException(status_code=404, detail=f"No report found for thread '{thread_id}'.")

    return HTMLResponse(content=html, status_code=200)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="localhost", port=8001, reload=False)
