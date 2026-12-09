import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

APP_NAME = "Groundwater Level Estimation Platform"
APP_VERSION = "1.0.0"
API_PREFIX = "/api"

DEFAULT_DB_PATH = DATA_DIR / "groundwater.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

RAW_CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,https://teja302006.github.io,https://groundwater-lvl.vercel.app",
)
CORS_ORIGINS = [origin.strip().rstrip("/") for origin in RAW_CORS_ORIGINS.split(",") if origin.strip()]
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX", r"https://.*\.vercel\.app")

TESTING = os.getenv("TESTING", "false").lower() in {"1", "true", "yes"}

SAMPLE_MEASUREMENTS = [
    {"time_position": 0.0, "date_time": "Day 0", "level": 10.0},
    {"time_position": 15.0, "date_time": "Day 15", "level": 12.0},
    {"time_position": 35.0, "date_time": "Day 35", "level": 15.0},
    {"time_position": 60.0, "date_time": "Day 60", "level": 19.0},
    {"time_position": 90.0, "date_time": "Day 90", "level": 24.0},
]

COMPARISON_TOLERANCE = float(os.getenv("COMPARISON_TOLERANCE", "1e-9"))
MAX_VALIDATION_POINTS = int(os.getenv("MAX_VALIDATION_POINTS", "10"))
EFFICIENCY_REPETITIONS = int(os.getenv("EFFICIENCY_REPETITIONS", "50"))
MIN_COMPARISON_POINTS = 5
