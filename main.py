import uuid

from dotenv import load_dotenv
from langgraph.types import Command

load_dotenv()

from med_agent import build_graph  # noqa: E402 — must come after load_dotenv


def run() -> None:
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    print("=" * 52)
    print("       Clinical Diagnostic Interview")
    print("=" * 52)
    print("I will ask you 5 questions about your condition.")
    print("Please answer each as clearly as possible.\n")

    graph.invoke(
        {
            "messages": [],
            "qa_pairs": [],
            "question_count": 0,
            "current_question": None,
            "synthesis": None,
        },
        config,
    )

    while True:
        snapshot = graph.get_state(config)

        if not snapshot.next:
            print("\n" + "=" * 52)
            print("     Preliminary Clinical Synthesis")
            print("=" * 52 + "\n")
            print(snapshot.values["synthesis"])
            break

        interrupts = [i for task in snapshot.tasks for i in task.interrupts]
        if not interrupts:
            break

        question = interrupts[0].value
        q_num = snapshot.values["question_count"] + 1

        print(f"\n[Question {q_num}/5]")
        print(question)

        answer = input("\nYour answer: ").strip()
        while not answer:
            answer = input("Please enter an answer to continue: ").strip()

        graph.invoke(Command(resume=answer), config)


if __name__ == "__main__":
    run()
