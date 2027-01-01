---

### `app/routes/resources/README.md`

```md
# Resources Routes

Production-ready route package for the **Resources** area (dashboard + category pages).  
Designed to work with the **auto-discovery / auto-registration** system in
`app/registries/routes/routes_registry.py`.

---

## What’s here

- `resources_routes.py` — main routes module (discovered automatically; suffix `_routes.py`).
  - Exposes:
    - `bp` (module-level `Blueprint` alias to `resource`)
    - `get_blueprint()` accessor for the registry
    - `register_blueprint(app)` post-registration hook
    - Root blueprint: `resource` (name: `resources`, prefix: `/resources`)
    - Category blueprints: `resources_compliance`, `resources_employment`,
      `resources_kitchen`, `resources_restaurant`, `resources_suppliers`, `resources_venue`
    - Nested sub-blueprints under `kitchen` and `restaurant` (names are globally unique)

- `__init__.py` — convenience re-exports (`bp`, `get_blueprint`, `register_blueprint`, etc.)
  for simpler imports and static analysis.

> **Templates:** This package assumes **global templates** (no local `template_folder`).  
> All `render_template(...)` calls use paths under `templates/resources/...`.

---

## URL map (high level)

- Root:
  - `GET /resources/` → `templates/resources/resources_dashboard.html`
  - `GET /resources/resource_center` → same as above
  - `GET /resources/search?q=...`

- Generic dashboards (button links compatible):
  - `GET /resources/<category>_dashboard.html`
    - where `<category>` ∈ `kitchen, suppliers, restaurant, venue, compliance, employment, government`

- Categories:
  - `/resources/compliance/...`
  - `/resources/employment/...`
  - `/resources/kitchen/...` (with nested `/butchery`, `/forms`, `/produce`)
  - `/resources/restaurant/...` (with nested `/spirits`, `/wines`)
  - `/resources/suppliers/...`
  - `/resources/venue/...`

- Static document serving:
  - `GET /resources/files/<path:filename>` → `static/resources/files/<filename>`

---

## Template locations (global)

Place templates under the global `templates/` directory:

```

templates/
└─ resources/
├─ resources_dashboard.html                # extends base/resources_base.html
├─ compliance/
│  ├─ compliance_dashboard.html
│  ├─ first_aid.html
│  ├─ food_safety.html
│  ├─ ohs.html
│  └─ rsa.html
├─ employment/
│  ├─ employment_dashboard.html
│  ├─ fair_work.html
│  └─ payroll/
│     ├─ payroll_dashboard.html
│     ├─ award_rates.html
│     └─ leave_entitlements.html
├─ kitchen/
│  ├─ kitchen_dashboard.html
│  ├─ butchery/
│  │  ├─ butchery_dashboard.html
│  │  ├─ beef/
│  │  │  └─ beef_catalouge.html   # note project-specific spelling
│  │  ├─ lamb/
│  │  │  └─ lamb_dashboard.html
│  │  ├─ pork/
│  │  │  └─ portk_dashboard.html  # note project-specific spelling
│  │  └─ game/
│  │     └─ game.html
│  ├─ forms/
│  │  ├─ forms_dashboard.html
│  │  ├─ temp_logs.html
│  │  ├─ cleaning_schedules.html
│  │  ├─ inventory.html
│  │  ├─ prep_sheets.html
│  │  ├─ incident_report.html
│  │  └─ wasteage_log.html
│  └─ produce/
│     ├─ produce_dashboard.html
│     ├─ spring.html
│     ├─ summer.html
│     ├─ autumn.html
│     └─ winter.html
├─ restaurant/
│  ├─ restaurant_dashboard.html
│  ├─ aperitifs/
│  │  └─ aperitifs_dashboard.html
│  ├─ beers/
│  │  └─ beers_dashboard.html
│  ├─ cocktails/
│  │  └─ cocktails_dashboard.html
│  ├─ spirits/
│  │  ├─ spirits_dashboard.html
│  │  ├─ whiskey.html
│  │  ├─ bourbon.html
│  │  ├─ gin.html
│  │  ├─ rums.html
│  │  └─ tequila.html
│  └─ wines/
│     ├─ wines_dashboard.html
│     ├─ red.html
│     ├─ white.html
│     ├─ sparkling.html
│     ├─ fortified.html
│     └─ dessert.html
├─ suppliers/
│  ├─ suppliers_dashboard.html
│  ├─ kitchen.html
│  ├─ restaurant.html
│  ├─ local.html
│  └─ sustainable.html
└─ venue/
├─ venue_dashboard.html
├─ emergency.html   (not written yet)
├─ history.html     (not written yet)
└─ sequence.html    (not written yet)

````

**Base template requirement:**  
`templates/base/resources_base.html` must expose these blocks (no variable placeholders):
```jinja
{% block back %}{% endblock %}
<h1 class="page-title">{% block heading %}{% endblock %}</h1>
{% block main_panel %}{% endblock %}
````

Category pages extend `resources/_category_base.html` and list their `tiles`. A page whose template
doesn't exist yet is marked "Not written yet" and isn't linked; adding the template links it.

---

## Static files

* Place downloadable PDFs, images, etc. under:
  `static/resources/files/…`
* Route: `GET /resources/files/<path>` is served by `send_from_directory`.

---

## Auto-discovery integration

* The registry scans `app.routes` for modules ending with `_routes.py`.
  This package provides `resources_routes.py` with:

  * `bp` variable (preferred by the registry)
  * `get_blueprint()` callable (alternate discovery path)
  * module metadata: `__bpname__`, `__bpprefix__`, `__bptag__`, `__bpdescription__`, `__version__`
  * `register_blueprint(app)` hook (adds `resource_categories` context and prepares directories)

No extra configuration is required; ensure your app calls:

```python
from app.registries.routes.routes_registry import autoload_routes
autoload_routes(app)
```

---

## Local development checklist

1. Verify URL map:

   * `flask routes | findstr /I resources` (Windows)
   * `flask routes | grep -i resources` (Unix)

2. Ensure global templates exist for each route (see tree above).

3. Ensure the base layout `base/resources_base.html` provides the expected blocks.

4. Optional CSP:

   * If CSP headers are strict, prefer local fonts/icons or add allowed hosts for Google Fonts / Font Awesome.

---

## Versioning

* Current module version: **1.0.0**
  Keep this in sync with `resources_routes.py` when making breaking route changes.

```
```
