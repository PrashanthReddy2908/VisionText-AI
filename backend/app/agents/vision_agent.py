
from typing import Any

from ..ai_providers import get_provider


class VisionAgent:
    """
    Understands images and generates visual descriptions
    using the selected AI provider.
    """

    def __init__(self, provider: str = "ollama"):
        self.provider = provider.strip().lower()
        self.ai_provider = get_provider(self.provider)

    async def analyze(
        self,
        image_bytes: bytes,
        content_type: str,
        prompt: str | None = None,
    ) -> dict[str, Any]:

        analysis_prompt = prompt or (
            "Describe this image in detail. "
            "Identify the objects, people, scene, "
            "activities, colors, and visual context. "
            "Do not guess details that cannot be verified."
        )

        result = await self.ai_provider.analyze_image(
            image_bytes=image_bytes,
            content_type=content_type,
            prompt=analysis_prompt,
        )

        return {
            "agent": "vision",
            "provider": self.provider,
            "result": result,
            "status": "completed",
        }
