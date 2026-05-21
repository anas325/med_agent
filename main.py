import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

load_dotenv()

from med_agent import build_graph  # noqa: E402


def _save_report(html: str) -> Path:
    out_dir = Path("reports")
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"report_{uuid.uuid4().hex[:8]}.html"
    path.write_text(html, encoding="utf-8")
    return path


def run() -> None:
    graph = build_graph(MemorySaver())
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    print("=" * 56)
    print("        Clinical Triage — Multi-Agent System")
    print("=" * 56)
    print("I will ask you 5 questions about your condition.")
    print("Please answer each as clearly as possible.\n")

    graph.invoke(
        {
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
        },
        config,
    )

    while True:
        snapshot = graph.get_state(config)

        if not snapshot.next:
            html = snapshot.values.get("report_html", "")
            if html:
                report_path = _save_report(html)
                print("\n" + "=" * 56)
                print("  Final report saved to:", report_path.resolve())
                print("=" * 56)
                if os.name == "nt":
                    os.startfile(str(report_path.resolve()))
            break

        interrupts = [i for task in snapshot.tasks for i in task.interrupts]
        if not interrupts:
            graph.invoke(None, config)
            continue

        interrupted_node = snapshot.tasks[0].name
        interrupt_value = interrupts[0].value

        if interrupted_node == "collect_answer":
            q_num = snapshot.values["question_count"] + 1
            print(f"\n[Question {q_num}/5]")
            print(interrupt_value)
            answer = input("\nYour answer: ").strip()
            while not answer:
                answer = input("Please enter an answer to continue: ").strip()
            graph.invoke(Command(resume=answer), config)

        elif interrupted_node == "physician_review":
            print("\n" + "=" * 56)
            print("  PHYSICIAN REVIEW")
            print("=" * 56)
            print(interrupt_value)
            review = input("\nPhysician input: ").strip()
            while not review:
                review = input("Please provide your review to continue: ").strip()
            graph.invoke(Command(resume=review), config)

        else:
            # Unexpected interrupt — resume with empty string to avoid deadlock
            graph.invoke(Command(resume=""), config)


if __name__ == "__main__":
    run()
