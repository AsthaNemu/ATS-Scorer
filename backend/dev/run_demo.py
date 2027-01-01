"""
Run the API without any accounts or keys:

    python -m backend.dev.run_demo

Starts local stand-ins for Supabase and Groq, then the real backend on port
8000 pointed at them. Accounts and resumes are kept in the .ats-scorer-demo
folder in your home directory; delete it to start fresh. Not for production.
"""

import os
import threading
from pathlib import Path

import uvicorn

from backend.dev import mock_services

MOCK_PORT = 8900
DATA_FOLDER = Path.home() / ".ats-scorer-demo"


def main():
    mock_services.open_store(DATA_FOLDER)
    mock_services.seed()
    mock = uvicorn.Server(uvicorn.Config(
        mock_services.app, host="127.0.0.1", port=MOCK_PORT, log_level="warning"
    ))
    threading.Thread(target=mock.run, daemon=True).start()

    # Set before backend.main is imported, so these win over any .env file.
    os.environ.update({
        "SUPABASE_URL": f"http://127.0.0.1:{MOCK_PORT}",
        "SUPABASE_PUBLISHABLE_KEY": "demo",
        "GROQ_BASE_URL": f"http://127.0.0.1:{MOCK_PORT}",
        "GROQ_API_KEY": "demo",
        "DEMO_MODE": "1",
    })
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
