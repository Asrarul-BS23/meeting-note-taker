"""
Entry point for the Meeting Note Taker backend.
Run from the project root:  python backend/run.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Ensure the project root is on sys.path so backend.app.* imports resolve
sys.path.insert(0, str(Path(__file__).parent.parent))

import uvicorn

from backend.app.config import settings


def main() -> None:
    uvicorn.run(
        "backend.app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
        reload_dirs=[str(Path(__file__).parent)],
    )


if __name__ == "__main__":
    main()
