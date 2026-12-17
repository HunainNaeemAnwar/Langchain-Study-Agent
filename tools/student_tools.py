"""Typed deterministic @tool functions for the Student Helper Agent."""

from langchain.tools import tool

from data.store import GLOSSARY, QUIZ_BANK, SCHEDULE


@tool
def course_schedule(course: str) -> str:
    """Get the class timing for a course, e.g. 'python' or 'langchain'."""
    key = course.strip().lower()
    if not key:
        return "Course not found"
    return SCHEDULE.get(key, "Course not found")


@tool
def define_term(term: str) -> str:
    """Explain an AI term in one simple line."""
    key = term.strip().lower()
    if not key:
        return "Not in glossary"
    return GLOSSARY.get(key, "Not in glossary")


@tool
def study_hours(topics: int, hours_per_topic: float) -> str:
    """Estimate total study hours for a study plan."""
    if topics <= 0 or hours_per_topic <= 0:
        return "Invalid input: topics and hours_per_topic must be greater than 0."
    total = round(topics * hours_per_topic, 2)
    return f"{total} hours in total"


@tool
def quiz_question(topic: str, difficulty: str = "beginner") -> str:
    """Return a short practice quiz question on an AI topic (e.g. 'agent', 'langchain', 'memory')."""
    clean_topic = topic.strip()
    diff_label = difficulty.strip().upper() or "BEGINNER"
    q = QUIZ_BANK.get(
        clean_topic.lower(),
        f"No preset quiz for '{clean_topic}'. Ask the student to explain '{clean_topic}' in their own words.",
    )
    return f"[{diff_label}] {q}"
