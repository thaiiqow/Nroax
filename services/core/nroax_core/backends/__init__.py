from .base import ModelBackend
from .dev_stub import DevStubBackend


def get_backend() -> ModelBackend:
    """Единственное место, где выбирается модель. Позже здесь появится Congrie."""
    return DevStubBackend()
