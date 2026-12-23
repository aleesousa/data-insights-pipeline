"""
config.py — Centraliza variáveis de ambiente do pipeline.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_DIR / ".env")


# ── Banco de dados ─────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "dados"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT") or "5432",
}

# ── IA ─────────────────────────────────────────────────────────
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL") or "qwen3:8b"
OLLAMA_URL = (os.getenv("OLLAMA_URL") or "http://127.0.0.1:11434").rstrip("/")

# ── API Externa ────────────────────────────────────────────────
API_URL = os.getenv("API_URL", "https://fakestoreapi.com/products")

# ── Paths ──────────────────────────────────────────────────────
DATA_DIR = PROJECT_DIR / "data" / "raw"
DATA_RAW_PATH = DATA_DIR / "products.json"
DATA_SUMMARY_PATH = DATA_DIR / "summary.json"
