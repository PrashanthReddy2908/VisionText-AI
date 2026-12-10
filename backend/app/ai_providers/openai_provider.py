
import base64
import os

from openai import AsyncOpenAI


DEFAULT_PROMPT = """
Analyze this image carefully.

Provide:
1. A clear description of what is visible.
2. Important objects, people, colors, and activities.
3. Any readable text in the image (OCR).
4. Charts, tables, or diagrams, if present.
5. Relevant context and explanations.

Clearly distinguish visible facts from assumptions.
If something is unclear, say so instead of guessing.
"""


async def analyze_image(
    image_bytes: bytes,
    content_type: str,
    prompt: str | None = None,
) -> str:
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured.")

    allowed_types = {
        "image/jpeg",
        "image/png",
        "image/webp",
    }

    if content_type not in allowed_types:
        raise ValueError("Unsupported image type.")

    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    base64_image = base64.b64encode(image_bytes).decode("utf-8")
    image_data_url = f"data:{content_type};base64,{base64_image}"

    client = AsyncOpenAI(api_key=api_key)

    try:
        response = await client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": prompt or DEFAULT_PROMPT,
                        },
                        {
                            "type": "input_image",
                            "image_url": image_data_url,
                            "detail": "high",
                        },
                    ],
                }
            ],
        )

        result = response.output_text

        if not result:
            raise RuntimeError("OpenAI returned an empty response.")

        return result

    finally:
        await client.close()
