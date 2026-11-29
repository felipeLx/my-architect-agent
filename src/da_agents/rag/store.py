"""Vector store: Chroma on disk, embeddings from Ollama. Nothing leaves the machine."""

import chromadb
import httpx
from chromadb import Documents, EmbeddingFunction, Embeddings

from da_agents.config import CHROMA_DIR, OLLAMA_EMBED_MODEL, OLLAMA_URL

COLLECTION = "knowledge"


class OllamaEmbedding(EmbeddingFunction):
    def __init__(self, model: str = OLLAMA_EMBED_MODEL, url: str = OLLAMA_URL):
        self.model = model
        self.url = url

    def __call__(self, input: Documents) -> Embeddings:
        resp = httpx.post(
            f"{self.url}/api/embed",
            json={"model": self.model, "input": list(input)},
            timeout=300,
        )
        resp.raise_for_status()
        return resp.json()["embeddings"]

    @staticmethod
    def name() -> str:
        return "ollama"

    def get_config(self) -> dict:
        return {"model": self.model, "url": self.url}

    @staticmethod
    def build_from_config(config: dict) -> "OllamaEmbedding":
        return OllamaEmbedding(**config)


def get_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(
        COLLECTION,
        embedding_function=OllamaEmbedding(),
        metadata={"hnsw:space": "cosine"},
    )
