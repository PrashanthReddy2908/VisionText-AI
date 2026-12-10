
from typing import Any

from ..ai_providers import get_provider


class DataAgent:
    """
    Analyzes charts, graphs, tables and numerical
    information found in images.
    """

    def __init__(self, provider: str = "ollama"):
        self.provider = provider.strip().lower()
        self.ai_provider = get_provider(self.provider)

    async def analyze_data(
        self,
        image_bytes: bytes,
        content_type: str,
    ) -> dict[str, Any]:

        prompt = """
        Analyze the data and visual information in this image.

        Instructions:
        1. Identify charts, graphs, tables and diagrams.
        2. Extract visible numerical values and labels.
        3. Explain trends and comparisons.
        4. Identify important patterns.
        5. Explain what the data represents.
        6. Do not invent missing values.
        7. Mention uncertainty when information is unclear.

        Present the findings in a clear, structured format.
        """

        result = await self.ai_provider.analyze_image(
            image_bytes=image_bytes,
            content_type=content_type,
            prompt=prompt,
        )

        return {
            "agent": "data",
            "provider": self.provider,
            "analysis": result,
            "status": "completed",
        }
