from typing import Any

class CoordinatorAgent:
    """
    Plans the VisionText AI image-analysis workflow
    using both user instructions and visual findings.
    """

    def __init__(self, provider: str = "ollama"):
        provider = provider.strip().lower()

        if provider not in ("ollama", "claude", "openai"):
            raise ValueError(
                "Supported providers are Ollama, Claude, and OpenAI."
            )

        self.provider = provider

    def create_agent(
        self,
        prompt: str = "",
        image_context: str = "",
    ) -> dict[str, Any]:

        user_prompt = prompt.lower()
        visual_context = image_context.lower()

        combined_context = f"{user_prompt} {visual_context}"

        ocr_keywords = (
            "text", "read", "extract", "ocr",
            "written", "words", "document",
            "screenshot", "letter", "receipt",
            "invoice", "paragraph", "label",
            "sign", "handwriting", "everything",
        )

        data_keywords = (
            "chart", "graph", "table", "diagram",
            "statistics", "data", "numbers",
            "spreadsheet", "dashboard", "trend",
            "sales", "percentage", "comparison",
            "bar chart", "pie chart", "line chart",
        )

        ocr_enabled = any(
            keyword in combined_context
            for keyword in ocr_keywords
        )

        data_enabled = any(
            keyword in combined_context
            for keyword in data_keywords
        )

        return {
            "provider": self.provider,
            "routing_method": "hybrid",
            "agents": {
                "vision": True,
                "ocr": ocr_enabled,
                "data": data_enabled,
                "verification": True,
                "report": True,
            },
            "status": "plan_created",
        }

    def get_status(self) -> dict[str, Any]:
        return {
            "agent": "coordinator",
            "provider": self.provider,
            "status": "ready",
        }
