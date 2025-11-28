import google.generativeai as genai

from backend.core.config.settings import settings
from backend.services.llm.base_client import LLMClient


class GeminiLLMClient(LLMClient):
    def __init__(self) -> None:
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is not set")
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(settings.GEMINI_MODEL)

    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        response = self.model.generate_content(
            prompt,
            generation_config={
                "max_output_tokens": max_tokens,
                "temperature": 0.7,
            },
        )

        # Defensive handling: no candidates / safety block
        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            raise RuntimeError("Gemini returned no candidates (possibly safety-blocked).")

        cand = candidates[0]
        finish_reason = getattr(cand, "finish_reason", None)

        # Gemini uses a finish_reason enum; if it's SAFETY or similar, bail out
        # rather than trying to access text.
        if str(finish_reason).upper().endswith("SAFETY") or finish_reason in (2, "SAFETY"):
            raise RuntimeError(f"Gemini blocked content for safety (finish_reason={finish_reason}).")

        # Extract text from parts manually instead of response.text
        content = getattr(cand, "content", None)
        parts = getattr(content, "parts", []) if content else []

        texts = []
        for p in parts:
            # Newer google-genai uses p.text; older may use p.as_dict()
            if hasattr(p, "text"):
                texts.append(p.text)
            else:
                d = getattr(p, "to_dict", lambda: {})()
                t = d.get("text")
                if t:
                    texts.append(t)

        full_text = " ".join([t for t in texts if t]).strip()
        if not full_text:
            raise RuntimeError("Gemini returned empty content.")

        return full_text
