"""In-memory domain data stores for the Student Helper Agent."""

SCHEDULE: dict[str, str] = {
    "python": "Mon & Wed, 7-9 PM",
    "langchain": "Sat, 3-6 PM",
    "agentic_ai": "Sun, 2-5 PM",
}

GLOSSARY: dict[str, str] = {
    "agent": "An LLM that uses tools in a loop until a task is complete.",
    "tool": "A typed Python function the model can invoke to fetch data or act.",
    "middleware": "Hooks that intercept and transform agent execution before or after model/tool calls.",
    "checkpointer": "A persistence layer (like InMemorySaver) that saves conversation state per thread_id.",
}

QUIZ_BANK: dict[str, str] = {
    "agent": (
        "Q: What distinguishes an Agent from a standard LLM call?\n"
        "A) Larger context window\n"
        "B) Calling tools in a loop based on observations\n"
        "C) Static prompt templates"
    ),
    "langchain": (
        "Q: Which function creates the standard agent harness in LangChain v1.1?\n"
        "A) initialize_agent()\n"
        "B) create_react_agent()\n"
        "C) create_agent()"
    ),
    "memory": (
        "Q: Which config key isolates conversation history per user in InMemorySaver?\n"
        "A) session_key\n"
        "B) thread_id\n"
        "C) user_token"
    ),
}
