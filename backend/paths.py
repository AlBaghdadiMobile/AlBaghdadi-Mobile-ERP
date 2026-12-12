from __future__ import annotations
import os, sys
from pathlib import Path


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)).resolve()
    return Path(__file__).resolve().parents[1]


def data_root() -> Path:
    override = os.environ.get("BAGHDADI_DATA_DIR")
    if override:
        root = Path(override).expanduser().resolve()
    elif os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "معرض البغدادي"
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / "معرض البغدادي"
    for name in ("backups", "exports", "logs", "documents"):
        (root / name).mkdir(parents=True, exist_ok=True)
    return root


def database_path() -> Path:
    return data_root() / "baghdadi_erp.sqlite3"
