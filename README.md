# da-agents

Personal coding agents for data architecture work: SQL, PySpark, Airflow, AWS.
Local model (Ollama + smolagents) writes and tests code; Claude does the final review.

```
Gradio chat (127.0.0.1 only)
  └── CodeAgent (Ollama)
        search_docs      RAG over knowledge/ (Chroma + Ollama embeddings, all local)
        run_sql          DuckDB in memory, prove logic on fixture data
        lint_sql         sqlfluff
        transpile_sql    sqlglot (duckdb -> spark/athena/redshift)
        lint_python      ruff
        run_pytest       pytest inside workspace/
        check_dag        DagBag if Airflow installed + static checks
        write/read/list  files, restricted to workspace/
        claude_review    Anthropic API, final review gate
```

## Setup

```powershell
cd C:\Users\felip\Workspace\data-architect-agents
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
copy .env.example .env
ollama pull qwen2.5-coder:14b
ollama pull bge-m3
python -m da_agents.rag.ingest
python app.py
```

Optional extras: `pip install -e ".[spark]"` (needs JDK 17+ on PATH),
`pip install -e ".[aws]"` (boto3 + moto for tests).

## Model choice

| VRAM | Model |
|---|---|
| 8 GB | `qwen2.5-coder:7b` (tool use gets shaky) |
| 12–16 GB | `qwen2.5-coder:14b` |
| 24 GB | `qwen2.5-coder:32b` or `qwen3-coder` |

Set `OLLAMA_MODEL` in `.env`.

## Knowledge base

- `knowledge/patterns/`: short pattern cards (joins/skew, SCD2, incremental, Airflow, testing). Add your own.
- `knowledge/docs/`: official docs for your versions (git-ignored). See its README.
- `knowledge/notes/`: your notes. Most valuable source over time.

Re-run `python -m da_agents.rag.ingest` after adding files (only changed files are re-indexed).

## Claude review

Set `ANTHROPIC_API_KEY` in `.env`. **Sending employer code to an external API may break company policy: check first.**
Without a key the tool reports it is disabled and everything else stays local.

## Tests

```powershell
python -m pytest
```
