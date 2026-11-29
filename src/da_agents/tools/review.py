"""Claude as the final reviewer. The local model writes, Claude reviews once.

WARNING: this sends code to Anthropic's API. Do not use it on employer code
unless company policy allows it. Leave ANTHROPIC_API_KEY empty to disable.
"""

from smolagents import tool

from da_agents.config import ANTHROPIC_API_KEY, CLAUDE_REVIEW_MODEL

REVIEW_SYSTEM = """You review data engineering code: SQL, PySpark, Airflow DAGs, AWS (boto3, Glue, EMR, Athena, S3, Redshift).
Report only real problems, most severe first. For each: location, problem, concrete fix.
Check in particular:
- correctness: join keys and join type, NULL handling, duplicates, time zones, late data, idempotency on re-run
- Spark performance: shuffles, skew, broadcast opportunities, UDFs that could be built-ins, collect()/toPandas() on big data, partitioning and small files
- Airflow: top-level code, catchup/backfill, retries, idempotent tasks, XCom size, secrets in code
- AWS: IAM least privilege, hard-coded credentials or buckets, cost traps (full scans on Athena, unpartitioned S3 paths)
- tests: missing edge cases (empty input, NULLs, duplicates, schema drift)
If the code is fine, say so in one line. Be terse."""


@tool
def claude_review(code: str, context: str = "") -> str:
    """Send code to Claude for a final expert review. Use once, after the code passes
    local lint and tests. Returns findings ranked by severity.

    Args:
        code: The code (or diff) to review. Include all relevant files.
        context: Optional short description of what the code must do, data volumes, target platform.
    """
    if not ANTHROPIC_API_KEY:
        return "claude_review disabled: ANTHROPIC_API_KEY not set in .env."

    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    prompt = f"Context: {context or '(none)'}\n\nCode:\n```\n{code}\n```"
    msg = client.messages.create(
        model=CLAUDE_REVIEW_MODEL,
        max_tokens=4000,
        system=REVIEW_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(block.text for block in msg.content if block.type == "text")
