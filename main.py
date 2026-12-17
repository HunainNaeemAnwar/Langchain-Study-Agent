"""Entry point and streaming runner for the Student Helper Agent."""

import argparse
import os
from typing import Any

from dotenv import load_dotenv

from agents.tutor import create_planner_agent, create_student_agent, get_active_model
from schemas.models import AgentRunConfig, StudyPlan


def ensure_api_key(model_name: str) -> None:
    """Validate required API key for the selected provider without exposing secrets."""
    if model_name.startswith("google_genai:"):
        gemini_key = os.getenv("GEMINI_API_KEY")
        google_key = os.getenv("GOOGLE_API_KEY")
        if not google_key and gemini_key:
            # Mirror GEMINI_API_KEY so google_genai client finds it consistently.
            os.environ["GOOGLE_API_KEY"] = gemini_key
        elif not google_key and not gemini_key:
            raise RuntimeError(
                "Missing GEMINI_API_KEY (or GOOGLE_API_KEY) in environment/.env for google_genai."
            )


def _extract_text(content: Any) -> str:
    """Normalize string or content-block list returned by chat models."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        ]
        return "".join(parts).strip()
    return str(content)


def ask_stream(agent: Any, text: str, thread_id: str = "student-1") -> str:
    """Stream agent step updates and return the final teacher response."""
    config: AgentRunConfig = {"configurable": {"thread_id": thread_id}}
    print(f"\nStudent: {text}")
    final_reply = ""

    for chunk in agent.stream(
        {"messages": [{"role": "user", "content": text}]},
        config=config,
        stream_mode="updates",
    ):
        for node_name, update in chunk.items():
            if not isinstance(update, dict):
                continue
            messages = update.get("messages")
            if not messages:
                continue
            last_msg = messages[-1]
            if getattr(last_msg, "tool_calls", None):
                called = [tc["name"] for tc in last_msg.tool_calls]
                print(f"  [Tool Call -> {node_name}]: {called}")
            elif getattr(last_msg, "content", None) and node_name == "model":
                final_reply = _extract_text(last_msg.content)
                print(f"Teacher: {final_reply}")

    return final_reply


def run_chat_loop(
    student_agent: Any,
    planner_agent: Any,
    thread_id: str = "student-1",
) -> None:
    """Run an interactive terminal chat loop for the Student Helper Agent."""
    print(f"Student Helper Chat (thread_id={thread_id})")
    print("Type a message, 'plan: <topic>' for a StudyPlan, or 'exit'/'quit' to stop.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        if user_input.lower().startswith("plan:"):
            plan_prompt = user_input[5:].strip()
            if not plan_prompt:
                print("Please provide a topic after 'plan:' (e.g. plan: LangChain basics).")
                continue
            plan_res = planner_agent.invoke(
                {"messages": [{"role": "user", "content": plan_prompt}]}
            )
            plan: StudyPlan = plan_res["structured_response"]
            print("\nStructured Plan:", plan.model_dump_json(indent=2))
            continue

        ask_stream(student_agent, user_input, thread_id=thread_id)


def run_demo(student_agent: Any, planner_agent: Any) -> None:
    """Run the V1 verification demo (TC-01..TC-05 + TC-07)."""
    ask_stream(student_agent, "Hi, I'm Ali. When is the LangChain class?")
    ask_stream(student_agent, "What is an agent?")
    ask_stream(student_agent, "I have 5 topics, 1.5 hours each. Total time?")
    ask_stream(student_agent, "Quiz me on agent!")
    ask_stream(student_agent, "What's my name?")

    plan_res = planner_agent.invoke(
        {"messages": [{"role": "user", "content": "Plan LangChain basics (4 topics), 1 hour per topic"}]}
    )
    plan: StudyPlan = plan_res["structured_response"]
    print("\nStructured Plan:", plan.model_dump_json(indent=2))


def main() -> None:
    """Parse CLI args and run either interactive chat or the V1 demo."""
    parser = argparse.ArgumentParser(description="Student Helper Agent CLI")
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Start an interactive terminal chat session.",
    )
    parser.add_argument(
        "--thread-id",
        default="student-1",
        help="Conversation thread ID for InMemorySaver (default: student-1).",
    )
    args = parser.parse_args()

    load_dotenv()
    model_name = get_active_model()
    ensure_api_key(model_name)

    student_agent = create_student_agent(model=model_name)
    planner_agent = create_planner_agent(model=model_name)

    if args.chat:
        run_chat_loop(student_agent, planner_agent, thread_id=args.thread_id)
    else:
        run_demo(student_agent, planner_agent)


if __name__ == "__main__":
    main()
