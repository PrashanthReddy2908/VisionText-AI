
from typing import Any

from ..ai_providers import get_provider


class OCRAgent:
    """
    Extracts readable text from images using the selected AI provider.
    """

    def __init__(self, provider: str = "ollama"):
        self.provider = provider.strip().lower()
        self.ai_provider = get_provider(self.provider)

    async def extract_text(
        self,
        image_bytes: bytes,
        content_type: str,
    ) -> dict[str, Any]:

        prompt = """
        Extract all readable text from this image.

        Instructions:
        1. Preserve the original wording.
        2. Maintain the reading order.
        3. Preserve headings, paragraphs and lists.
        4. Identify tables where possible.
        5. Do not invent missing or unclear words.
        6. Mark unreadable portions as [unclear].
        7. Return only the extracted text and a short note
           if no readable text is present.
        """

        result = await self.ai_provider.analyze_image(
            image_bytes=image_bytes,
            content_type=content_type,
            prompt=prompt,
        )

        return {
            "agent": "ocr",
            "provider": self.provider,
            "extracted_text": result,
            "status": "completed",
        }
