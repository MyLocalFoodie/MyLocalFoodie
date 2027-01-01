"""Everything about dark mode follows one setting: the .dark class that theme_pref.js sets."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
LAYOUTS = ["home.html", "base/main.html", "base/dashboard_base.html", "base/resources_base.html"]


def template(name):
    return (ROOT / "templates" / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", [*LAYOUTS, "errors/404.html", "errors/500.html"])
def test_the_theme_is_set_before_the_page_shows(name):
    head = template(name).split("</head>")[0]
    script = re.search(r"<script[^>]*js/ui/theme_pref\.js[^>]*>", head)
    assert script and "defer" not in script[0] and "async" not in script[0]
    assert script.start() < head.index("stylesheet")


@pytest.mark.parametrize("name", LAYOUTS)
def test_every_layout_has_one_switch(name):
    assert template(name).count("components/_app_header.html") == 1
    assert template("components/_app_header.html").count("components/_theme_toggle.html") == 1


@pytest.mark.parametrize("name", ["tailwind.css", "output.css", "dark_page.css"])
def test_styles_follow_the_switch_and_not_the_device(name):
    css = (ROOT / "static/css" / name).read_text(encoding="utf-8")
    assert "prefers-color-scheme" not in css and ".dark" in css


def test_rebuilt_css_will_follow_the_switch_too():
    assert "darkMode: 'selector'" in (ROOT / "tailwind.config.js").read_text(encoding="utf-8")


def test_form_fields_are_readable_in_dark_mode():
    css = (ROOT / "static/css/dark_page.css").read_text(encoding="utf-8")
    white_boxes, fields = css.split("/* Boxes with no dark version")[1].split("/* style.css makes every form field white")
    assert "color-scheme: light" in white_boxes
    for field in ('input[type="text"]', 'input[type="number"]', 'input[type="email"]', 'input[type="password"]',
                  "textarea", "select"):
        assert field in fields


def test_the_menu_is_readable_in_dark_mode():
    assert ".dark #drawer { color: #f3f4f6; }" in (ROOT / "static/css/dark_page.css").read_text(encoding="utf-8")
