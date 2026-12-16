import asyncio
import os
import sys
from pathlib import Path

from .base import ModelBackend

REPO = Path(__file__).resolve().parents[4]
MAX_NEW_TOKENS = 150
TEMPERATURE, TOP_K, TOP_P = 0.8, 40, 0.95


class CongrieBackend(ModelBackend):
    """Настоящая модель Congrie. Пока это базовая модель: она ПРОДОЛЖАЕТ текст, а не отвечает на вопросы."""

    is_stub = False

    def __init__(self, model, tok, name: str, note: str):
        self.model, self.tok, self.name, self.note = model, tok, name, note
        self.bos = tok.token_to_id("<|bos|>")
        self.eos = tok.token_to_id("<|eos|>")

    @classmethod
    def load(cls) -> "CongrieBackend":
        ckpt = Path(os.environ.get("NROAX_CONGRIE_CKPT", REPO / "congrie/checkpoints/nano/best.pt"))
        tokp = Path(os.environ.get("NROAX_CONGRIE_TOKENIZER", REPO / "congrie/data/wiki_ru/tokenizer.json"))
        if not ckpt.exists():
            raise FileNotFoundError(f"нет файла модели {ckpt.name}")
        if not tokp.exists():
            raise FileNotFoundError(f"нет токенизатора {tokp.name}")
        congrie_dir = str(REPO / "congrie")
        if congrie_dir not in sys.path:
            sys.path.insert(0, congrie_dir)
        import torch
        from congrie.config import ModelConfig
        from congrie.model import Congrie
        from tokenizers import Tokenizer

        ck = torch.load(ckpt, map_location="cpu")
        model = Congrie(ModelConfig(**ck["config"]))
        model.load_state_dict(ck["model"])
        model.eval()
        tok = Tokenizer.from_file(str(tokp))
        note = (
            f"Экспериментальная, продолжает текст (шаг {ck.get('step', '?') + 1 if isinstance(ck.get('step'), int) else '?'}, "
            f"val loss {ck.get('val_loss', float('nan')):.2f})"
        )
        return cls(model, tok, "Congrie nano", note)

    def _pieces(self, prompt: str):
        import torch

        ids = [self.bos] + self.tok.encode(prompt).ids
        idx = torch.tensor([ids])
        new: list[int] = []
        prev = ""
        for t in self.model.generate_stream(idx, MAX_NEW_TOKENS, TEMPERATURE, TOP_K, TOP_P):
            if t == self.eos:
                break
            new.append(t)
            text = self.tok.decode(new)
            if text.endswith("\ufffd"):  # символ ещё не дособран из байтов
                continue
            piece, prev = text[len(prev):], text
            if piece:
                yield piece

    async def generate_stream(self, messages):
        prompt = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        it = self._pieces(prompt)
        done = object()
        while True:
            piece = await asyncio.to_thread(next, it, done)  # тяжёлый расчёт не блокирует сервер
            if piece is done:
                break
            yield piece
