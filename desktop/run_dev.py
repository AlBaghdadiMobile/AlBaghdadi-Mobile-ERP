from __future__ import annotations
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn
from backend.api import application
if __name__ == "__main__":
    os.environ.setdefault("BAGHDADI_DATA_DIR", str(Path(__file__).resolve().parents[1] / "local-data"))
    uvicorn.run(application, host="127.0.0.1", port=18080, reload=False, log_level="info")
