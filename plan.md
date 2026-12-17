# Technical Plan: Student Helper Agent — V1

Reference: [specs.md](file:///home/hunain/lang/specs.md)

---

## 1. Architecture & Dependency Order

```text
data/store.py            (No internal deps — SCHEDULE, GLOSSARY, QUIZ_BANK)
       │
       ▼
schemas/models.py        (Pydantic StudyPlan, StudentAgentState, AgentRunConfig)
       │
       ▼
tools/student_tools.py   (4 @tool functions importing data/store.py)
       │
       ▼
agents/tutor.py          (student_agent + planner_agent importing tools & schemas)
       │
       ▼
main.py                  (load_dotenv, ask_stream(), demo/TC runner)
       │
       ▼
tests/                   (Unit tests for tools/schemas + integration tests TC-01..TC-07)
```

---

## 2. Modules, Signatures & Schemas

### 2.1 `data/store.py`
Pure in-memory dictionaries:
- `SCHEDULE: dict[str, str]` — `"python"`, `"langchain"`, `"agentic_ai"`
- `GLOSSARY: dict[str, str]` — `"agent"`, `"tool"`, `"middleware"`, `"checkpointer"`
- `QUIZ_BANK: dict[str, str]` — `"agent"`, `"langchain"`, `"memory"`

### 2.2 `schemas/models.py`
- `class StudentAgentState(AgentState)`:
  - `student_name: NotRequired[str | None]`
  - `enrolled_courses: NotRequired[list[str]]`
  *(Using `NotRequired` / optional fields ensures `{"messages": [...]}` invocations don't fail missing-key validation.)*
- `class StudyPlan(BaseModel)`:
  - `topics: list[str] = Field(min_length=1, description="Ordered list of study topics from basics to advanced")`
  - `hours_per_topic: float = Field(gt=0, description="Allocated study hours per topic")`
  - `total_hours: float = Field(gt=0, description="Total calculated study hours across all topics")`
  - `tip: str = Field(min_length=1, description="One practical, motivating study tip for the student")`
- `class ConfigurableDict(TypedDict)`: `thread_id: str`
- `class AgentRunConfig(TypedDict)`: `configurable: ConfigurableDict`

### 2.3 `tools/student_tools.py`
- `@tool def course_schedule(course: str) -> str`
- `@tool def define_term(term: str) -> str`
- `@tool def study_hours(topics: int, hours_per_topic: float) -> str`
- `@tool def quiz_question(topic: str, difficulty: str = "beginner") -> str`

### 2.4 `agents/tutor.py`
- `get_active_model() -> str`: Reads `os.getenv("AGENT_MODEL", "google_genai:gemini-2.5-flash")`.
- `get_summary_model() -> str`: Reads `os.getenv("SUMMARY_MODEL", get_active_model())`.
- `create_student_agent(...)`: Builds `create_agent(model=..., tools=[...], system_prompt=SYSTEM_PROMPT, middleware=[SummarizationMiddleware(model=..., trigger=("messages", 20), keep=("messages", 6))], checkpointer=InMemorySaver())`.
- `create_planner_agent(...)`: Builds `create_agent(model=..., tools=[study_hours], system_prompt=..., response_format=StudyPlan)`.

### 2.5 `main.py`
- Calls `load_dotenv()` at startup and validates API key presence (`GEMINI_API_KEY` or `GOOGLE_API_KEY` when using `google_genai:*`).
- `ask_stream(agent, text: str, thread_id: str = "student-1") -> str`: Streams `stream_mode="updates"`, prints `[Tool Call -> <node>]` and `Teacher: <content>`, and returns final response text.
- `run_chat_loop(student_agent: Any, planner_agent: Any, thread_id: str = "student-1") -> None`: Interactive `input("You: ")` loop; ignores empty lines, routes `plan: <prompt>` to `planner_agent`, and exits cleanly on `exit`, `quit`, `EOFError`, or `KeyboardInterrupt`.
- `main()` parses `--chat` and `--thread-id` via `argparse`; runs `run_chat_loop()` when `--chat` is passed, otherwise runs the V1 demo.

---

### 2.6 `app.py` (Chainlit Web UI)
- Calls `load_dotenv()`, `get_active_model()`, and `ensure_api_key()` at startup (or chat start) so missing `GEMINI_API_KEY` fails clearly.
- `@cl.set_starters`: Returns 4 `cl.Starter` buttons (Course Schedule, AI Glossary, Quiz, and `plan: LangChain basics, 4 topics, 1 hour per topic`).
- `@cl.on_chat_start`: Initializes `student_agent` and `planner_agent` (or reuses shared factories) and stores `thread_id = cl.user_session.get("id")` in `cl.user_session`.
- `format_study_plan(plan: StudyPlan) -> str`: Formats `topics`, `hours_per_topic`, `total_hours`, and `tip` as clean Markdown.
- `@cl.on_message`:
  - Ignores blank/whitespace-only messages.
  - If message starts with `plan:` (case-insensitive): extracts topic; if empty, asks for a topic; otherwise calls `planner_agent.invoke(...)` via `cl.make_async` and sends `format_study_plan(plan)`.
  - Otherwise calls `student_agent.stream(..., config={"configurable": {"thread_id": thread_id}}, stream_mode="updates")` via `cl.make_async` and sends only the final Teacher response (no `@cl.step` tool blocks).

## 3. Edge-Case Handling Strategy

| Edge Case | Module | Handling |
|---|---|---|
| Uppercase / whitespace / empty course or term | `tools/student_tools.py` | `key = value.strip().lower()`; if empty or missing, return `"Course not found"` / `"Not in glossary"`. |
| `topics <= 0` or `hours_per_topic <= 0` in `study_hours` | `tools/student_tools.py` | Return deterministic validation message `"Invalid input: topics and hours_per_topic must be greater than 0."` instead of negative/zero hours. |
| Floating-point artifacts (e.g. `3 * 1.15`) | `tools/student_tools.py` | `round(topics * hours_per_topic, 2)` and format cleanly. |
| Unknown topic / custom difficulty in `quiz_question` | `tools/student_tools.py` | Fallback prompt mentioning `topic.strip()`; normalize `diff = difficulty.strip().upper() or "BEGINNER"`. |
| `StudyPlan` invalid fields (`<= 0` or empty `topics`) | `schemas/models.py` | Enforced by Pydantic `Field(gt=0)` and `Field(min_length=1)`. |
| Cross-thread memory leakage | `agents/tutor.py` | Separate `thread_id` in `config={"configurable": {"thread_id": ...}}` isolated by `InMemorySaver`. |
| 21+ messages context overflow | `agents/tutor.py` | `SummarizationMiddleware(trigger=("messages", 20), keep=("messages", 6))`. |
| Missing `GEMINI_API_KEY` at startup | `main.py` | Explicit check before invoking agents; raises `RuntimeError` with clear message (never prints key value). |

---

## 4. Risks & Mitigations
- **Risk 1 (`GEMINI_API_KEY` vs `GOOGLE_API_KEY`):** `langchain-google-genai` checks `GOOGLE_API_KEY` in some versions. *Mitigation:* If `GEMINI_API_KEY` is set and `GOOGLE_API_KEY` is unset, mirror it in `os.environ.setdefault("GOOGLE_API_KEY", ...)` after `load_dotenv()`.
- **Risk 2 (Live LLM flakiness in automated tests):** *Mitigation:* Split `tests/` into deterministic offline unit tests (tools, schemas, edge cases, agent construction) and an optional/mocked or live-key integration suite for `TC-01`..`TC-07`.
- **Risk 3 (`stream_mode="updates"` chunk structure):** Not every node update contains `"messages"`. *Mitigation:* Guard with `messages = update.get("messages")` before indexing `messages[-1]`.

---

## 5. Verification Checkpoints
1. **Checkpoint A (After `tests/` + Tools/Schemas):** `uv run pytest tests/test_tools_and_schemas.py -v` passes 100% offline.
2. **Checkpoint B (After Agents + `main.py`):** `uv run pytest -v` passes all unit & mocked/integration tests, and `uv run python main.py` runs `TC-01`..`TC-05` + `TC-07` end-to-end cleanly.
