
from . import claude_provider, ollama_provider,openai_provider


def get_provider(provider_name: str):
    """Return the selected AI provider."""

    provider_name = provider_name.strip().lower()

    providers = {
        "claude": claude_provider,
        "ollama": ollama_provider,
        "openai": openai_provider,
    }

    if provider_name not in providers:
        raise ValueError(
            f"Unsupported AI provider: {provider_name}. "
            "Choose 'ollama', 'claude', or 'openai'."
        )

    return providers[provider_name]
