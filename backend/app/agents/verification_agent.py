
from typing import Any

from ..ai_providers import get_provider


class VerificationAgent:
    """
    Reviews image-analysis results for consistency,
    unsupported claims and missing information.
    """

    def __init__(self, provider: str = "ollama"):
        self.provider = provider.strip().lower()
        self.ai_provider = get_provider(self.provider)

    async def verify(
        self,
        image_bytes: bytes,
        content_type: str,
        analysis_results: dict[str, Any],
    ) -> dict[str, Any]:

        prompt = f"""
        Verify the following image-analysis results against
        the original uploaded image.

        ANALYSIS RESULTS:
        {analysis_results}

        Check the following:
        1. Are the described objects actually visible?
        2. Are extracted text and numbers supported by the image?
        3. Are there contradictions between findings?
        4. Are any claims uncertain or unsupported?
        5. What important information may be missing?

        Return:
        - Verified findings
        - Potential errors
        - Uncertain information
        - Recommended corrections

        Never invent information.
        """

        result = await self.ai_provider.analyze_image(
            image_bytes=image_bytes,
            content_type=content_type,
            prompt=prompt,
        )

        return {
            "agent": "verification",
            "provider": self.provider,
            "verification": result,
            "status": "completed",
        }
