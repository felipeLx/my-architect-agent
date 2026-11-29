"""Airflow DAG check. Uses DagBag when Airflow is installed, static checks otherwise.

Installing Airflow on Windows is painful (it needs WSL/Docker), so the static
fallback catches the common mistakes without it.
"""

import ast
import subprocess
import sys

from smolagents import tool

from da_agents.tools.files import resolve_in_workspace

DAGBAG_SCRIPT = """
import sys
from airflow.models import DagBag
bag = DagBag(dag_folder=sys.argv[1], include_examples=False)
for path, err in bag.import_errors.items():
    print(f"IMPORT ERROR {path}: {err}")
for dag_id, dag in bag.dags.items():
    print(f"DAG {dag_id}: {len(dag.tasks)} tasks, schedule={dag.schedule_interval if hasattr(dag, 'schedule_interval') else dag.timetable}")
sys.exit(1 if bag.import_errors else 0)
"""


def static_dag_checks(source: str) -> list[str]:
    """Return a list of problems found by reading the DAG source (no Airflow needed)."""
    problems: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [f"SyntaxError line {exc.lineno}: {exc.msg}"]

    imports_airflow = any(
        isinstance(n, (ast.Import, ast.ImportFrom))
        and (
            (isinstance(n, ast.ImportFrom) and (n.module or "").startswith("airflow"))
            or (isinstance(n, ast.Import) and any(a.name.startswith("airflow") for a in n.names))
        )
        for n in ast.walk(tree)
    )
    if not imports_airflow:
        problems.append("No airflow import found: is this a DAG file?")

    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    dag_calls = [
        c
        for c in calls
        if (isinstance(c.func, ast.Name) and c.func.id in {"DAG", "dag"})
        or (isinstance(c.func, ast.Attribute) and c.func.attr in {"DAG", "dag"})
    ]
    if not dag_calls:
        problems.append("No DAG(...) or @dag(...) found.")
    for c in dag_calls:
        kw = {k.arg for k in c.keywords}
        if "catchup" not in kw:
            problems.append("DAG without explicit catchup=: default may backfill every interval.")
        if not kw & {"schedule", "schedule_interval"}:
            problems.append("DAG without explicit schedule=.")
        if "schedule_interval" in kw:
            problems.append("schedule_interval is removed in Airflow 3: use schedule=.")
        if "start_date" not in kw and "default_args" not in kw:
            problems.append("DAG without start_date.")

    # Top-level code runs on every scheduler parse: flag obvious heavy calls.
    heavy = {"read_csv", "read_parquet", "connect", "get", "post", "client", "Session"}
    for node in tree.body:
        if isinstance(node, (ast.Expr, ast.Assign)) and isinstance(node.value, ast.Call):
            f = node.value.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if name in heavy:
                problems.append(
                    f"Line {node.lineno}: top-level call {name}() runs on every DAG parse; "
                    "move it inside a task."
                )

    if "datetime.now(" in source or "datetime.utcnow(" in source:
        problems.append("datetime.now() in DAG file: use a fixed start_date and data_interval.")
    return problems


@tool
def check_dag(path: str) -> str:
    """Check an Airflow DAG file in workspace/. Loads it in DagBag if Airflow is installed,
    and always runs static checks (catchup, schedule, start_date, heavy top-level code).

    Args:
        path: DAG file relative to workspace/, e.g. "dags/daily_sales.py".
    """
    target = resolve_in_workspace(path)
    report = []

    proc = subprocess.run(
        [sys.executable, "-c", "import airflow"], check=False, capture_output=True, text=True
    )
    if proc.returncode == 0:
        bag = subprocess.run(
            [sys.executable, "-c", DAGBAG_SCRIPT, str(target)],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
        report.append("DagBag:\n" + (bag.stdout + bag.stderr).strip())
    else:
        report.append("Airflow not installed here: static checks only.")

    problems = static_dag_checks(target.read_text(encoding="utf-8"))
    report.append("Static checks:\n" + ("\n".join(f"- {p}" for p in problems) or "- OK"))
    return "\n\n".join(report)
