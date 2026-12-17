# Agent Instructions

## Package Manager
- Use **uv** (`uv.lock`, Python >= 3.12): `uv sync`

## Commands
| Task | Command |
|------|---------|
| Run app | `uv run python main.py` |
| Run tests | `uv run pytest -v` |
| Add dependency | `uv add <package>` |

## Spec-Driven Workflow
Follow this gated sequence for every product/feature change; get approval before advancing:
1. `specs.md` — Define product/feature requirements, acceptance criteria, and edge cases.
2. `plan.md` — Write technical design: modules, function signatures, schemas, and edge-case handling.
3. `tasks.md` — Break `plan.md` into a microtask checklist (`- [ ]`); mark each `- [x]` as completed.
4. `tests/` & Code — Write test cases for documented edge cases in `tests/`, then implement and verify.

## External References
| Need | File |
|------|------|
| Product & feature specs | `specs.md` |
| Technical plan & schemas | `plan.md` |
| Microtask checklist | `tasks.md` |
| Dependencies & Python version | `pyproject.toml` |

## Key Conventions
- Use LangChain v1.1+ `langchain.agents.create_agent`, `SummarizationMiddleware`, and `InMemorySaver`; never use legacy `initialize_agent()` or `create_react_agent()`.
- Load `.env` via `load_dotenv()`; default model uses `GEMINI_API_KEY` and is overridable via `AGENT_MODEL`.
- Define every `@tool` with strict Python type hints, deterministic logic, and a concise docstring.
- Never print, log, or commit `.env` secrets.
