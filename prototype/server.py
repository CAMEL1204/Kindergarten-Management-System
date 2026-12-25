"""Chạy hệ thống quản lý mầm non (API SQLite + prototype) trên máy cục bộ.

python prototype/server.py [--port 8000] [--config config/appsettings.json] [--day 2026-10-12] [--time 16:15]
"""
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.presentation.http_server import main

if __name__ == "__main__":
    sys.exit(main())
