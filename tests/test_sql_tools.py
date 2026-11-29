from da_agents.tools.sql_tools import lint_sql, run_sql, transpile_sql


def test_run_sql_with_setup():
    out = run_sql(
        sql="SELECT id, v FROM t ORDER BY id",
        setup_sql="CREATE TABLE t(id INT, v TEXT); INSERT INTO t VALUES (2,'b'),(1,NULL);",
    )
    assert out.splitlines() == ["id | v", "1 | NULL", "2 | b"]


def test_run_sql_returns_error_text():
    assert run_sql(sql="SELECT * FROM missing").startswith("ERROR:")


def test_dedup_pattern_from_knowledge_base():
    out = run_sql(
        sql="""
        SELECT order_id, v FROM (
          SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY updated_at DESC) rn
          FROM o) WHERE rn = 1 ORDER BY order_id
        """,
        setup_sql="""
        CREATE TABLE o(order_id INT, updated_at DATE, v TEXT);
        INSERT INTO o VALUES (1,'2026-01-01','a'),(1,'2026-01-02','b'),(2,'2026-01-01','c');
        """,
    )
    assert out.splitlines()[1:] == ["1 | b", "2 | c"]


def test_transpile_duckdb_to_spark():
    out = transpile_sql(sql="SELECT list_value(1, 2)", read_dialect="duckdb", write_dialect="spark")
    assert "ARRAY(1, 2)" in out


def test_lint_sql_reports_violation():
    out = lint_sql(sql="select a,b from t\n", dialect="ansi")
    assert out != "No violations"
