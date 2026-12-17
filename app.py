"""Chainlit Web UI entry point for the Student Helper Agent."""

from typing import Any

import chainlit as cl
from dotenv import load_dotenv

from agents.tutor import create_planner_agent, create_student_agent, get_active_model
from main import _extract_text, ensure_api_key
from schemas.models import AgentRunConfig, StudyPlan


def format_study_plan(plan: StudyPlan) -> str:
    """Format a validated StudyPlan as readable Markdown."""
    topics_md = "\n".join(f"{idx}. {topic}" for idx, topic in enumerate(plan.topics, start=1))
    return (
        f"### Study Plan\n"
        f"{topics_md}\n\n"
        f"- **Hours per topic:** {plan.hours_per_topic} hours\n"
        f"- **Total hours:** {plan.total_hours} hours\n"
        f"- **Tip:** {plan.tip}"
    )


def process_chat_message(
    raw_text: str,
    student_agent: Any,
    planner_agent: Any,
    thread_id: str,
) -> str:
    """Route a user message to planner_agent ('plan:') or student_agent and return final text."""
    text = raw_text.strip()
    if not text:
        return ""

    if text.lower().startswith("plan:"):
        plan_prompt = text[5:].strip()
        if not plan_prompt:
            return "Please provide a topic after `plan:` (e.g. `plan: LangChain basics`)."
        plan_res = planner_agent.invoke({"messages": [{"role": "user", "content": plan_prompt}]})
        plan: StudyPlan = plan_res["structured_response"]
        return format_study_plan(plan)

    config: AgentRunConfig = {"configurable": {"thread_id": thread_id}}
    final_reply = ""
    for chunk in student_agent.stream(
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
            if not getattr(last_msg, "tool_calls", None) and getattr(last_msg, "content", None) and node_name == "model":
                final_reply = _extract_text(last_msg.content)

    return final_reply


@cl.set_starters
async def set_starters() -> list[cl.Starter]:
    """Provide quick-start prompt buttons on the Chainlit welcome screen."""
    return [
        cl.Starter(
            label="Course Schedule",
            message="When is the LangChain class?",
        ),
        cl.Starter(
            label="AI Glossary",
            message="What is an agent?",
        ),
        cl.Starter(
            label="Practice Quiz",
            message="Quiz me on agent!",
        ),
        cl.Starter(
            label="Generate Study Plan",
            message="plan: LangChain basics, 4 topics, 1 hour per topic",
        ),
    ]


@cl.on_chat_start
async def on_chat_start() -> None:
    """Initialize agents and isolated thread_id for each Chainlit session."""
    load_dotenv()
    model_name = get_active_model()
    ensure_api_key(model_name)

    cl.user_session.set("student_agent", create_student_agent(model=model_name))
    cl.user_session.set("planner_agent", create_planner_agent(model=model_name))
    cl.user_session.set("thread_id", cl.user_session.get("id") or "student-1")


@cl.on_message
async def on_message(message: cl.Message) -> None:
    """Handle incoming user messages and reply with the final Teacher response."""
    student_agent = cl.user_session.get("student_agent")
    planner_agent = cl.user_session.get("planner_agent")
    thread_id = cl.user_session.get("thread_id") or "student-1"

    reply = await cl.make_async(process_chat_message)(
        message.content,
        student_agent,
        planner_agent,
        thread_id,
    )
    if reply:
        await cl.Message(content=reply).send()
