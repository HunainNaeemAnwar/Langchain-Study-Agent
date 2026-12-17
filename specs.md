# Spec: Student Helper Agent — V1

## Objective
Build a conversational AI tutor (**Student Helper Agent**) on LangChain v1.7+ (`langchain.agents.create_agent`) and LangGraph v1 runtime that helps students with course schedules, AI glossary definitions, study-hour calculations, practice quizzes, multi-turn session memory, automatic context summarization, and structured study plan generation.

### User Stories & Functional Requirements
- **FR-01 Course Schedule Lookup:** Student asks for class timings (e.g., `"python"`, `"langchain"`, `"agentic_ai"`); agent looks up case-insensitively and returns `"Course not found"` if missing.
- **FR-02 AI Glossary Explainer:** Student asks for definitions (`"agent"`, `"tool"`, `"middleware"`, `"checkpointer"`); agent returns concise one-line definitions or `"Not in glossary"`.
- **FR-03 Study Hours Estimator:** Student provides topic count and hours per topic; agent computes `round(topics * hours_per_topic, 2)` and returns `"<total> hours in total"`.
- **FR-04 Interactive Quiz Generator:** Student asks for a quiz on a topic (`"agent"`, `"langchain"`, `"memory"`) with optional difficulty (`"beginner"` default); agent returns a formatted multiple-choice question or fallback prompt.
- **FR-05 Multi-Turn Session Memory:** Agent remembers student identity (e.g., name) and prior Q&A within the same `thread_id` via `InMemorySaver`.
- **FR-06 Context Summarization:** `SummarizationMiddleware` compresses older turns once history hits 20 messages while retaining the 6 most recent messages verbatim.
- **FR-07 Structured Study Plan Output:** `planner_agent` uses `response_format=StudyPlan` to return a validated Pydantic `StudyPlan` object in `result["structured_response"]`.
- **FR-08 Real-Time Streaming:** `ask_stream()` streams node updates (`stream_mode="updates"`), printing tool calls and model responses as they arrive.
- **FR-09 Provider Agnosticism:** Model is configurable via `AGENT_MODEL` environment variable (`"provider:model"` format) without changing agent logic.
- **FR-10 Interactive CLI Chat Loop:** Running `uv run python main.py --chat` (with optional `--thread-id`) starts an interactive terminal loop supporting multi-turn conversation, `plan: <request>` for `StudyPlan` generation, and clean exit on `exit`, `quit`, `Ctrl+C`, or `EOF`.
- **FR-11 Chainlit Web UI:** Provide a browser-based chat interface using `chainlit` (`uv run chainlit run app.py`) wired to `student_agent` and `planner_agent` with per-session `thread_id` memory and streamed responses.

## Tech Stack
- **Language:** Python >= 3.12 (`.venv` managed via `uv`)
- **Frameworks:** `langchain[google-genai]>=1.7.0`, `langgraph>=1.0.0`, `pydantic>=2.0`, `python-dotenv`, `chainlit`
- **Default Model:** `google_genai:gemini-2.5-flash` (configured via `GEMINI_API_KEY` in `.env`, overridable via `AGENT_MODEL`)

## Commands
- **Run Demo / App:** `uv run python main.py`
- **Run Interactive CLI:** `uv run python main.py --chat`
- **Run Chainlit Web UI:** `uv run chainlit run app.py`
- **Run Unit & Integration Tests:** `uv run pytest -v`
- **Type Check (if enabled):** `uv run mypy .`

## Project Structure
```text
/home/hunain/lang/
├── specs.md             # Living specification (this file)
├── plan.md              # Technical plan (functions, schemas, edge cases)
├── tasks.md             # Microtask checklist (- [ ] / - [x])
├── pyproject.toml       # Dependencies and project metadata
├── .env                 # Local API keys (GEMINI_API_KEY, optional AGENT_MODEL)
├── main.py              # CLI entry point: ask_stream(), --chat loop, & demo runner
├── app.py               # Chainlit web UI entry point (`uv run chainlit run app.py`)
├── data/
│   └── store.py         # Domain data stores (SCHEDULE, GLOSSARY, QUIZ_BANK)
├── schemas/
│   └── models.py        # Pydantic StudyPlan & TypedDict config/state schemas
├── tools/
│   └── student_tools.py # Typed @tool functions (course_schedule, define_term, study_hours, quiz_question)
├── agents/
│   └── tutor.py         # student_agent & planner_agent definitions
└── tests/
    └── test_student_agent.py # Deterministic unit tests + agent verification (TC-01 to TC-07)
```

## Code Style
- Python 3.12+ type hints (`dict[str, str]`, `str | None`, `list[str]`).
- Every `@tool` must have strict parameter/return type annotations and a clear one-line docstring for LLM tool selection.
- Small, single-purpose modules with no duplicate domain dictionaries.

Example:
```python
@tool
def course_schedule(course: str) -> str:
    """Get the class timing for a course, e.g. 'python' or 'langchain'."""
    return SCHEDULE.get(course.strip().lower(), "Course not found")
```

## Edge Cases
1. **`course_schedule`:** Uppercase/mixed-case input (`"LangChain"`), leading/trailing whitespace (`"  python  "`), empty string `""`, or unknown course (`"rust"`) -> must return `"Course not found"` without raising.
2. **`define_term`:** Case/whitespace variations (`"  AGENT "`), unknown term (`"transformer"`) -> must return `"Not in glossary"`.
3. **`study_hours`:** Zero or negative `topics` / `hours_per_topic`, floating-point precision (e.g. `3 * 1.15` -> `3.45` rounded to 2 decimals) -> validate or handle gracefully without floating-point artifacts.
4. **`quiz_question`:** Unknown topic -> must return fallback prompt mentioning the topic; non-default difficulty (`"hard"`) -> must prefix `[HARD]`.
5. **Memory & Middleware:** Isolated `thread_id`s must not leak state between students; 20+ messages must trigger `SummarizationMiddleware` while keeping the last 6 messages intact.
6. **`StudyPlan` Validation:** `hours_per_topic <= 0` or `total_hours <= 0` or empty `topics` must fail Pydantic validation (`gt=0`).
7. **Environment / Model Config:** Missing `GEMINI_API_KEY` or invalid `AGENT_MODEL` should fail clearly at startup rather than mid-conversation.
8. **Interactive Chat Loop:** Blank/whitespace-only lines are ignored without calling the model; `exit`, `quit`, `EOFError`, and `KeyboardInterrupt` exit cleanly.
9. **Chainlit UI:** Blank/whitespace-only messages are ignored; `plan:` with no topic prompts the user for a topic; each Chainlit session uses its own isolated `thread_id`; missing `GEMINI_API_KEY` fails clearly at startup.

## Testing Strategy
- **Framework:** `pytest` (added as dev dependency if approved).
- **Unit Tests (Offline, Deterministic):** Test all 4 `@tool` functions directly against edge cases (case-insensitivity, whitespace, missing keys, decimal rounding) and `StudyPlan` Pydantic validation.
- **Integration / E2E Tests (TC-01 to TC-07):** Verify multi-turn memory (`thread_id`), tool routing, streaming output, `SummarizationMiddleware` compression at 21+ messages, and `planner_agent` `structured_response`.

## Boundaries
- **Always:** Load `.env` via `load_dotenv()`, validate inputs with Pydantic/type hints, keep tool execution deterministic and in-memory, run tests before finishing any task.
- **Ask first:** Adding new dependencies (e.g., `pytest`, `langchain-openai`), changing `StudentAgentState` wiring in `create_agent`, or adding interactive CLI / persistent DB storage.
- **Never:** Commit or print `.env` secrets, hardcode API keys, or modify `.venv/` manually.

## Success Criteria
1. **TC-01:** `"Hi, I'm Ali. When is the LangChain class?"` invokes `course_schedule("langchain")` and returns `"Sat, 3-6 PM"`.
2. **TC-02:** `"What is an agent?"` invokes `define_term("agent")` and returns a beginner-friendly one-line explanation.
3. **TC-03:** `"I have 5 topics, 1.5 hours each. Total time?"` invokes `study_hours(5, 1.5)` and returns `"7.5 hours in total"`.
4. **TC-04:** `"Quiz me on agent!"` invokes `quiz_question("agent")` and presents the multiple-choice question.
5. **TC-05:** `"What's my name?"` on the same `thread_id` answers `"Ali"` with zero tool calls from `InMemorySaver`.
6. **TC-06:** Sending 21+ messages in the same `thread_id` triggers `SummarizationMiddleware` without error while keeping the last 6 messages verbatim.
7. **TC-07:** `planner_agent.invoke(...)` returns a valid `StudyPlan` instance in `result["structured_response"]`.

## Out of Scope (Deferred to V2)
- **Persistent Database Checkpointer (SQLite/Postgres):** Deferred to V2; Chainlit & CLI use `InMemorySaver`.
- **Dynamic DB-backed Schedule/Quiz CRUD:** Deferred; uses in-memory dictionaries.

## Chainlit UI Decisions (Resolved)
1. **Session `thread_id`:** Unique `thread_id` per Chainlit chat session (`cl.user_session.get("id")`).
2. **`StudyPlan` Trigger:** `'plan: <topic>'` prefix + Chainlit Starter buttons (`@cl.set_starters`).
3. **Tool Call Visibility:** Stream/display only the final Teacher response (no collapsible `@cl.step` tool blocks).
4. **CLI Compatibility:** Keep both `main.py` (`--chat` + demo) and `app.py` (Chainlit UI).

## V1 Decisions (Resolved)
1. **Model Default:** `ACTIVE_MODEL` and `SummarizationMiddleware` default to `google_genai:gemini-2.5-flash` (using `GEMINI_API_KEY` from `.env`), overridable via `AGENT_MODEL`.
2. **Custom State:** `StudentAgentState` (`student_name`, `enrolled_courses`) is defined in `schemas/models.py` and wired into `student_agent` via `state_schema=StudentAgentState` (or kept optional if `create_agent` requires default keys).
3. **Testing Dependency:** Add `pytest` as a dev dependency (`uv add --dev pytest`).
4. **Starter Files:** Replace starter `main.py` and `tools/tools.py` with the modular V1 structure.
