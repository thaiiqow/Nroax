import logging
import os
from functools import lru_cache

from .base import ModelBackend
from .dev_stub import DevStubBackend

log = logging.getLogger("nroax.backends")


@lru_cache(maxsize=1)
def get_backend() -> ModelBackend:
    """Единственное место, где выбирается модель.

    NROAX_BACKEND=stub — принудительно заглушка. Иначе пробуем загрузить Congrie,
    а если не получилось — честно работаем на заглушке и пишем причину в note.
    """
    if os.environ.get("NROAX_BACKEND", "auto") == "stub":
        return DevStubBackend()
    try:
        from .congrie_backend import CongrieBackend

        return CongrieBackend.load()
    except Exception as exc:
        log.warning("Congrie не загружена (%s), используется Dev Stub", exc)
        stub = DevStubBackend()
        stub.note = f"Заглушка. Congrie не загружена: {str(exc)[:160]}"
        return stub
