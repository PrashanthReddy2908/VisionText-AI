
import base64
import json

import httpx

OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen2.5vl:3b"

def _encode_image(image_bytes: bytes, content_type: str) -> str:
    if not image_bytes:
        raise ValueError("Image data is empty.")

    supported_types = {
        "image/jpeg",
        "image/png",
        "image/webp",
    }

    if content_type not in supported_types:
        raise ValueError(f"Unsupported image type: {content_type}")

    return base64.b64encode(image_bytes).decode("utf-8")


async def analyze_image(
    image_bytes: bytes,
    content_type: str,
    prompt: str | None = None,
) -> str:
    """Analyze an image using the local Ollama vision model."""

    image_base64 = _encode_image(image_bytes, content_type)

    user_prompt = prompt or (
        "Describe this image in detail and identify its important contents."
    )

    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "messages": [
            {
                "role": "user",
                "content": user_prompt,
                "images": [image_base64],
            }
        ],
    }

    timeout = httpx.Timeout(240.0, connect=10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{OLLAMA_URL}/api/chat",
            json=payload,
        )
        response.raise_for_status()

        result = response.json()
        answer = result.get("message", {}).get("content", "")

        if not answer:
            raise RuntimeError("Ollama returned an empty analysis response.")

        return answer.strip()


async def analyze_image_comprehensive(
    image_bytes: bytes,
    content_type: str,
    prompt: str | None = None,
) -> dict:
    """
    Run Vision, OCR and Data analysis in one model request.
    The model must return a JSON object.
    """

    image_base64 = _encode_image(image_bytes, content_type)

    user_instructions = prompt or "Analyze the uploaded image."

    analysis_prompt = f"""
You are the combined Vision, OCR and Data analysis system
for VisionText AI.

Analyze the supplied image carefully.

USER REQUEST:
{user_instructions}

Return one valid JSON object with exactly these three keys:

{{
  "image_understanding": "Detailed description of visible objects,
  people, scene, activities, colors and visual context.",
  "extracted_text": "All readable text in original reading order.
  If no readable text is present, say: No readable text found.
  Mark genuinely unreadable portions as [unclear].",
  "data_analysis": "Describe charts, graphs, tables, diagrams,
  labels and numerical values if present. Explain supported
  patterns and trends. If none are present, say:
  No charts, tables, graphs, or numerical data detected."
}}

IMPORTANT:
- Return JSON only, with no Markdown fences.
- Do not invent objects, text, numbers or labels.
- Distinguish what is visible from what is uncertain.
- Keep the three sections focused on their specific tasks.
- Preserve extracted wording as accurately as possible.
"""

    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.1,
        },
        "messages": [
            {
                "role": "user",
                "content": analysis_prompt,
                "images": [image_base64],
            }
        ],
    }

    timeout = httpx.Timeout(
        timeout=600.0,
        connect=15.0,
        read=600.0,
        write=60.0,
        pool=15.0,
    )

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{OLLAMA_URL}/api/chat",
            json=payload,
        )
        response.raise_for_status()

        result = response.json()
        answer = result.get("message", {}).get("content", "")

        if not answer:
            raise RuntimeError(
                "Ollama returned an empty comprehensive analysis."
            )

    try:
        parsed = json.loads(answer)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Ollama did not return valid JSON for comprehensive analysis."
        ) from exc

    required_fields = (
        "image_understanding",
        "extracted_text",
        "data_analysis",
    )

    for field in required_fields:
        value = parsed.get(field)

        if not isinstance(value, str) or not value.strip():
            raise RuntimeError(
                f"Ollama returned a missing or invalid '{field}' result."
            )

    return {
        field: parsed[field].strip()
        for field in required_fields
    }
