# Microtask Checklist: Student Helper Agent — V1

Reference: [specs.md](file:///home/hunain/lang/specs.md) | [plan.md](file:///home/hunain/lang/plan.md)

---

## Phase 1: Setup & Dependencies
- [x] **T-01: Add `pytest` dev dependency**
  - Acceptance: `pytest` is listed in `pyproject.toml` dev dependencies and `uv run pytest --version` succeeds.
  - Verify: `uv run pytest --version`
  - Files: `pyproject.toml`, `uv.lock`

- [x] **T-02: Scaffold package directories and `__init__.py` files**
  - Acceptance: `data/`, `schemas/`, `tools/`, `agents/`, and `tests/` exist as clean Python packages; legacy `tools/tools.py` is removed.
  - Verify: `ls -la data schemas tools agents tests`
  - Files: `data/__init__.py`, `schemas/__init__.py`, `tools/__init__.py`, `agents/__init__.py`, `tests/__init__.py`

---

## Phase 2: Edge-Case Tests First (in `tests/`)
- [x] **T-03: Write unit tests for tool edge cases & `StudyPlan` validation**
  - Acceptance: `tests/test_tools_and_schemas.py` covers all edge cases from `specs.md` (`course_schedule` case/whitespace/empty/unknown, `define_term` case/whitespace/unknown, `study_hours` zero/negative/rounding, `quiz_question` fallback/difficulty, `StudyPlan` valid & invalid inputs).
  - Verify: `uv run pytest tests/test_tools_and_schemas.py -v` (expected to fail before implementation)
  - Files: `tests/test_tools_and_schemas.py`

- [x] **T-04: Write agent & memory verification tests (`TC-01` to `TC-07`)**
  - Acceptance: `tests/test_agents.py` tests agent wiring (`create_student_agent`, `create_planner_agent`), `thread_id` isolation, `SummarizationMiddleware` config (`trigger=20`, `keep=6`), `ask_stream()` update handling, and `StudyPlan` structured output contract.
  - Verify: `uv run pytest tests/test_agents.py -v`
  - Files: `tests/test_agents.py`

---

## Phase 3: Core Implementation
- [x] **T-05: Implement domain data stores**
  - Acceptance: `SCHEDULE`, `GLOSSARY`, and `QUIZ_BANK` are defined with exact keys and values from `specs.md`.
  - Verify: `uv run python -c "from data.store import SCHEDULE, GLOSSARY, QUIZ_BANK; assert len(SCHEDULE)==3 and len(GLOSSARY)==4 and len(QUIZ_BANK)==3"`
  - Files: `data/store.py`

- [x] **T-06: Implement Pydantic & TypedDict schemas**
  - Acceptance: `StudyPlan`, `StudentAgentState`, `ConfigurableDict`, and `AgentRunConfig` match `plan.md` contracts and enforce `gt=0` / `min_length=1`.
  - Verify: `uv run python -c "from schemas.models import StudyPlan, StudentAgentState, AgentRunConfig"`
  - Files: `schemas/models.py`

- [x] **T-07: Implement 4 typed `@tool` functions with edge-case guards**
  - Acceptance: `course_schedule`, `define_term`, `study_hours`, and `quiz_question` pass all tests in `tests/test_tools_and_schemas.py`.
  - Verify: `uv run pytest tests/test_tools_and_schemas.py -v`
  - Files: `tools/student_tools.py`

- [x] **T-08: Implement `student_agent` and `planner_agent`**
  - Acceptance: Both agents use `langchain.agents.create_agent`, `SummarizationMiddleware`, `InMemorySaver`, and `AGENT_MODEL` env var (`google_genai:gemini-2.5-flash` default).
  - Verify: `uv run pytest tests/test_agents.py -v`
  - Files: `agents/tutor.py`

- [x] **T-09: Implement streaming helper & CLI demo runner**
  - Acceptance: `main.py` loads `.env`, validates API key safely, streams `TC-01`..`TC-05` with `ask_stream()`, and prints `TC-07` `StudyPlan` JSON.
  - Verify: `uv run python main.py`
  - Files: `main.py`

---

## Phase 4: Final Verification
- [x] **T-10: Run full test suite & verify all `TC-01`..`TC-07` criteria**
  - Acceptance: All tests in `tests/` pass with zero failures and `main.py` completes end-to-end.
  - Verify: `uv run pytest -v && uv run python main.py`
  - Files: `tasks.md`

- [x] **T-11: Add interactive `--chat` loop tests and implementation**
  - Acceptance: `run_chat_loop()` handles blank lines, `exit`/`quit`/`EOFError`/`KeyboardInterrupt`, normal turns via `ask_stream()`, and `plan:` via `planner_agent`; `uv run pytest -v` passes.
  - Verify: `uv run pytest -v`
  - Files: `tests/test_agents.py`, `main.py`, `tasks.md`

## Phase 5: Chainlit Web UI
- [x] **T-12: Add `chainlit` dependency**
  - Acceptance: `chainlit` is added via `uv add chainlit` and `uv run chainlit --version` succeeds.
  - Verify: `uv run chainlit --version`
  - Files: `pyproject.toml`, `uv.lock`

- [x] **T-13: Write tests for Chainlit UI handlers and edge cases**
  - Acceptance: `tests/test_chainlit_app.py` tests `format_study_plan()`, blank message handling, `plan:` routing (valid + empty), and `student_agent` `thread_id` routing.
  - Verify: `uv run pytest tests/test_chainlit_app.py -v`
  - Files: `tests/test_chainlit_app.py`

- [x] **T-14: Implement `app.py` Chainlit UI**
  - Acceptance: `app.py` implements `@cl.set_starters`, `@cl.on_chat_start`, and `@cl.on_message` with isolated per-session `thread_id`, `plan:` routing, and final-response-only output.
  - Verify: `uv run pytest tests/test_chainlit_app.py -v`
  - Files: `app.py`

- [x] **T-15: Run full test suite & verify Chainlit UI**
  - Acceptance: All tests in `tests/` pass and `uv run chainlit run app.py --headless` starts cleanly without import/runtime errors.
  - Verify: `uv run pytest -v`
  - Files: `tasks.md`
