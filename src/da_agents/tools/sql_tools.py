"""SQL tools: execute on DuckDB, lint with sqlfluff, transpile with sqlglot."""

import duckdb
import sqlglot
from smolagents import tool

from da_agents.config import SQL_DIALECT

MAX_ROWS = 50


@tool
def run_sql(sql: str, setup_sql: str = "") -> str:
    """Run SQL on a fresh in-memory DuckDB and return the result as a text table.

    Use this to prove a query is correct on small fixture data before porting it
    to Spark/Athena/Redshift. Put CREATE TABLE / INSERT statements in setup_sql.

    Args:
        sql: The query to run (last statement's result is returned).
        setup_sql: Optional statements run first, e.g. CREATE TABLE ... ; INSERT INTO ... ;
    """
    con = duckdb.connect(":memory:")
    try:
        if setup_sql.strip():
            con.execute(setup_sql)
        rel = con.execute(sql)
        if rel.description is None:
            return "OK (no result set)"
        cols = [d[0] for d in rel.description]
        rows = rel.fetchmany(MAX_ROWS + 1)
        lines = [" | ".join(cols)]
        lines += [" | ".join("NULL" if v is None else str(v) for v in r) for r in rows[:MAX_ROWS]]
        if len(rows) > MAX_ROWS:
            lines.append(f"... truncated at {MAX_ROWS} rows")
        return "\n".join(lines)
    except Exception as exc:  # noqa: BLE001 - error text goes back to the agent
        return f"ERROR: {type(exc).__name__}: {exc}"
    finally:
        con.close()


@tool
def lint_sql(sql: str, dialect: str = "") -> str:
    """Lint SQL with sqlfluff and return the violations (or 'No violations').

    Args:
        sql: SQL text to lint.
        dialect: sqlfluff dialect: ansi, athena, redshift, sparksql, postgres, duckdb. Empty uses the default from .env.
    """
    import sqlfluff

    dialect = dialect or SQL_DIALECT
    try:
        violations = sqlfluff.lint(sql, dialect=dialect)
    except Exception as exc:  # noqa: BLE001 - error text goes back to the agent
        return f"ERROR: {type(exc).__name__}: {exc}"
    if not violations:
        return "No violations"
    return "\n".join(
        f"L{v['start_line_no']}:{v['start_line_pos']} {v['code']} {v['description']}"
        for v in violations
    )


@tool
def transpile_sql(sql: str, read_dialect: str, write_dialect: str) -> str:
    """Translate SQL between dialects with sqlglot (e.g. duckdb -> spark, spark -> athena).

    sqlglot dialect names: duckdb, spark, athena, presto, trino, redshift, postgres, snowflake, bigquery.

    Args:
        sql: SQL text to translate.
        read_dialect: Dialect the SQL is written in.
        write_dialect: Target dialect.
    """
    try:
        out = sqlglot.transpile(sql, read=read_dialect, write=write_dialect, pretty=True)
    except Exception as exc:  # noqa: BLE001 - error text goes back to the agent
        return f"ERROR: {type(exc).__name__}: {exc}"
    return ";\n\n".join(out)
