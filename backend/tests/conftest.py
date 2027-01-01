"""
The API runs for real here; only Supabase, Groq and the embedding model are
replaced by local stand-ins, so the tests need no network, keys or models.
"""

import os
import socket
import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

from backend.dev import mock_services
from backend.tests.fakes import FakeEmbedder

with socket.socket() as _sock:
    _sock.bind(("127.0.0.1", 0))
    PORT = _sock.getsockname()[1]

# Must be set before backend.core.config is imported.
os.environ.update({
    "SUPABASE_URL": f"http://127.0.0.1:{PORT}",
    "SUPABASE_PUBLISHABLE_KEY": "test",
    "GROQ_BASE_URL": f"http://127.0.0.1:{PORT}",
    "GROQ_API_KEY": "test",
})


@pytest.fixture(scope="session", autouse=True)
def mock_server():
    server = uvicorn.Server(uvicorn.Config(
        mock_services.app, host="127.0.0.1", port=PORT, log_level="warning"
    ))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started:
        assert time.time() < deadline, "mock server did not start"
        time.sleep(0.02)
    yield
    server.should_exit = True
    thread.join(5)


@pytest.fixture(autouse=True)
def clean_data():
    for store in (
        mock_services.users, mock_services.tokens, mock_services.refresh_tokens,
        mock_services.tables, mock_services.files,
    ):
        store.clear()


@pytest.fixture
def client():
    from backend.main import app

    # Not used as a context manager, so startup does not load the real models.
    app.state.nlp = object()
    app.state.embedder = FakeEmbedder()
    return TestClient(app)


@pytest.fixture
def sign_in(client):
    def _sign_in(email):
        response = client.post(
            "/api/auth/signup", json={"email": email, "password": "test-password"}
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _sign_in


@pytest.fixture
def alice(sign_in):
    return sign_in("alice@example.com")


@pytest.fixture
def bob(sign_in):
    return sign_in("bob@example.com")
