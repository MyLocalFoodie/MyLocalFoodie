"""Sign-in, password and error pages: one shared look, and they work without being signed in."""
import re
from pathlib import Path

import pytest
from flask import render_template

from app import create_app

ROOT = Path(__file__).parents[1]
PAGES = ["index.html", "settings/account_settings.html", "errors/403.html", "errors/404.html", "errors/500.html"]


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def client(app):
    return app.test_client()


def source(name):
    return (ROOT / "templates" / name).read_text(encoding="utf-8")


def main(page):
    return re.search(r"<main.*</main>", page, re.S)[0]


@pytest.mark.parametrize("name", PAGES)
def test_pages_share_one_layout_with_no_styles_of_their_own(name):
    text = source(name)
    assert text.startswith('{% extends "base/simple.html" %}')
    assert "<style" not in text and "style=" not in text


def test_the_layout_brings_nothing_in_from_other_sites():
    assert "http" not in source("base/simple.html")


def test_the_theme_is_set_before_the_page_shows():
    head = source("base/simple.html").split("</head>")[0]
    assert head.index("theme_pref.js") < head.index("stylesheet")


@pytest.mark.parametrize("url,status", [("/", 200), ("/auth/login", 200), ("/auth/recover", 200), ("/no-such-page", 404)])
def test_signed_out_people_get_the_page_with_one_logo(client, url, status):
    response = client.get(url)
    page = response.get_data(as_text=True)
    assert response.status_code == status
    assert page.count("app-logo") == 1 and page.count("<h1") == 1


def test_sign_in_fields_have_labels_that_stay_visible(client):
    page = main(client.get("/").get_data(as_text=True))
    for name in ("user_id", "password"):
        field = re.search(rf'<input[^>]*name="{name}"[^>]*>', page)[0]
        field_id = re.search(r'\bid="([^"]+)"', field)[1]
        assert f'<label for="{field_id}">' in page


def test_sign_in_keeps_what_its_scripts_look_for(client):
    page = client.get("/").get_data(as_text=True)
    for name in ("login-form", "password", "toggle-password", "login-errors", "google-signin-btn", "loading-overlay"):
        assert page.count(f'id="{name}"') == 1
    assert 'name="csrf-token"' in page


def test_a_failed_sign_in_without_scripts_says_why(client):
    page = client.post("/auth/login", data={"user_id": "", "password": ""}, follow_redirects=True).get_data(as_text=True)
    alert = re.search(r'<div[^>]*id="login-errors"[^>]*>.*?</div>', page, re.S)[0]
    assert "User ID and password are required." in alert and "hidden" not in alert


def test_there_is_no_error_box_until_something_goes_wrong(client):
    assert re.search(r'id="login-errors"[^>]*hidden', client.get("/").get_data(as_text=True))


@pytest.mark.parametrize("code", [403, 404, 500])
def test_error_pages_say_what_happened_and_lead_home(app, code):
    with app.test_request_context("/somewhere"):
        page = main(render_template(f"errors/{code}.html", error="secret detail"))
    assert 'href="/"' in page
    assert "secret detail" not in page
    assert "javascript:" not in page  # blocked by the security rules, so the link did nothing
