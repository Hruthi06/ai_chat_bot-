"""Entry point for the Automated Reasoning Chatbot desktop application."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure package imports work when launched directly via `python main.py`
APP_ROOT = Path(__file__).resolve().parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from interface.chatbot_gui import launch_gui  # noqa: E402


if __name__ == "__main__":
    launch_gui()
