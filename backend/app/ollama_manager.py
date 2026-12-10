
import asyncio
import os
import shutil
import subprocess
from pathlib import Path

import httpx


OLLAMA_URL = "http://localhost:11434"
OLLAMA_READY_TIMEOUT = 45


def find_ollama_executable() -> str | None:
    """Find the Ollama executable on Windows."""

    # First check whether Ollama is available in PATH.
    executable = shutil.which("ollama")

    if executable:
        return executable

    # Check common Windows installation locations.
    local_app_data = os.getenv("LOCALAPPDATA")

    candidates = []

    if local_app_data:
        candidates.append(
            Path(local_app_data) / "Programs" / "Ollama" / "ollama.exe"
        )

    candidates.append(
        Path("C:/Program Files/Ollama/ollama.exe")
    )

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    return None


async def is_ollama_running() -> bool:
    """Check whether the local Ollama API is responding."""

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(3.0)
        ) as client:
            response = await client.get(
                f"{OLLAMA_URL}/api/tags"
            )
            response.raise_for_status()
            return True

    except (httpx.HTTPError, OSError):
        return False


async def ensure_ollama_running() -> None:
    """Start Ollama in the background if it is not already running."""

    # Avoid starting a second Ollama server.
    if await is_ollama_running():
        print("Ollama is already running.")
        return

    executable = find_ollama_executable()

    if not executable:
        raise RuntimeError(
            "Ollama executable was not found. "
            "Install Ollama or add its installation folder to PATH."
        )

    print("Ollama is not running. Starting Ollama automatically...")

    try:
        subprocess.Popen(
            [executable, "serve"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0,
            ),
            close_fds=True,
        )

    except OSError as exc:
        raise RuntimeError(
            f"Could not start Ollama: {exc}"
        ) from exc

    # Wait for the Ollama API to become available.
    for _ in range(OLLAMA_READY_TIMEOUT):
        if await is_ollama_running():
            print("Ollama started successfully.")
            return

        await asyncio.sleep(1)

    raise RuntimeError(
        "Ollama did not become ready within "
        f"{OLLAMA_READY_TIMEOUT} seconds. "
        "Check whether Ollama is installed and can start."
    )
