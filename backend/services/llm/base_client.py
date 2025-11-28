from abc import ABC, abstractmethod


class LLMClient(ABC):
    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 512) -> str:
        """
        Generate a text completion for a given prompt.
        Implementations MUST NOT alter numeric scores or IDs –
        they only produce narrative text.
        """
        raise NotImplementedError
