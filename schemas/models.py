"""Pydantic and TypedDict schemas for state, structured output, and runtime config."""

from typing import NotRequired, TypedDict

from langchain.agents import AgentState
from pydantic import BaseModel, Field


class StudentAgentState(AgentState):
    """Extends LangChain v1 AgentState with optional student metadata."""

    student_name: NotRequired[str | None]
    enrolled_courses: NotRequired[list[str]]


class StudyPlan(BaseModel):
    """Validated structured output schema for the Study Planner agent."""

    topics: list[str] = Field(
        min_length=1,
        description="Ordered list of study topics from basics to advanced",
    )
    hours_per_topic: float = Field(
        gt=0,
        description="Allocated study hours per topic",
    )
    total_hours: float = Field(
        gt=0,
        description="Total calculated study hours across all topics",
    )
    tip: str = Field(
        min_length=1,
        description="One practical, motivating study tip for the student",
    )


class ConfigurableDict(TypedDict):
    """Thread configuration passed to LangGraph checkpointers."""

    thread_id: str


class AgentRunConfig(TypedDict):
    """Runtime config wrapper for agent.invoke() and agent.stream()."""

    configurable: ConfigurableDict
