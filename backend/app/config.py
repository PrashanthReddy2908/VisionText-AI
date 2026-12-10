from pathlib import Path
import os
from dotenv import load_dotenv

# locate the project root directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# load environment variables from the project root
load_dotenv(PROJECT_ROOT/ ".env")

# Session security
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")

if not SESSION_SECRET_KEY:
    raise RuntimeError(
        "SESSION_SECRET_KEY is missing from the project .env file."
    )

# Applications Settings
APP_NAME = "VisionText AI"
APP_VERSION = "1.0.0"

# Image upload setttings
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 *1024

ALLOWED_IMAGE_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp"
}

# IMAGE STORAGE LOCATION

UPLOAD_DIR = PROJECT_ROOT / "backend" / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok = True)