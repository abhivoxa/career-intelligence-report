from typing import List

from backend.core.config.settings import settings
from backend.services.llm.base_client import LLMClient
from backend.services.llm.openai_client import OpenAILLMClient
from backend.services.llm.gemini_client import GeminiLLMClient
from backend.services.llm.anthropic_client import AnthropicLLMClient


def get_llm_clients_in_priority() -> List[LLMClient]:
    """
    Returns a list of instantiated LLM clients based on LLM_PROVIDER_PRIORITY.
    Example: 'openai,gemini,anthropic'

    If a provider is misconfigured (missing API key), it is skipped.
    If none are available, returns an empty list (caller should fall back to mock).
    """
    priority = (settings.LLM_PROVIDER_PRIORITY or "").lower().split(",")
    clients: List[LLMClient] = []

    for provider in [p.strip() for p in priority if p.strip()]:
        try:
            if provider == "openai" and settings.OPENAI_API_KEY:
                clients.append(OpenAILLMClient())
                print(f"[LLM] SUCCESS: Initialized {provider} client.")
            elif provider == "gemini" and settings.GEMINI_API_KEY:
                clients.append(GeminiLLMClient())
                print(f"[LLM] SUCCESS: Initialized {provider} client.")
            elif provider in ("anthropic", "claude") and settings.ANTHROPIC_API_KEY:
                clients.append(AnthropicLLMClient())
                print(f"[LLM] SUCCESS: Initialized {provider} client.")
        except Exception as e:
            # Misconfiguration of one provider should not break others
            print(f"[LLM] Failed to init provider {provider}: {e}")

    return clients
