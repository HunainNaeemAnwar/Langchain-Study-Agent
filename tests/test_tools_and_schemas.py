import pytest
from pydantic import ValidationError

from schemas.models import AgentRunConfig, StudentAgentState, StudyPlan
from tools.student_tools import course_schedule, define_term, quiz_question, study_hours


class TestCourseSchedule:
    def test_valid_lowercase(self) -> None:
        assert course_schedule.invoke({"course": "langchain"}) == "Sat, 3-6 PM"

    def test_case_insensitive_and_whitespace(self) -> None:
        assert course_schedule.invoke({"course": "  LangChain  "}) == "Sat, 3-6 PM"
        assert course_schedule.invoke({"course": "PYTHON"}) == "Mon & Wed, 7-9 PM"

    def test_unknown_and_empty_course(self) -> None:
        assert course_schedule.invoke({"course": "rust"}) == "Course not found"
        assert course_schedule.invoke({"course": ""}) == "Course not found"
        assert course_schedule.invoke({"course": "   "}) == "Course not found"


class TestDefineTerm:
    def test_valid_term(self) -> None:
        result = define_term.invoke({"term": "agent"})
        assert "tools in a loop" in result

    def test_case_and_whitespace(self) -> None:
        result = define_term.invoke({"term": "  CHECKPOINTER "})
        assert "InMemorySaver" in result

    def test_unknown_and_empty_term(self) -> None:
        assert define_term.invoke({"term": "transformer"}) == "Not in glossary"
        assert define_term.invoke({"term": ""}) == "Not in glossary"


class TestStudyHours:
    def test_standard_calculation(self) -> None:
        assert study_hours.invoke({"topics": 5, "hours_per_topic": 1.5}) == "7.5 hours in total"

    def test_floating_point_rounding(self) -> None:
        assert study_hours.invoke({"topics": 3, "hours_per_topic": 1.15}) == "3.45 hours in total"

    def test_zero_or_negative_inputs(self) -> None:
        zero_topics = study_hours.invoke({"topics": 0, "hours_per_topic": 2.0})
        neg_hours = study_hours.invoke({"topics": 4, "hours_per_topic": -1.0})
        assert "greater than 0" in zero_topics
        assert "greater than 0" in neg_hours


class TestQuizQuestion:
    def test_known_topic_default_difficulty(self) -> None:
        res = quiz_question.invoke({"topic": "agent"})
        assert res.startswith("[BEGINNER]")
        assert "Agent" in res

    def test_custom_difficulty_and_case(self) -> None:
        res = quiz_question.invoke({"topic": "  MEMORY ", "difficulty": "hard"})
        assert res.startswith("[HARD]")
        assert "thread_id" in res

    def test_unknown_topic_fallback(self) -> None:
        res = quiz_question.invoke({"topic": "rag"})
        assert "[BEGINNER]" in res
        assert "rag" in res


class TestSchemas:
    def test_study_plan_valid(self) -> None:
        plan = StudyPlan(
            topics=["Setup", "Tools", "Memory"],
            hours_per_topic=1.5,
            total_hours=4.5,
            tip="Practice every tool in isolation first.",
        )
        assert len(plan.topics) == 3
        assert plan.total_hours == 4.5

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"topics": [], "hours_per_topic": 1.0, "total_hours": 1.0, "tip": "Keep going"},
            {"topics": ["A"], "hours_per_topic": 0, "total_hours": 1.0, "tip": "Keep going"},
            {"topics": ["A"], "hours_per_topic": -1.0, "total_hours": 1.0, "tip": "Keep going"},
            {"topics": ["A"], "hours_per_topic": 1.0, "total_hours": 0, "tip": "Keep going"},
            {"topics": ["A"], "hours_per_topic": 1.0, "total_hours": 1.0, "tip": ""},
        ],
    )
    def test_study_plan_invalid_edge_cases(self, kwargs: dict) -> None:
        with pytest.raises(ValidationError):
            StudyPlan(**kwargs)

    def test_config_and_state_types_exist(self) -> None:
        cfg: AgentRunConfig = {"configurable": {"thread_id": "student-1"}}
        assert cfg["configurable"]["thread_id"] == "student-1"
        assert "student_name" in StudentAgentState.__annotations__
