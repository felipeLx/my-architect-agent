"""Agent definitions.

build_agent(): one CodeAgent with every tool. Start here.
build_team():  manager + coder + tester as managed agents. Use only if the
               single agent struggles: more agents = more steps = slower on a
               local model.
"""

from smolagents import CodeAgent, LiteLLMModel

from da_agents.config import OLLAMA_MODEL, OLLAMA_NUM_CTX, OLLAMA_URL
from da_agents.tools import (
    ALL_TOOLS,
    check_dag,
    claude_review,
    lint_python,
    lint_sql,
    list_files,
    read_file,
    run_pytest,
    run_sql,
    search_docs,
    transpile_sql,
    write_file,
)

INSTRUCTIONS = """
You are a senior data engineer helping with SQL, PySpark, Airflow and AWS.

Workflow for code requests:
1. If the task depends on a specific API, operator, config or version, call search_docs first.
2. Write the code to workspace/ with write_file (dags/, jobs/, sql/, tests/).
3. Verify: SQL -> run_sql on small fixture data and lint_sql; Python -> lint_python;
   DAG -> check_dag; then write pytest tests in tests/ and run run_pytest.
4. Fix failures and repeat step 3 until everything passes. Do not stop on a failing test.
5. Only when asked for a review, or at the end of a non-trivial task, call claude_review
   once with the final code and a one-line context. Apply real findings.
6. Call final_answer with: files written, test result, review findings and what you changed.

Rules:
- Never invent API names or config keys. If search_docs does not confirm it, say you are unsure.
- Keep transforms as pure functions (DataFrame -> DataFrame) so they are testable.
- Tasks and jobs must be idempotent. No datetime.now() in pipeline logic.
- No hard-coded credentials, buckets or account ids: take them from config/arguments.
- For questions (not code), answer directly and briefly, citing search_docs sources.
"""

AUTHORIZED_IMPORTS = ["re", "json", "datetime", "textwrap", "itertools", "collections"]


def build_model() -> LiteLLMModel:
    return LiteLLMModel(
        model_id=f"ollama_chat/{OLLAMA_MODEL}",
        api_base=OLLAMA_URL,
        num_ctx=OLLAMA_NUM_CTX,
    )


def build_agent(max_steps: int = 15) -> CodeAgent:
    return CodeAgent(
        tools=ALL_TOOLS,
        model=build_model(),
        max_steps=max_steps,
        additional_authorized_imports=AUTHORIZED_IMPORTS,
        instructions=INSTRUCTIONS,
    )


def build_team() -> CodeAgent:
    model = build_model()
    coder = CodeAgent(
        name="coder",
        description=(
            "Writes SQL, PySpark jobs and Airflow DAGs into workspace/ and checks them with "
            "lint and run_sql. Give it the full task and any constraints."
        ),
        tools=[search_docs, run_sql, lint_sql, transpile_sql, lint_python, check_dag,
               write_file, read_file, list_files],
        model=model,
        max_steps=12,
        additional_authorized_imports=AUTHORIZED_IMPORTS,
    )
    tester = CodeAgent(
        name="tester",
        description=(
            "Writes pytest tests for code already in workspace/ (edge cases: empty, NULLs, "
            "duplicates, re-runs) and runs them. Give it the file paths to test."
        ),
        tools=[search_docs, write_file, read_file, list_files, run_pytest, run_sql],
        model=model,
        max_steps=12,
        additional_authorized_imports=AUTHORIZED_IMPORTS,
    )
    return CodeAgent(
        tools=[claude_review, read_file, list_files],
        managed_agents=[coder, tester],
        model=model,
        max_steps=10,
        additional_authorized_imports=AUTHORIZED_IMPORTS,
        instructions=INSTRUCTIONS
        + "\nDelegate writing to `coder` and testing to `tester`. You review and report.",
    )
