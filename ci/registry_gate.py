"""Compare actual Flask registrations across two independent factory calls."""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def snapshot(app):
    routes = sorted(
        (method, rule.rule, rule.endpoint)
        for rule in app.url_map.iter_rules()
        if not rule.build_only
        for method in rule.methods - {"HEAD", "OPTIONS"}
    )
    return {
        "routes": routes,
        "blueprints": sorted(app.blueprints),
        "models": sorted(app.extensions["model_registry"].all()),
        "services": sorted(app.extensions["services_registry"].all_modules()),
        "configs": sorted(app.extensions["config_registry"].all_dicts()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--inventory", type=Path)
    args = parser.parse_args()
    os.environ.update(FLASK_ENV="testing", FLASK_SKIP_DOTENV="1",
                      MONGODB_URI="mongodb://127.0.0.1:27017/food_registry_test",
                      MONGODB_DBNAME="food_registry_test", MONGO_DBNAME="food_registry_test")
    from app import create_app
    from app.models.users.business_users_models import BusinessUser

    first = snapshot(create_app("testing"))
    second = snapshot(create_app("testing"))
    if first != second:
        sys.exit("Registration changed between factory calls")
    if not {"Tag", "Event"}.issubset(first["models"]):
        sys.exit("Required model registration missing")
    if "app.services.payslips.payslips_services" not in first["services"]:
        sys.exit("Service discovery incomplete")
    required = {"_id", "company_id", "venue_id", "permissions", "work_email", "password"}
    missing = required - {field.db_field for field in BusinessUser._fields.values()}
    if missing:
        sys.exit(f"Missing business user fields {sorted(missing)}")
    for name, values in first.items():
        print(name, len(values))
    routes = first["routes"]
    if args.inventory:
        rows = ["Method | Path | Endpoint", "--- | --- | ---"]
        rows.extend(f"{method} | `{path}` | `{endpoint}`" for method, path, endpoint in routes)
        args.inventory.write_text("\n".join(rows) + "\n", encoding="utf-8")
    seen = {}
    for method, path, endpoint in routes:
        seen.setdefault((method, path), []).append(endpoint)
    collisions = {key: names for key, names in seen.items() if len(names) > 1}
    if collisions:
        print(collisions)
        if args.strict:
            sys.exit("Ambiguous routes")


if __name__ == "__main__":
    main()
