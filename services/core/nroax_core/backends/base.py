from abc import ABC, abstractmethod
from typing import AsyncIterator


class ModelBackend(ABC):
    name: str
    is_stub: bool
    note: str = ""

    @abstractmethod
    def generate_stream(self, messages: list[dict]) -> AsyncIterator[str]:
        """messages: [{"role": "user"|"assistant", "content": str}, ...]. Отдаёт текст по кусочкам."""
