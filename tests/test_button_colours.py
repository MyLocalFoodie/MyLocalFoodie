"""One main button colour, and text that can be read on every coloured fill."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
CSS = (ROOT / "static/css/buttons.css").read_text(encoding="utf-8")


def luminance(colour):
    digits = colour.lstrip("#")
    digits = "".join(c * 2 for c in digits) if len(digits) == 3 else digits
    parts = [int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    red, green, blue = [p / 12.92 if p <= .04045 else ((p + .055) / 1.055) ** 2.4 for p in parts]
    return .2126 * red + .7152 * green + .0722 * blue


def contrast(one, two):
    light, dark = sorted((luminance(one), luminance(two)), reverse=True)
    return (light + .05) / (dark + .05)


def test_every_fill_can_be_read():
    fills = re.findall(r"background-color: (#\w+)[^}]*?[ ;]color: (#\w+)", CSS)
    fills += [(fill, label or "#fff")
              for fill, label in re.findall(r"--category-color: (#\w+);(?: --category-label: (#\w+))?", CSS)]
    assert len(fills) >= 16
    assert [pair for pair in fills if contrast(*pair) < 4.5] == []


def test_every_resource_tile_can_be_read():
    layout = (ROOT / "templates/resources/_category_base.html").read_text(encoding="utf-8")
    dark_text = re.findall(r"#\w{6}", re.search(r"tile\.color in \[(.*?)\]", layout)[1])
    for page in (ROOT / "templates/resources").rglob("*.html"):
        for colour in re.findall(r'"color": "(#\w{6})"', page.read_text(encoding="utf-8")):
            assert contrast(colour, "#111827" if colour in dark_text else "#ffffff") >= 4.5, (page.name, colour)


@pytest.mark.parametrize("name", ["home.html", "base/main.html", "base/dashboard_base.html", "base/resources_base.html"])
def test_every_layout_loads_the_buttons_last(name):
    html = (ROOT / "templates" / name).read_text(encoding="utf-8")
    assert html.index("css/dark_page.css") < html.index("css/buttons.css")


def test_settings_offers_the_same_theme_choices_the_script_handles():
    page = (ROOT / "templates/settings/system/system_settings.html").read_text(encoding="utf-8")
    script = (ROOT / "static/js/ui/theme_pref.js").read_text(encoding="utf-8")
    assert re.findall(r"\('(\w+)', '", page) == ["light", "dark", "system"]
    assert "data-theme-choice" in page and "[data-theme-choice]" in script
    assert "localStorage.removeItem('theme')" in script
