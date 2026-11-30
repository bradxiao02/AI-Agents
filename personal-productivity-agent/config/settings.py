
import os
from pathlib import Path

# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

APP_NAME = "Personal Productivity Agent"
APP_VERSION = "1.0.0"

# ==========================================
# DIRECTORY CONFIGURATION
# ==========================================

DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"

DATA_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DATABASE_PATH = Path(
    os.getenv(
        "PRODUCTIVITY_DB_PATH",
        str(DATA_DIR / "productivity.db")
    )
)

# ==========================================
# AI CONFIGURATION
# ==========================================

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b"
)

AI_TIMEOUT = 300

# ==========================================
# INTERFACE CONFIGURATION
# ==========================================

DEFAULT_THEME = "dark"

AVAILABLE_THEMES = ["dark", "light"]

DEFAULT_PRIORITY = "Medium"

# ==========================================
# PRODUCTIVITY CONFIGURATION
# ==========================================

DEFAULT_WORK_START = "08:00"
DEFAULT_WORK_END = "17:00"

DEFAULT_WORKING_DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday"
]
