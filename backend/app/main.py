from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import APP_NAME, APP_VERSION, UPLOAD_DIR, SESSION_SECRET_KEY
from .routes import router
from .database import initialize_database

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]

app = FastAPI(
    title = APP_NAME,
    version= APP_VERSION,
    description = "AI-powered Image Understanding and Analysis Platform",
)
from starlette.middleware.sessions import SessionMiddleware
from .ollama_manager import ensure_ollama_running

# Secure signed session cookie
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="visiontext_session",
    max_age=60 * 60 * 8,  # 8 hours
    same_site="lax",
    https_only=False,  # Local development over HTTP
)


# Initialize database tables
@app.on_event("startup")
async def startup():
    initialize_database()
    try:
        await ensure_ollama_running()
    except RuntimeError as error:
        print(f"Ollama unavailable: {error}")

# Serve uploaded images
app.mount(
    "/uploads",
    StaticFiles(directory = UPLOAD_DIR),
    name = "uploads"
)


# Register API routes after website routes
app.include_router(router)