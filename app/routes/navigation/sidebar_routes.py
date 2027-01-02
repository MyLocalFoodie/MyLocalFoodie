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
    /timesheets
    /takings
    /takings/linked
    /costs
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

from datetime import datetime
from urllib.parse import urlencode
from flask import Blueprint, render_template, redirect, request, url_for
from markupsafe import escape

from app.config.auth.google_oauth_config import GoogleOAuthConfig
from app.models.business_entities.workAreas_models import WORK_AREA_TAXONOMY
from app.services.maestro.maestro_services import list_agents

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
# Preserve url_for aliases. Main and Resources own request handling.
sidebar_bp.add_url_rule("/", endpoint="root_redirect", build_only=True)
for page in ("emergency", "history", "sequence"):
    sidebar_bp.add_url_rule(
        f"/resources/venue/{page}", endpoint=f"resources_venue_{page}", build_only=True
    )


# -----------------------------------------------------------------------------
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
#   Template: templates/recipe/recipe_search/search.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/recipes")
def recipes():
    return render_template("recipe/recipe_search/search.html")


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


@sidebar_bp.get("/timesheets")
def timesheets():
    """The page loads its data from the API, which checks who may see it."""
    return render_template("staff_dashboard/roster/timesheets.html")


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
# Takings
#   Template: templates/takings/takings.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/takings")
def takings():
    """The page loads its data from the API, which checks who may see it."""
    return render_template("takings/takings.html")


@sidebar_bp.get("/takings/linked")
def takings_linked():
    """
    Where a till sends people back to after they sign in there.

    Browsers leave out our sign-in cookie when another site sends someone here, so this
    only moves on to the takings page. That second step starts on our own site, so the
    cookie is sent. Don't use the session here: it would replace the real one.
    """
    answer = {name: request.args[name] for name in ("code", "state") if request.args.get(name)}
    address = f"{url_for('navigation.takings')}?{urlencode(answer if len(answer) == 2 else {'link': 'stopped'})}"
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={escape(address)}">'
            f'<title>Takings</title><p><a href="{escape(address)}">Continue to takings</a></p></html>')


# -----------------------------------------------------------------------------
# Costs against target
#   Template: templates/costs/costs.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/costs")
def costs():
    """The page loads its data from the API, which checks who may see it."""
    return render_template("costs/costs.html")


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


# -----------------------------------------------------------------------------
# Resources - Kitchen
#   Template: templates/resources/kitchen/kitchen_dashboard.html
# -----------------------------------------------------------------------------
@sidebar_bp.get("/resources/kitchen")
def resources_kitchen():
    return render_template("resources/kitchen/kitchen_dashboard.html")


# -----------------------------------------------------------------------------
# Resources - Bar
#   Bar guides are with the restaurant ones.
# -----------------------------------------------------------------------------
@sidebar_bp.get("/resources/bar")
def resources_bar():
    return redirect(url_for("resources.resources_restaurant.restaurant_dashboard"))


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


@sidebar_bp.route("/settings/security", methods=["GET", "POST"])
def settings_security():
    from app.api.v1.features.auth.bp import password_page
    return password_page()


# -----------------------------------------------------------------------------
# Maestro Chat page (renders template only; no personas logic here)
# -----------------------------------------------------------------------------

@sidebar_bp.get("/maestro-chat")
def maestro_chat():
    """Chat with the Maestro agents."""
    return render_template("chatbot/maestro.html", agents=list_agents())


@sidebar_bp.get("/maestro-access")
def maestro_access():
    """Who can use Maestro, and the monthly limits."""
    return render_template("chatbot/maestro_access.html")

# -----------------------------------------------------------------------------
# (Optional) Backward-compatibility alias for misspelling "prefrences"
#   If legacy links exist, keep this lightweight alias. Safe to remove if not needed.
# -----------------------------------------------------------------------------
# @sidebar_bp.get("/settings/preferences") 
# def settings_prefrences_alias(): 
#  return redirect(url_for("navigation.settings_preferences"))
