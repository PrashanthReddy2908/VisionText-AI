
from typing import Any

from .ai_providers import get_provider
from .agents.coordinator import CoordinatorAgent
from .agents.vision_agent import VisionAgent
from .agents.ocr_agent import OCRAgent
from .agents.data_agent import DataAgent
from .agents.verification_agent import VerificationAgent
from .agents.report_agent import ReportAgent


async def analyze_uploaded_image(
    image_bytes: bytes,
    content_type: str,
    prompt: str | None = None,
    provider: str = "ollama",
) -> dict[str, Any]:

    provider = provider.strip().lower()

    # 1. Initialize the coordinator
    coordinator = CoordinatorAgent(provider=provider)

    ocr_result = None
    data_result = None

    # 2. Perform initial vision analysis
    if provider == "ollama":

        ollama = get_provider("ollama")

        combined = await ollama.analyze_image_comprehensive(
            image_bytes=image_bytes,
            content_type=content_type,
            prompt=prompt,
        )

        vision_result = {
            "agent": "vision",
            "provider": provider,
            "result": combined["image_understanding"],
            "status": "completed",
        }

        # Use visual findings to determine agent selection
        image_context = combined["image_understanding"]

    else:

        vision_agent = VisionAgent(provider=provider)

        vision_result = await vision_agent.analyze(
            image_bytes=image_bytes,
            content_type=content_type,
            prompt=prompt,
        )

        image_context = str(vision_result.get("result", ""))

    # 3. Hybrid routing: prompt + visual findings
    plan = coordinator.create_agent(
        prompt=prompt or "",
        image_context=image_context,
    )

    enabled_agents = plan["agents"]

    # 4. Collect specialist results
    if provider == "ollama":

        if enabled_agents["ocr"]:
            ocr_result = {
                "agent": "ocr",
                "provider": provider,
                "extracted_text": combined["extracted_text"],
                "status": "completed",
            }

        if enabled_agents["data"]:
            data_result = {
                "agent": "data",
                "provider": provider,
                "analysis": combined["data_analysis"],
                "status": "completed",
            }

    else:

        if enabled_agents["ocr"]:
            ocr_agent = OCRAgent(provider=provider)

            ocr_result = await ocr_agent.extract_text(
                image_bytes=image_bytes,
                content_type=content_type,
            )

        if enabled_agents["data"]:
            data_agent = DataAgent(provider=provider)

            data_result = await data_agent.analyze_data(
                image_bytes=image_bytes,
                content_type=content_type,
            )

    # 5. Prepare findings for verification
    findings = {
        "vision": vision_result,
        "ocr": ocr_result,
        "data": data_result,
    }

    # 6. Verify findings against the original image
    verification_agent = VerificationAgent(provider=provider)

    verification_result = await verification_agent.verify(
        image_bytes=image_bytes,
        content_type=content_type,
        analysis_results=findings,
    )

    # 7. Generate final report
    report_agent = ReportAgent()

    report = report_agent.generate_report(
        vision_result=vision_result,
        ocr_result=ocr_result,
        data_result=data_result,
        verification_result=verification_result,
    )

    return {
        "provider": provider,
        "agent_plan": plan,
        "report": report,
        "status": "completed",
    }
