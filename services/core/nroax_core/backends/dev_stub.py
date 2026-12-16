import asyncio

from .base import ModelBackend


class DevStubBackend(ModelBackend):
    """ЗАГЛУШКА. Это не Congrie и не языковая модель."""

    name = "Dev Stub"
    is_stub = True
    note = "Временная заглушка, не языковая модель"

    async def generate_stream(self, messages):
        last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        short = last if len(last) <= 80 else last[:80] + "…"
        text = f"Заглушка получила: «{short}». Congrie ещё не подключена."
        for ch in text:
            await asyncio.sleep(0.01)
            yield ch
