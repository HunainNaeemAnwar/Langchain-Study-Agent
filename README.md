# Student Helper Agent

Conversational AI tutor built with **LangChain v1.1+** (`create_agent`), **LangGraph** (`InMemorySaver`), **Pydantic** structured outputs, and a **Chainlit** web UI.

## Features

- **4 Typed Tools:** `course_schedule`, `define_term`, `study_hours`, and `quiz_question`
- **Multi-Turn Memory:** Per-session `thread_id` persistence via `InMemorySaver`
- **Context Summarization:** Automatic history compression via `SummarizationMiddleware` (`trigger=20`, `keep=6`)
- **Structured Study Plans:** Validated `StudyPlan` output (`plan: <topic>`)
- **Provider-Agnostic:** Defaults to `google_genai:gemini-2.5-flash`, overridable via `AGENT_MODEL`
- **Dual Interface:** Browser UI (`Chainlit`) + interactive terminal CLI (`--chat`)

## Quickstart

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Configure `.env`:**
   ```env
   GEMINI_API_KEY=your_api_key_here
   # Optional: AGENT_MODEL=google_genai:gemini-2.5-flash
   ```

3. **Run the app:**
   ```bash
   # Chainlit Web UI
   uv run chainlit run app.py -w

   # Interactive CLI chat
   uv run python main.py --chat

   # Scripted verification demo
   uv run python main.py
   ```

4. **Run tests:**
   ```bash
   uv run pytest -v
   ```

## Project Structure

```text
├── app.py               # Chainlit Web UI (@cl.set_starters, @cl.on_chat_start, @cl.on_message)
├── main.py              # CLI runner (--chat loop + demo)
├── agents/tutor.py      # student_agent & planner_agent factories
├── tools/student_tools.py # Typed @tool functions
├── schemas/models.py    # StudyPlan, StudentAgentState, AgentRunConfig
├── data/store.py        # In-memory SCHEDULE, GLOSSARY, QUIZ_BANK
├── tests/               # Unit & integration tests (pytest)
└── specs.md / plan.md / tasks.md  # Spec-driven development docs
```
