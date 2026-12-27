"""The Google page: what it's given, and what the browser is allowed to reach."""
import pytest

from app import create_app
from app.config.auth.google_oauth_config import GoogleOAuthConfig


@pytest.fixture(scope="module")
def client():
    return create_app("testing").test_client()


def test_page_gets_what_google_needs(client, monkeypatch):
    monkeypatch.setattr(GoogleOAuthConfig, "GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setattr(GoogleOAuthConfig, "GOOGLE_CLIENT_SECRET", "test-secret")
    page = client.get("/google")
    assert page.status_code == 200
    assert 'data-client-id="test-client"' in page.text and "test-secret" not in page.text
    for name, scope in (("calendar", "calendar"), ("gmail", "gmail.readonly"), ("tasks", "tasks")):
        assert f'data-{name}-scope="https://www.googleapis.com/auth/{scope}"' in page.text
    connect = next(p for p in page.headers["Content-Security-Policy"].split(";") if "connect-src" in p)
    for host in ("www", "gmail", "tasks"):
        assert f"https://{host}.googleapis.com" in connect


def test_page_without_a_client_id(client, monkeypatch):
    monkeypatch.setattr(GoogleOAuthConfig, "GOOGLE_CLIENT_ID", None)
    assert 'data-client-id=""' in client.get("/google").text
