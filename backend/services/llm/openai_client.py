from openai import OpenAI

from backend.core.config.settings import settings
from backend.services.llm.base_client import LLMClient


class OpenAILLMClient(LLMClient):
    def __init__(self) -> None:
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set")
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        response = self.client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert career and leadership coach. "
                        "You ONLY write narrative explanations and summaries. "
                        "You MUST NOT invent or change any numeric scores, IDs, or classifications. "
                        "You must stay consistent with the structured data provided."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()
