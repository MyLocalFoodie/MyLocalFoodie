# app/routes/navigation/sidebar_routes.py 
"""
Sidebar Navigation Routes

- Auto-discovery friendly: filename ends with `_routes.py`
- Blueprint variable follows `-bp` convention: `sidebar_bp`
- Provides routes for every item in the sidebar:
    /home
    /menu-development
    /recipes
    /rosters
    /notes
    /google
    /payslips
    /payslips/<payslip_id>
    /ordering
    /reporting
    /staff
    /resources
    /onboarding
    /settings/profile
    /settings/preferences
    /settings/security

Notes
-----
* `/` redirects to `/home` to make the Dashboard the logical landing page.
* `home()` injects minimal context used by `templates/home.html` (time + greeting);
  other pages render their respective dashboards without extra assumptions.
"""

from __future__ import annotations

import json
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, current_app
from werkzeug.routing import BuildError

from app.config.auth.google_oauth_config import GoogleOAuthConfig
from app.models.business_entities.workAreas_models import WORK_AREA_TAXONOMY

# -----------------------------------------------------------------------------
# Blueprint (no template_folder override; uses app-level templates config)
# -----------------------------------------------------------------------------
sidebar_bp = Blueprint(
    "navigation",  # blueprint name (endpoint prefix: "navigation.*")
    __name__,
    url_prefix="",  # root-level routes
)

# Optional metadata for registries that read attributes (harmless if unused)
BLUEPRINT_METADATA = {
    "group": "navigation",
    "label": "Sidebar Navigation",
    "description": "Top-level navigation endpoints for sidebar links.",
}


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _time_greeting(now: datetime) -> str:
    """
    Return a time-based greeting approximating client-side logic:
    - Morning: 04:00–11:29  (>=240 & <690 mins)
    - Afternoon: 11:30–16:59 (>=690 & <1020 mins)
    - Evening: otherwise
    """
    mins = now.hour * 60 + now.minute
    if 240 <= mins < 690:
        return "Good Morning"
    if 690 <= mins < 1020:
        return "Good Afternoon"
    return "Good Evening"


def _home_context() -> dict:
    """
    Minimal, safe context expected by templates/home.html.
    If your app already injects these via a context_processor, this will
    simply override with the same values.
    """
    now = datetime.now()
    return {
        "current_time": now.strftime("%I:%M %p").lstrip("0"),
        "time_based_greeting": _time_greeting(now),
        # `display_name` and others are read from session in the template if present.
    }


# -----------------------------------------------------------------------------
# Root → Dashboard
# -----------------------------------------------------------------------------
@sidebar_bp.get("/")
def root_redirect():
    """Redirect base path to Dashboard."""
    return redirect(url_for("navigation.home"))


# -----------------------------------------------------------------------------
# Dashboard
#   Template: templates/home.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/home")
def home():
    return render_template("home.html", **_home_context())


# -----------------------------------------------------------------------------
# Menu Development
#   Template: templates/menu_development/menu_dev_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/menu-development")
def menu_development():
    return render_template("menu_development/menu_dev_dashboard.html")


# -----------------------------------------------------------------------------
# Recipes
#   Template: templates/recipe/recipe_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/recipes")
def recipes():
    return render_template("recipe/recipe_dashboard.html")


# -----------------------------------------------------------------------------
# Allergen Database
#   Template: templates/common/allergen_search/a_search.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/allergen-database")
def allergen_database():
    return render_template("common/allergen_search/a_search.html")


# -----------------------------------------------------------------------------
# Rosters (Rostering)
#   Template: templates/staff_dashboard/roster/rostering.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/rosters")
def rosters():
    return render_template("staff_dashboard/roster/rostering.html")


# -----------------------------------------------------------------------------
# Notes and notice boards
#   Template: templates/notes/notes.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/notes")
def notes():
    return render_template("notes/notes.html")


# -----------------------------------------------------------------------------
# Google Calendar, Tasks and Gmail
#   Template: templates/google/google.html
#   The browser talks to Google directly, so there are no API routes here.
# -----------------------------------------------------------------------------
@sidebar_bp.get("/google")
def google():
    # "https://www.googleapis.com/auth/gmail.readonly" -> "gmail"
    scopes = {s.rsplit("/", 1)[1].split(".")[0]: s for s in GoogleOAuthConfig.GOOGLE_API_SCOPES}
    return render_template("google/google.html", client_id=GoogleOAuthConfig.GOOGLE_CLIENT_ID, scopes=scopes)


# -----------------------------------------------------------------------------
# Payslips
#   Template: templates/payslips/payslips.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/payslips")
@sidebar_bp.get("/payslips/<payslip_id>")
def payslips(payslip_id=None):
    """The page loads its data from the API, which checks who may see it."""
    return render_template("payslips/payslips.html", payslip_id=payslip_id)


# -----------------------------------------------------------------------------
# Job descriptions
#   Template: templates/job_descriptions/job_descriptions.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/job-descriptions")
@sidebar_bp.get("/job-descriptions/<role_id>")
def job_descriptions(role_id=None):
    """The page loads its data from the API, which checks who may see it."""
    return render_template("job_descriptions/job_descriptions.html", role_id=role_id)


# -----------------------------------------------------------------------------
# Ordering
#   Template: templates/ordering.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/ordering")
def ordering():
    return render_template("ordering.html")


# -----------------------------------------------------------------------------
# Reporting
#   Template: templates/reporting/reporting_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/reporting")
def reporting():
    return render_template("reporting/reporting_dashboard.html")


# -----------------------------------------------------------------------------
# Staff Management
#   Templates:
#     - templates/staff_dashboard/dashboard.html
#   /staff/directory redirects to the staff_directory blueprint (/people).
# -----------------------------------------------------------------------------
@sidebar_bp.get("/staff")
def staff():
    return render_template("staff_dashboard/dashboard.html")


@sidebar_bp.get("/staff/directory")
def staff_directory():
    return redirect(url_for("staff_directory.people_directory"))


# -----------------------------------------------------------------------------
# Resources
#   Template: templates/resources/resources_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/resources")
def resources():
    return render_template("resources/resources_dashboard.html")


# -----------------------------------------------------------------------------
# Resources - Venue
#   Template: templates/resources/venue/venue_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/resources/venue")
def resources_venue():
    return render_template("resources/venue/venue_dashboard.html")


@sidebar_bp.get("/resources/venue/emergency")
def resources_venue_emergency():
    return render_template("resources/venue/emergency.html")


@sidebar_bp.get("/resources/venue/history")
def resources_venue_history():
    return render_template("resources/venue/history.html")


@sidebar_bp.get("/resources/venue/sequence")
def resources_venue_sequence():
    return render_template("resources/venue/sequence.html")


# -----------------------------------------------------------------------------
# Resources - Kitchen
#   Template: templates/resources/kitchen/kitchen_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/resources/kitchen")
def resources_kitchen():
    return render_template("resources/kitchen/kitchen_dashboard.html")


# -----------------------------------------------------------------------------
# Resources - Bar
#   Template: templates/resources/bar/bar_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/resources/bar")
def resources_bar():
    return render_template("resources/bar/bar_dashboard.html")


# -----------------------------------------------------------------------------
# Onboarding
#   Templates:
#     - templates/onboarding/dashboard.html
#     - templates/onboarding/company_onboarding.html
#     - templates/onboarding/venue_onboarding.html
#     - templates/onboarding/employee_onboarding.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/onboarding")
def onboarding():
    return render_template("onboarding/dashboard.html")


def _onboarding_form(name: str):
    work_areas = [area["label"] for area in WORK_AREA_TAXONOMY.values()]
    return render_template(f"onboarding/{name}_onboarding.html", work_areas=work_areas)


@sidebar_bp.get("/onboarding/company")
def onboarding_company():
    return _onboarding_form("company")


@sidebar_bp.get("/onboarding/venue")
def onboarding_venue():
    return _onboarding_form("venue")


@sidebar_bp.get("/onboarding/employee")
def onboarding_employee():
    return _onboarding_form("employee")


@sidebar_bp.get("/onboarding/menu")
def onboarding_menu():
    # Redirect to menu development page until dedicated onboarding is created
    return redirect(url_for("navigation.menu_development"))


@sidebar_bp.get("/onboarding/settings")
def onboarding_settings():
    # Redirect to settings preferences page
    return redirect(url_for("navigation.settings_preferences"))


# -----------------------------------------------------------------------------
# Settings
#   Templates:
#     - templates/settings/user/user_profile.html
#     - templates/settings/system/system_settings.html
#     - templates/account_settings.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/settings/profile")
def settings_profile():
    return render_template("settings/user/user_profile.html")


@sidebar_bp.get("/settings/preferences")
def settings_preferences():
    # NB: Template name uses "system_settings.html" even though route is "preferences"
    return render_template("settings/system/system_settings.html")


@sidebar_bp.get("/settings/security")
def settings_security():
    return render_template("settings/account_settings.html")


# -----------------------------------------------------------------------------
# Maestro Chat page (renders template only; no personas logic here)
# -----------------------------------------------------------------------------

# Available AI models exposed to the Maestro chat UI.
# Each entry: id (sent to backend), label (display), description, default flag.
_MAESTRO_AVAILABLE_MODELS = [
    {
        "id": "gpt-4o",
        "label": "GPT-4o",
        "description": "Most capable model, best for complex tasks",
        "default": True,
    },
    {
        "id": "gpt-4o-mini",
        "label": "GPT-4o Mini",
        "description": "Fast and cost-effective for everyday tasks",
        "default": False,
    },
    {
        "id": "gpt-4-turbo",
        "label": "GPT-4 Turbo",
        "description": "High performance with extended context window",
        "default": False,
    },
]


@sidebar_bp.get("/maestro-chat")
def maestro_chat():
    """
    Render Maestro chat UI.

    Resolves the backend send URL defensively so template rendering never
    crashes if an endpoint is temporarily missing or renamed.
    Passes available AI models for the model selector dropdown.
    """
    default_send_url = "/api/v1/maestro/chat"
    send_url = default_send_url

    # Prefer the compat endpoint first (what maestro.html originally used)
    try:
        send_url = url_for("maestro.respond")
    except BuildError:
        # Fallback to /chat endpoint if that's what the blueprint exposes
        try:
            send_url = url_for("maestro.chat")
        except BuildError:
            # As a last resort, use the hard-coded default and log a warning
            current_app.logger.warning(
                "Maestro send endpoint not found; falling back to %s",
                default_send_url,
            )

    # Find the default model for template convenience variables
    default_model_entry = next(
        (m for m in _MAESTRO_AVAILABLE_MODELS if m.get("default")),
        _MAESTRO_AVAILABLE_MODELS[0],
    )

    return render_template(
        "chatbot/maestro.html",
        maestro_send_url=send_url,
        available_models=_MAESTRO_AVAILABLE_MODELS,
        available_models_json=json.dumps(_MAESTRO_AVAILABLE_MODELS),
        default_model=default_model_entry["id"],
        default_model_label=default_model_entry["label"],
        default_model_desc=default_model_entry["description"],
    )

# -----------------------------------------------------------------------------
# (Optional) Backward-compatibility alias for misspelling "prefrences"
#   If legacy links exist, keep this lightweight alias. Safe to remove if not needed.
# -----------------------------------------------------------------------------
# @sidebar_bp.get("/settings/preferences") 
# def settings_prefrences_alias(): 
#  return redirect(url_for("navigation.settings_preferences"))
