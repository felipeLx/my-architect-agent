"""Settings read from .env. One place, so tools and agents agree."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:14b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "bge-m3")
OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "16384"))

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_REVIEW_MODEL = os.getenv("CLAUDE_REVIEW_MODEL", "claude-sonnet-5-5")

SQL_DIALECT = os.getenv("SQL_DIALECT", "sparksql")

KNOWLEDGE_DIR = ROOT / "knowledge"
CHROMA_DIR = ROOT / ".chroma"
# The only folder the agent may write files into and run tests from.
WORKSPACE_DIR = ROOT / "workspace"
