"""search_docs: retrieval over knowledge/ (pattern cards, official docs, your notes)."""

from smolagents import tool


@tool
def search_docs(query: str, k: int = 5) -> str:
    """Search the local knowledge base: Spark, Airflow, SQL, AWS, Iceberg docs, pattern cards
    (SCD2, skew, joins, incremental loads) and personal notes. Use it before writing code
    that depends on a specific API, operator or version.

    Args:
        query: What to look for, in plain words, e.g. "Iceberg MERGE INTO upsert" or "Airflow 3 schedule param".
        k: Number of passages to return (default 5).
    """
    from da_agents.rag.store import get_collection

    col = get_collection()
    if col.count() == 0:
        return "Knowledge base empty: run `python -m da_agents.rag.ingest` first."
    res = col.query(query_texts=[query], n_results=k)
    out = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        out.append(f"[{meta['source']}  score={1 - dist:.2f}]\n{doc}")
    return "\n\n---\n\n".join(out)
