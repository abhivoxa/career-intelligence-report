from anthropic import Anthropic

from backend.core.config.settings import settings
from backend.services.llm.base_client import LLMClient


class AnthropicLLMClient(LLMClient):
    def __init__(self) -> None:
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY is not set")
        self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        response = self.client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            temperature=0.7,
            messages=[
                {"role": "system", "content": "You are an expert leadership coach."},
                {"role": "user", "content": prompt},
            ],
        )
        # Anthropic returns a list of content blocks; we concatenate the text blocks
        text_parts = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
        return " ".join(text_parts).strip()
