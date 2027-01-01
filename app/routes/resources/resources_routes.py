# -------------------------------------------#
#    routes/resources/resource_routes.py     #
# -------------------------------------------#
"""
Resources module — blueprints for the Resources dashboard and sub-areas.

Compatible with the auto-discovery / auto-registration system in:
app/registries/routes/routes_registry.py

This module exposes BOTH:
  - a module-level Blueprint variable named `bp` (as well as `resource` for clarity)
  - a `get_blueprint()` accessor
and includes optional metadata variables consumed by the registry.
It also provides a `register_blueprint(app)` hook that the registry will call
after registering the blueprint, to attach context processors and perform any
post-registration setup (idempotently).

It remains safe to call `init_app(app)` manually in legacy setups; it will
avoid double registration and reuse the same post-registration hook.
"""

from __future__ import annotations

import json
import os
from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from jinja2 import TemplateNotFound, nodes

# -----------------------------#
#   Registry metadata fields   #
# -----------------------------#
__bpname__ = "resources"  # registry-visible name (unique)
__bpprefix__ = "/resources"
__bptag__ = "ui"
__bpdescription__ = "Resources dashboard and category routes"
__version__ = "1.0.0"

# -------------------------------------#
#   Define the root Resources blueprint#
#   (uses GLOBAL templates directory)  #
# -------------------------------------#
resource = Blueprint("resources", __name__, url_prefix=__bpprefix__)
# Expose as `bp` for the registry's variable-based discovery
bp = resource  # IMPORTANT: do not rename; the registry prefers `bp` / `blueprint`

# ------------------------------------------------#
#   Sub-blueprints for each resource category     #
#   (names must be globally unique in Flask)      #
# ------------------------------------------------#
compliance = Blueprint("resources_compliance", __name__, url_prefix="/compliance")
employment = Blueprint("resources_employment", __name__, url_prefix="/employment")
kitchen = Blueprint("resources_kitchen", __name__, url_prefix="/kitchen")
restaurant = Blueprint("resources_restaurant", __name__, url_prefix="/restaurant")
suppliers = Blueprint("resources_suppliers", __name__, url_prefix="/suppliers")
venue = Blueprint("resources_venue", __name__, url_prefix="/venue")

# ------------------------------#
#   Kitchen sub-blueprints      #
# ------------------------------#
kitchen_butchery = Blueprint("resources_kitchen_butchery", __name__, url_prefix="/butchery")
kitchen_forms = Blueprint("resources_kitchen_forms", __name__, url_prefix="/forms")
kitchen_produce = Blueprint("resources_kitchen_produce", __name__, url_prefix="/produce")

# -------------------------------#
#   Restaurant sub-blueprints    #
# -------------------------------#
restaurant_spirits = Blueprint("resources_restaurant_spirits", __name__, url_prefix="/spirits")
restaurant_wines = Blueprint("resources_restaurant_wines", __name__, url_prefix="/wines")

# ---------------------------------------------------------#
#   Register sub-blueprints with their parent blueprints   #
# ---------------------------------------------------------#
kitchen.register_blueprint(kitchen_butchery)
kitchen.register_blueprint(kitchen_forms)
kitchen.register_blueprint(kitchen_produce)
restaurant.register_blueprint(restaurant_spirits)
restaurant.register_blueprint(restaurant_wines)

# -----------------------------------------------------------------#
#   Register category blueprints with main resource blueprint       #
# -----------------------------------------------------------------#
resource.register_blueprint(compliance)
resource.register_blueprint(employment)
resource.register_blueprint(kitchen)
resource.register_blueprint(restaurant)
resource.register_blueprint(suppliers)
resource.register_blueprint(venue)

# ---------------------------------------------------------#
#    Helper function to load content from static files     #
# ---------------------------------------------------------#
def load_static_content(path: str) -> str:
    """
    Load content from a static file path relative to the static/content directory.
    Returns HTML as string; returns an inline error block on failure.
    """
    try:
        static_dir = os.path.join(current_app.root_path, "static", "content")
        with open(os.path.join(static_dir, path), "r", encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError:
        return f"<div class='text-red-500'>Content file not found: {path}</div>"
    except Exception as e:
        current_app.logger.error(f"Error loading static content: {str(e)}")
        return f"<div class='text-red-500'>Error loading content: {str(e)}</div>"

# ---------------------------------------------------------#
#    Render a resource page, or "coming soon" if unwritten  #
# ---------------------------------------------------------#
def render_resource(template: str) -> str:
    """
    Render a resource template, falling back to a "coming soon" page when that
    template does not exist yet. Adding the file is enough to replace the fallback.
    """
    try:
        return render_template(template)
    except TemplateNotFound as e:
        if e.name != template:
            raise  # a parent/include is missing: a real error, don't hide it
        current_app.logger.info(f"Resource page not written yet: {template}")
        name = os.path.splitext(os.path.basename(template))[0]
        title = name.replace("_dashboard", "").replace("_", " ").title()
        return render_template("resources/coming_soon.html", page_title=title)

@resource.app_template_global()
def resource_written(endpoint: str) -> bool:
    """Whether a resource page has its own template, or would only show "coming soon"."""
    names = [c for c in current_app.view_functions[endpoint].__code__.co_consts
             if isinstance(c, str) and c.startswith("resources/") and c.endswith(".html")]
    try:
        return not names or bool(current_app.jinja_env.select_template(names))
    except TemplateNotFound:
        return False

# ---------------------------#
#   Main Resources routes    #
# ---------------------------#
@resource.route("/")
@resource.route("/resource_center")
def resource_center():
    """
    Main resource center page showing all categories.
    Uses global templates path (no blueprint-local template_folder).
    """
    try:
        return render_template("resources/resources_dashboard.html")
    except Exception as e:
        current_app.logger.error(f"Error in resource center: {str(e)}")
        return render_template("errors/500.html", error=str(e)), 500

def searchable_pages() -> list[dict]:
    """
    Every resource page, with the title and text of the tile that links to it.
    Pages without a tile are named after their URL.
    """
    env = current_app.jinja_env
    tiles = {}
    for name in env.list_templates(filter_func=lambda n: n.startswith("resources/") and n.endswith("_dashboard.html")):
        for node in env.parse(env.loader.get_source(env, name)[0]).find_all(nodes.Assign):
            if getattr(node.target, "name", None) == "tiles":
                tiles.update({tile["endpoint"]: tile for tile in node.node.as_const() if tile["endpoint"]})

    pages = {}
    for rule in current_app.url_map.iter_rules():
        parts = rule.rule.strip("/").split("/")[1:]
        if (not rule.endpoint.startswith("resources.") or rule.arguments
                or rule.endpoint in ("resources.resource_center", "resources.search_resources")):
            continue
        tile = tiles.get(rule.endpoint, {})
        names = [part.replace("_", " ").title() for part in parts]
        pages[rule.endpoint] = {
            "endpoint": rule.endpoint,
            "title": tile.get("title") or names[-1],
            "text": " / ".join(names[:-1]) or "Category",
            "words": " ".join([tile.get("title", ""), tile.get("text", ""), *names]).lower(),
        }
    return sorted(pages.values(), key=lambda page: page["title"])

@resource.route("/search")
def search_resources():
    """Resource pages whose name or description has every word typed, best matches first."""
    query = request.args.get("q", "").strip()[:100]
    words = query.lower().split()
    results = [p for p in searchable_pages() if all(w in p["words"] for w in words)] if words else []
    results.sort(key=lambda page: not all(w in page["title"].lower() for w in words))
    for page in results:
        written = resource_written(page["endpoint"])
        page["href"] = url_for(page["endpoint"]) if written else None
        page["note"] = None if written else "Not written yet"
    # What you can open comes first
    results.sort(key=lambda page: page["href"] is None)
    return render_template("resources/search_results.html", query=query, results=results)

@resource.route("/government")
def government():
    """Government resources page."""
    return render_resource("resources/government/government_dashboard.html")

# ------------------------#
#   Compliance routes     #
# ------------------------#
@compliance.route("/")
def compliance_dashboard():
    """Compliance dashboard showing all compliance resources."""
    return render_resource("resources/compliance/compliance_dashboard.html")

@compliance.route("/first_aid")
def first_aid():
    """First aid resources page."""
    return render_resource("resources/compliance/first_aid.html")

@compliance.route("/food_safety")
def food_safety():
    """Food safety resources page."""
    return render_resource("resources/compliance/food_safety.html")

@compliance.route("/ohs")
def ohs():
    """Occupational Health & Safety resources page."""
    return render_resource("resources/compliance/ohs.html")

@compliance.route("/rsa")
def rsa():
    """Responsible Service of Alcohol resources page."""
    return render_resource("resources/compliance/rsa.html")

# ------------------------#
#  Employment routes      #
# ------------------------#
@employment.route("/")
def employment_dashboard():
    """Employment dashboard showing all employment resources."""
    return render_resource("resources/employment/employment_dashboard.html")

@employment.route("/fair_work")
def fair_work():
    """Fair work resources page."""
    return render_resource("resources/employment/fair_work.html")

@employment.route("/payroll")
def payroll():
    """Payroll resources page."""
    return render_resource("resources/employment/payroll/payroll_dashboard.html")

@employment.route("/payroll/award_rates")
def payroll_award():
    """Payroll award rates page."""
    return render_resource("resources/employment/payroll/award_rates.html")

@employment.route("/payroll/leave_entitlements")
def payroll_leave():
    """Payroll leave entitlements page."""
    return render_resource("resources/employment/payroll/leave_entitlements.html")

# --------------------#
#   Kitchen routes    #
# --------------------#
@kitchen.route("/")
def kitchen_dashboard():
    """Kitchen dashboard showing all kitchen resource categories."""
    return render_resource("resources/kitchen/kitchen_dashboard.html")

@kitchen.route("/cooking_methods")
def cooking_methods():
    """Cooking methods and their usual temperatures."""
    with open(os.path.join(current_app.root_path, "data", "cooking_methods.json"), encoding="utf-8") as file:
        return render_template("resources/kitchen/cooking_methods.html", methods=json.load(file))

# ------------------------------#
#    Kitchen - Butchery routes  #
# ------------------------------#
@kitchen_butchery.route("/")
def butchery_dashboard():
    """Butchery dashboard showing all butchery resources."""
    return render_resource("resources/kitchen/butchery/butchery_dashboard.html")

@kitchen_butchery.route("/beef")
def beef_catalogue():
    """Beef catalogue resources page."""
    # NOTE: filename intentionally matches existing project spelling
    return render_resource("resources/kitchen/butchery/beef/beef_catalouge.html")

@kitchen_butchery.route("/lamb")
def lamb():
    """Lamb resources page."""
    return render_resource("resources/kitchen/butchery/lamb/lamb_dashboard.html")

@kitchen_butchery.route("/pork")
def pork():
    """Pork resources page."""
    # NOTE: filename intentionally matches existing project spelling
    return render_resource("resources/kitchen/butchery/pork/portk_dashboard.html")

@kitchen_butchery.route("/poultry")
def poultry():
    """Poultry resources page."""
    return render_resource("resources/kitchen/butchery/poultry.html")

@kitchen_butchery.route("/game")
def game():
    """Game meat resources page."""
    return render_resource("resources/kitchen/butchery/game/game.html")

# ------------------------#
# Kitchen - Forms routes  #
# ------------------------#
@kitchen_forms.route("/")
def forms_dashboard():
    """Forms dashboard showing all kitchen forms."""
    return render_resource("resources/kitchen/forms/forms_dashboard.html")

@kitchen_forms.route("/temp_logs")
def temp_logs():
    """Temperature logs forms page."""
    return render_resource("resources/kitchen/forms/temp_logs.html")

@kitchen_forms.route("/cleaning_schedules")
def cleaning_schedules():
    """Cleaning schedules forms page."""
    return render_resource("resources/kitchen/forms/cleaning_schedules.html")

@kitchen_forms.route("/inventory")
def inventory():
    """Inventory forms page."""
    return render_resource("resources/kitchen/forms/inventory.html")

@kitchen_forms.route("/prep_sheets")
def prep_sheets():
    """Prep sheets forms page."""
    return render_resource("resources/kitchen/forms/prep_sheets.html")

@kitchen_forms.route("/incident_reports")
def incident_reports():
    """Incident reports forms page."""
    return render_resource("resources/kitchen/forms/incident_report.html")

@kitchen_forms.route("/wasteage_logs")
def wasteage_logs():
    """Wasteage logs forms page."""
    return render_resource("resources/kitchen/forms/wasteage_log.html")

# ----------------------------#
#  Kitchen - Produce routes   #
# ----------------------------#
@kitchen_produce.route("/")
def produce_dashboard():
    """Produce dashboard showing seasonal produce resources."""
    return render_resource("resources/kitchen/produce/produce_dashboard.html")

@kitchen_produce.route("/spring")
def spring():
    """Spring produce resources page."""
    return render_resource("resources/kitchen/produce/spring.html")

@kitchen_produce.route("/summer")
def summer():
    """Summer produce resources page."""
    return render_resource("resources/kitchen/produce/summer.html")

@kitchen_produce.route("/autumn")
def autumn():
    """Autumn produce resources page."""
    return render_resource("resources/kitchen/produce/autumn.html")

@kitchen_produce.route("/winter")
def winter():
    """Winter produce resources page."""
    return render_resource("resources/kitchen/produce/winter.html")

# ------------------------#
#   Restaurant routes     #
# ------------------------#
@restaurant.route("/")
def restaurant_dashboard():
    """Restaurant dashboard showing all restaurant resource categories."""
    return render_resource("resources/restaurant/restaurant_dashboard.html")

@restaurant.route("/aperitifs")
def aperitifs():
    """Aperitifs dashboard showing aperitif resources."""
    return render_resource("resources/restaurant/aperitifs/aperitifs_dashboard.html")

@restaurant.route("/beers")
def beers():
    """Beer resources page."""
    return render_resource("resources/restaurant/beers/beers_dashboard.html")

@restaurant.route("/cocktails")
def cocktails():
    """Cocktail resources page."""
    return render_resource("resources/restaurant/cocktails/cocktails_dashboard.html")

# -------------------------------#
#   Restaurant - Spirits routes  #
# -------------------------------#
@restaurant_spirits.route("/")
def spirits_dashboard():
    """Spirits dashboard showing all spirits categories."""
    return render_resource("resources/restaurant/spirits/spirits_dashboard.html")

@restaurant_spirits.route("/whiskey")
def whiskey():
    """Whiskey resources page."""
    return render_resource("resources/restaurant/spirits/whiskey.html")

@restaurant_spirits.route("/bourbon")
def bourbon():
    """Bourbon resources page."""
    return render_resource("resources/restaurant/spirits/bourbon.html")

@restaurant_spirits.route("/gin")
def gin():
    """Gin resources page."""
    return render_resource("resources/restaurant/spirits/gin.html")

@restaurant_spirits.route("/rums")
def rums():
    """Rum resources page."""
    return render_resource("resources/restaurant/spirits/rums.html")

@restaurant_spirits.route("/tequila")
def tequila():
    """Tequila resources page."""
    return render_resource("resources/restaurant/spirits/tequila.html")

# --------------------------------#
#   Restaurant - Wines routes     #
# --------------------------------#
@restaurant_wines.route("/")
def wines_dashboard():
    """Wines dashboard showing all wine categories."""
    return render_resource("resources/restaurant/wines/wines_dashboard.html")

@restaurant_wines.route("/red")
def red():
    """Red wine resources page."""
    return render_resource("resources/restaurant/wines/red.html")

@restaurant_wines.route("/white")
def white():
    """White wine resources page."""
    return render_resource("resources/restaurant/wines/white.html")

@restaurant_wines.route("/sparkling")
def sparkling():
    """Sparkling wine resources page."""
    return render_resource("resources/restaurant/wines/sparkling.html")

@restaurant_wines.route("/fortified")
def fortified():
    """Fortified wine resources page."""
    return render_resource("resources/restaurant/wines/fortified.html")

@restaurant_wines.route("/dessert")
def dessert():
    """Dessert wine resources page."""
    return render_resource("resources/restaurant/wines/dessert.html")

# -------------------------#
#    Suppliers routes      #
# -------------------------#
@suppliers.route("/")
def suppliers_dashboard():
    """Suppliers dashboard showing all supplier categories."""
    return render_resource("resources/suppliers/suppliers_dashboard.html")

@suppliers.route("/kitchen")
def kitchen_suppliers():
    """Kitchen suppliers resources page."""
    return render_resource("resources/suppliers/kitchen.html")

@suppliers.route("/restaurant")
def restaurant_suppliers():
    """Restaurant suppliers resources page."""
    return render_resource("resources/suppliers/restaurant.html")

@suppliers.route("/local")
def local_suppliers():
    """Local suppliers resources page."""
    return render_resource("resources/suppliers/local.html")

@suppliers.route("/sustainable")
def sustainable_suppliers():
    """Sustainable suppliers resources page."""
    return render_resource("resources/suppliers/sustainable.html")

# --------------------#
#    Venue routes     #
# --------------------#
@venue.route("/")
def venue_dashboard():
    """Venue dashboard showing all venue resources."""
    return render_resource("resources/venue/venue_dashboard.html")

@venue.route("/emergency")
def emergency():
    """Emergency procedures resources page."""
    return render_resource("resources/venue/emergency.html")

@venue.route("/history")
def history():
    """Venue history resources page."""
    return render_resource("resources/venue/history.html")

@venue.route("/sequence")
def sequence():
    """Service sequence resources page."""
    return render_resource("resources/venue/sequence.html")

# ----------------------------------------------------#
#    Static file routes for content files like PDFs   #
# ----------------------------------------------------#
@resource.route("/files/<path:filename>")
def resource_files(filename: str):
    """Serve static resource files."""
    try:
        return send_from_directory(
            os.path.join(current_app.root_path, "static", "resources", "files"),
            filename,
        )
    except Exception as e:
        current_app.logger.error(f"Error serving file {filename}: {str(e)}")
        abort(404)

# ------------------------------------#
#    Category dashboard routes        #
# ------------------------------------#
@resource.route("/<category>_dashboard.html")
def category_dashboard(category: str):
    """Generic handler for main category dashboards."""
    if category not in ["kitchen", "suppliers", "restaurant", "venue", "compliance", "employment", "government"]:
        abort(404)

    try:
        return render_resource(f"resources/{category}/{category}_dashboard.html")
    except Exception as e:
        current_app.logger.error(f"Error loading {category} dashboard: {str(e)}")
        return render_template("errors/500.html", error=str(e)), 500

# --------------------------------------------#
#   Subcategory dashboard routes - Kitchen    #
# --------------------------------------------#
@resource.route("/kitchen/<subcategory>_dashboard.html")
def kitchen_subcategory(subcategory: str):
    """Handler for kitchen subcategory dashboards."""
    if subcategory not in ["butchery", "forms", "produce"]:
        abort(404)

    try:
        return render_resource(f"resources/kitchen/{subcategory}/{subcategory}_dashboard.html")
    except Exception as e:
        current_app.logger.error(f"Error loading kitchen/{subcategory} dashboard: {str(e)}")
        return render_template("errors/500.html", error=str(e)), 500

# -----------------------------------------------#
#   Subcategory dashboard routes - Restaurant    #
# -----------------------------------------------#
@resource.route("/restaurant/<subcategory>_dashboard.html")
def restaurant_subcategory(subcategory: str):
    """Handler for restaurant subcategory dashboards."""
    if subcategory not in ["aperitifs", "wines", "spirits", "beers", "cocktails"]:
        abort(404)

    try:
        return render_resource(f"resources/restaurant/{subcategory}/{subcategory}_dashboard.html")
    except Exception as e:
        current_app.logger.error(f"Error loading restaurant/{subcategory} dashboard: {str(e)}")
        return render_template("errors/500.html", error=str(e)), 500

# ----------------------#
#   Error handlers      #
# ----------------------#
@resource.errorhandler(404)
def resource_not_found(e):
    """Handle 404 errors within the resources blueprint."""
    return render_template("errors/404.html", error="Resource not found"), 404

@resource.errorhandler(500)
def server_error(e):
    """Handle 500 errors within the resources blueprint."""
    return render_template("errors/500.html", error="Server error occurred"), 500

# ----------------------------#
#   Registry accessors/hooks  #
# ----------------------------#
def get_blueprint() -> Blueprint:
    """
    Registry accessor: return the root blueprint for this module.
    The auto-discovery system can call this to obtain the blueprint.
    """
    return bp

def register_blueprint(app) -> None:
    """
    Optional post-registration hook.
    The routes registry will call this after registering the blueprint.
    We attach context processors and perform idempotent setup here.
    """
    # Idempotence guard
    key = "resources_context_injected"
    if app.extensions.get(key):
        return

    @app.context_processor
    def inject_resources_context():
        """Add common resource variables to template context."""
        return {
            "resource_categories": [
                {
                    "name": "Compliance",
                    "url": url_for("resources.resources_compliance.compliance_dashboard"),
                    "icon": "clipboard-check",
                    "color": "red",
                },
                {
                    "name": "Employment",
                    "url": url_for("resources.resources_employment.employment_dashboard"),
                    "icon": "users",
                    "color": "blue",
                },
                {
                    "name": "Kitchen",
                    "url": url_for("resources.resources_kitchen.kitchen_dashboard"),
                    "icon": "utensils",
                    "color": "green",
                },
                {
                    "name": "Restaurant",
                    "url": url_for("resources.resources_restaurant.restaurant_dashboard"),
                    "icon": "glass-martini-alt",
                    "color": "purple",
                },
                {
                    "name": "Suppliers",
                    "url": url_for("resources.resources_suppliers.suppliers_dashboard"),
                    "icon": "truck",
                    "color": "amber",
                },
                {
                    "name": "Venue",
                    "url": url_for("resources.resources_venue.venue_dashboard"),
                    "icon": "building",
                    "color": "cyan",
                },
                {
                    "name": "Government",
                    "url": url_for("resources.government"),
                    "icon": "landmark",
                    "color": "slate",
                },
            ]
        }

    # Ensure required directories exist (safe/idempotent)
    static_content_dir = os.path.join(app.root_path, "static", "content")
    os.makedirs(static_content_dir, exist_ok=True)

    app.extensions[key] = True

# ------------------------------#
#   Legacy manual initializer   #
# ------------------------------#
def init_app(app) -> None:
    """
    Legacy initializer for environments NOT using the auto-discovery registry.
    Safe to call repeatedly: avoids double registration and reuses the same
    post-registration hook for context injection.
    """
    # Avoid double-registration if auto-loader already registered the blueprint
    if "resources" not in app.blueprints:
        app.register_blueprint(bp)
    register_blueprint(app)
