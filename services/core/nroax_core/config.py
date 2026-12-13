import os
from pathlib import Path


def data_dir() -> Path:
    """Папка с данными пользователя: %APPDATA%\\Nroax на Windows."""
    custom = os.environ.get("NROAX_DATA_DIR")
    if custom:
        base = Path(custom)
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", str(Path.home()))) / "Nroax"
    else:
        base = Path.home() / ".nroax"
    base.mkdir(parents=True, exist_ok=True)
    return base
