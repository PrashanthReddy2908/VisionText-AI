
import base64
import os

from anthropic import AsyncAnthropic


DEFAULT_PROMPT = """
Analyze this image carefully.

1. Describe everything clearly visible.
2. Identify important objects, people, colors and activities.
3. Extract all readable text (OCR).
4. Explain charts, tables and diagrams if present.
5. Provide useful context and explanations.

Distinguish visible facts from assumptions.
Never invent details when something is unclear.
"""


async def analyze_image(
    image_bytes: bytes,
    content_type: str,
    prompt: str | None = None,
) -> str:

    api_key = os.getenv("ANTHROPIC_API_KEY")

    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not configured.")

    allowed_types = {
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/gif",
    }

    if content_type not in allowed_types:
        raise ValueError("Unsupported image type.")

    if not image_bytes:
        raise ValueError("Uploaded image is empty.")

    base64_image = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    client = AsyncAnthropic(api_key=api_key)

    try:
        response = await client.messages.create(
            model=os.getenv(
                "ANTHROPIC_MODEL",
                "claude-sonnet-4-5",
            ),
            max_tokens=10000,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": content_type,
                                "data": base64_image,
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt or DEFAULT_PROMPT,
                        },
                    ],
                }
            ],
        )

        result = "\n".join(
            block.text
            for block in response.content
            if block.type == "text"
        )

        if not result:
            raise RuntimeError(
                "Claude returned an empty response."
            )

        return result

    finally:
        await client.close()
