"""Спільні налаштування проєкту."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
DOCS_DIR = DATA_DIR / "docs"
CHUNKS_PATH = DATA_DIR / os.getenv("CHUNKS_FILE", "chunks.jsonl")
CHROMA_DIR = str(DATA_DIR / "chroma")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "gemma3:4b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")

COLLECTION = os.getenv("COLLECTION", "owasp_cheatsheets")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))
TOP_K = int(os.getenv("TOP_K", "6"))
MIN_SIMILARITY = float(os.getenv("MIN_SIMILARITY", "0.5416"))
