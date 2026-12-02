from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()

APP_NAME = "PhishShield AI"
APP_VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent.parent

STORAGE_DIR = BASE_DIR / "storage"
DATABASE_DIR = BASE_DIR / "database"

REPORTS_DIR = STORAGE_DIR / "reports"
MODELS_DIR = STORAGE_DIR / "models"
CACHE_DIR = STORAGE_DIR / "cache"

for directory in (
    STORAGE_DIR,
    DATABASE_DIR,
    REPORTS_DIR,
    MODELS_DIR,
    CACHE_DIR,
):
    directory.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(DATABASE_DIR / 'phishshield.db').as_posix()}",
)

DEFAULT_CONTENT_RETENTION_DAYS = 30

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b",
)