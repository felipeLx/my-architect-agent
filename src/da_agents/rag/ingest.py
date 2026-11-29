"""Index everything under knowledge/ into Chroma.

Usage:
    python -m da_agents.rag.ingest            # add/update changed files
    python -m da_agents.rag.ingest --reset    # wipe and rebuild

Chunk ids are path + index, so re-running updates in place. A file's old
chunks are deleted before its new ones are added.
"""

import argparse
import hashlib

from da_agents.config import KNOWLEDGE_DIR
from da_agents.rag.chunking import TEXT_SUFFIXES, chunk_file
from da_agents.rag.store import get_collection

BATCH = 32


def file_hash(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="delete the index first")
    args = parser.parse_args()

    col = get_collection()
    if args.reset:
        ids = col.get(include=[])["ids"]
        if ids:
            col.delete(ids=ids)

    files = [
        p for p in KNOWLEDGE_DIR.rglob("*") if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES
    ]
    added = skipped = 0
    for path in files:
        rel = str(path.relative_to(KNOWLEDGE_DIR)).replace("\\", "/")
        digest = file_hash(path.read_bytes())
        existing = col.get(where={"source": rel}, include=["metadatas"])
        if existing["ids"] and existing["metadatas"][0].get("hash") == digest:
            skipped += 1
            continue
        if existing["ids"]:
            col.delete(ids=existing["ids"])

        chunks = chunk_file(path)
        for i in range(0, len(chunks), BATCH):
            batch = chunks[i : i + BATCH]
            col.add(
                ids=[f"{rel}#{i + j}" for j in range(len(batch))],
                documents=batch,
                metadatas=[{"source": rel, "hash": digest} for _ in batch],
            )
        added += 1
        print(f"indexed {rel} ({len(chunks)} chunks)")

    print(f"done: {added} files indexed, {skipped} unchanged, {col.count()} chunks total")


if __name__ == "__main__":
    main()
