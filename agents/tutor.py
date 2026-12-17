"""Agent factories for the conversational Student Helper and Study Planner."""

import os
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langgraph.checkpoint.memory import InMemorySaver

from schemas.models import StudentAgentState, StudyPlan
from tools.student_tools import course_schedule, define_term, quiz_question, study_hours

SYSTEM_PROMPT = (
    "You are a friendly Agentic AI teacher.\n"
    "Use the tools for class timings, AI term definitions, study hour math, and quiz questions.\n"
    "Keep answers short, encouraging, and simple for beginners."
)

PLANNER_SYSTEM_PROMPT = "You create concise, realistic study plans for AI beginners."


def get_active_model() -> str:
    """Return the active model string, defaulting to Gemini 2.5 Flash."""
    return os.getenv("AGENT_MODEL", "google_genai:gemini-2.5-flash")


def get_summary_model() -> str:
    """Return the summarization model string, defaulting to the active model."""
    return os.getenv("SUMMARY_MODEL", get_active_model())


def create_student_agent(
    model: Any | None = None,
    summary_model: Any | None = None,
) -> Any:
    """Build the conversational Student Helper Agent with memory and summarization."""
    resolved_model = model if model is not None else get_active_model()
    resolved_summary = summary_model if summary_model is not None else get_summary_model()

    return create_agent(
        model=resolved_model,
        tools=[course_schedule, define_term, study_hours, quiz_question],
        system_prompt=SYSTEM_PROMPT,
        state_schema=StudentAgentState,
        middleware=[
            SummarizationMiddleware(
                model=resolved_summary,
                trigger=("messages", 20),
                keep=("messages", 6),
            )
        ],
        checkpointer=InMemorySaver(),
    )


def create_planner_agent(model: Any | None = None) -> Any:
    """Build the structured-output Study Planner Agent."""
    resolved_model = model if model is not None else get_active_model()
    return create_agent(
        model=resolved_model,
        tools=[study_hours],
        system_prompt=PLANNER_SYSTEM_PROMPT,
        response_format=StudyPlan,
    )
