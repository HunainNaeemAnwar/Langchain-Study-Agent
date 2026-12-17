from unittest.mock import MagicMock

from langchain_core.messages import AIMessage

from agents.tutor import create_student_agent
from app import format_study_plan, process_chat_message
from schemas.models import StudyPlan
from tests.test_agents import ToolFriendlyFakeChatModel


class TestChainlitHelpers:
    def test_format_study_plan_markdown(self) -> None:
        plan = StudyPlan(
            topics=["Setup", "Tools"],
            hours_per_topic=1.5,
            total_hours=3.0,
            tip="Build a small demo.",
        )
        md = format_study_plan(plan)
        assert "1. Setup" in md
        assert "2. Tools" in md
        assert "3.0 hours" in md
        assert "Build a small demo." in md

    def test_process_chat_message_ignores_blank(self) -> None:
        student_agent = MagicMock()
        planner_agent = MagicMock()
        assert process_chat_message("   ", student_agent, planner_agent, thread_id="s-1") == ""
        student_agent.stream.assert_not_called()
        planner_agent.invoke.assert_not_called()

    def test_process_chat_message_empty_plan_prompts_user(self) -> None:
        student_agent = MagicMock()
        planner_agent = MagicMock()
        reply = process_chat_message("plan:   ", student_agent, planner_agent, thread_id="s-1")
        assert "plan:" in reply.lower()
        planner_agent.invoke.assert_not_called()

    def test_process_chat_message_routes_plan_to_planner_agent(self) -> None:
        student_agent = MagicMock()
        planner_agent = MagicMock()
        planner_agent.invoke.return_value = {
            "structured_response": StudyPlan(
                topics=["LangChain Basics"],
                hours_per_topic=1.0,
                total_hours=1.0,
                tip="Keep practicing.",
            )
        }
        reply = process_chat_message(
            "PLAN: LangChain basics", student_agent, planner_agent, thread_id="s-1"
        )
        assert "LangChain Basics" in reply
        planner_agent.invoke.assert_called_once_with(
            {"messages": [{"role": "user", "content": "LangChain basics"}]}
        )

    def test_process_chat_message_uses_isolated_thread_id(self) -> None:
        fake_llm = ToolFriendlyFakeChatModel(
            messages=iter([AIMessage(content="Hello from Chainlit!")])
        )
        student_agent = create_student_agent(model=fake_llm, summary_model=fake_llm)
        planner_agent = MagicMock()

        reply = process_chat_message("Hi!", student_agent, planner_agent, thread_id="cl-session-42")
        assert reply == "Hello from Chainlit!"
        state = student_agent.get_state({"configurable": {"thread_id": "cl-session-42"}})
        assert len(state.values["messages"]) == 2
