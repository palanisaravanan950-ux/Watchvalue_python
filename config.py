"""Central configuration for WATCHVALUE.

Database credentials are read from environment variables so nothing sensitive
is hardcoded in the application. Edit the defaults below or export the
WV_DB_* variables before running the app.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# ---- MySQL -----------------------------------------------------------------
DB_NAME = os.getenv("WV_DB_NAME", "watchvalue_db")
DB_CONFIG = {
    "host": os.getenv("WV_DB_HOST", "localhost"),
    "port": int(os.getenv("WV_DB_PORT", "3306")),
    "user": os.getenv("WV_DB_USER", "root"),
    "password": os.getenv("WV_DB_PASSWORD", ""),   # <- put your MySQL password here or in WV_DB_PASSWORD
}
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"

# ---- Application -----------------------------------------------------------
APP_NAME = "WATCHVALUE"
APP_TAGLINE = "Intelligent Watch Resale Price Estimation"
CURRENCY_SYMBOL = "\u20b9"          # INR
LOGO_PATH = BASE_DIR / "assets" / "logo.png"
UPLOAD_DIR = BASE_DIR / "assets" / "watch_images"

# ---- Validation limits -----------------------------------------------------
MIN_PRICE = 100.0
MAX_PRICE = 10_000_000.0            # 1 crore
EARLIEST_PURCHASE_DATE = "1980-01-01"
MAX_UPLOAD_MB = 5
ALLOWED_IMAGE_TYPES = ["png", "jpg", "jpeg", "webp"]

# ---- Default admin (created on first run; change it in Admin > Account) ----
DEFAULT_ADMIN_USERNAME = os.getenv("WV_ADMIN_USER", "admin")
DEFAULT_ADMIN_PASSWORD = os.getenv("WV_ADMIN_PASSWORD", "admin123")

CATEGORIES = ["Analog", "Digital", "Smartwatch", "Automatic"]
CONDITIONS = ["Excellent", "Good", "Fair", "Poor"]
