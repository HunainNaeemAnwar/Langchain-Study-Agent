import os
from unittest.mock import MagicMock, patch

import pytest
from langchain.agents.middleware import SummarizationMiddleware
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class ToolFriendlyFakeChatModel(GenericFakeChatModel):
    """Fake chat model supporting bind_tools() for offline create_agent tests."""

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):
        return self

from agents.tutor import create_planner_agent, create_student_agent, get_active_model
from main import ask_stream, ensure_api_key, run_chat_loop
from schemas.models import StudyPlan


class TestModelConfigAndStartup:
    def test_default_model_uses_gemini(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("AGENT_MODEL", raising=False)
        assert get_active_model() == "google_genai:gemini-2.5-flash"

    def test_model_override_via_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AGENT_MODEL", "openai:gpt-5.5")
        assert get_active_model() == "openai:gpt-5.5"

    def test_ensure_api_key_mirrors_gemini_to_google(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("GEMINI_API_KEY", "dummy-key-for-test")
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        ensure_api_key("google_genai:gemini-2.5-flash")
        assert os.environ["GOOGLE_API_KEY"] == "dummy-key-for-test"

    def test_ensure_api_key_raises_when_missing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
            ensure_api_key("google_genai:gemini-2.5-flash")


class TestAgentWiringAndStreaming:
    def test_student_agent_builds_with_checkpointer(self) -> None:
        fake_llm = ToolFriendlyFakeChatModel(messages=iter([AIMessage(content="Hello Ali!")]))
        agent = create_student_agent(model=fake_llm, summary_model=fake_llm)
        assert agent.checkpointer is not None

    def test_thread_id_isolation_with_fake_model(self) -> None:
        fake_llm = ToolFriendlyFakeChatModel(
            messages=iter(
                [
                    AIMessage(content="Nice to meet you, Ali!"),
                    AIMessage(content="Nice to meet you, Sara!"),
                    AIMessage(content="Your name is Ali."),
                ]
            )
        )
        agent = create_student_agent(model=fake_llm, summary_model=fake_llm)

        r1 = ask_stream(agent, "Hi, I'm Ali", thread_id="student-1")
        r2 = ask_stream(agent, "Hi, I'm Sara", thread_id="student-2")
        r3 = ask_stream(agent, "What's my name?", thread_id="student-1")

        assert "Ali" in r1
        assert "Sara" in r2
        assert "Ali" in r3

        state_1 = agent.get_state({"configurable": {"thread_id": "student-1"}})
        state_2 = agent.get_state({"configurable": {"thread_id": "student-2"}})
        assert len(state_1.values["messages"]) == 4  # 2 human + 2 AI
        assert len(state_2.values["messages"]) == 2  # 1 human + 1 AI

    def test_summarization_middleware_configured_at_20_keep_6(self) -> None:
        with patch("agents.tutor.SummarizationMiddleware", wraps=SummarizationMiddleware) as spy_mw:
            fake_llm = ToolFriendlyFakeChatModel(messages=iter([AIMessage(content="ok")]))
            create_student_agent(model=fake_llm, summary_model=fake_llm)
            spy_mw.assert_called_once_with(
                model=fake_llm,
                trigger=("messages", 20),
                keep=("messages", 6),
            )

    def test_planner_agent_builds_with_study_plan_schema(self) -> None:
        with patch("agents.tutor.create_agent") as mock_create:
            mock_create.return_value = MagicMock()
            create_planner_agent(model="google_genai:gemini-2.5-flash")
            _, kwargs = mock_create.call_args
            assert kwargs["response_format"] is StudyPlan


class TestInteractiveChatLoop:
    def test_chat_loop_skips_blank_and_exits_on_quit(self) -> None:
        fake_llm = ToolFriendlyFakeChatModel(messages=iter([AIMessage(content="Hi Ali!")]))
        student_agent = create_student_agent(model=fake_llm, summary_model=fake_llm)
        planner_agent = MagicMock()

        inputs = iter(["   ", "Hello!", "quit"])
        with patch("builtins.input", side_effect=lambda _: next(inputs)):
            run_chat_loop(student_agent, planner_agent, thread_id="t-1")

        state = student_agent.get_state({"configurable": {"thread_id": "t-1"}})
        assert len(state.values["messages"]) == 2
        planner_agent.invoke.assert_not_called()

    def test_chat_loop_routes_plan_prefix_and_handles_eof(self) -> None:
        student_agent = MagicMock()
        planner_agent = MagicMock()
        planner_agent.invoke.return_value = {
            "structured_response": StudyPlan(
                topics=["Basics"],
                hours_per_topic=1.0,
                total_hours=1.0,
                tip="Stay consistent.",
            )
        }

        with patch("builtins.input", side_effect=["plan: LangChain basics", "plan:   ", EOFError()]):
            run_chat_loop(student_agent, planner_agent, thread_id="t-2")

        planner_agent.invoke.assert_called_once_with(
            {"messages": [{"role": "user", "content": "LangChain basics"}]}
        )
        student_agent.stream.assert_not_called()
