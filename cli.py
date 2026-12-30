"""Terminal chat. Run with:  python cli.py"""
from assistant import memory
from assistant.agent import run_agent
from assistant.research import research

print("Smart Assistant. Type 'exit' to quit, '/research TOPIC' for a report.")
while True:
    try:
        question = input("\nYou: ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if question.lower() in ("exit", "quit"):
        break
    if not question:
        continue
    try:
        if question.startswith("/research "):
            answer = research(question.removeprefix("/research "))
        else:
            answer, _ = run_agent(question, memory.history(),
                                  on_tool=lambda n, a, r: print(f"  [tool] {n} {a}"))
        print("\nAssistant:", answer)
        memory.add_message("user", question)
        memory.add_message("assistant", answer)
    except RuntimeError as error:
        print(error)
