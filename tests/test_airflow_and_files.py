import pytest

from da_agents.rag.chunking import split_markdown_sections, window
from da_agents.tools.airflow_tools import static_dag_checks
from da_agents.tools.files import resolve_in_workspace

GOOD_DAG = '''
from datetime import datetime
from airflow.sdk import dag, task

@dag(schedule="@daily", start_date=datetime(2026, 1, 1), catchup=False)
def d():
    @task
    def t():
        pass
    t()
d()
'''

BAD_DAG = '''
from datetime import datetime
from airflow import DAG
import pandas as pd
pd.read_csv("big.csv")
with DAG("x", schedule_interval="@daily", start_date=datetime.now()):
    pass
'''


def test_good_dag_passes():
    assert static_dag_checks(GOOD_DAG) == []


def test_bad_dag_flags_problems():
    problems = " ".join(static_dag_checks(BAD_DAG))
    assert "catchup" in problems
    assert "schedule_interval is removed" in problems
    assert "read_csv" in problems
    assert "datetime.now()" in problems


def test_workspace_escape_refused():
    with pytest.raises(ValueError):
        resolve_in_workspace("../.env")


def test_markdown_split_keeps_headings():
    parts = split_markdown_sections("# A\nx\n## B\ny\n")
    assert parts == ["# A\nx", "## B\ny"]


def test_window_overlaps_and_covers_text():
    text = "\n\n".join(f"para {i} " + "x" * 300 for i in range(20))
    chunks = window(text, max_chars=1000, overlap=100)
    assert all(len(c) <= 1000 for c in chunks)
    assert "para 0" in chunks[0] and "para 19" in chunks[-1]
