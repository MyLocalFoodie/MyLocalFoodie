"""
Load the Coles products in app/data into the product list used by the Recipe Coster.

    .venv/bin/python -m app.scripts.resources.load_products           # say what would be added
    .venv/bin/python -m app.scripts.resources.load_products --save    # add what's missing

Products already there are left alone, so prices changed since aren't undone.
Nothing is ever deleted. It is safe to run again.
"""
from __future__ import annotations

import argparse
import csv
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

SOURCE = Path(__file__).resolve().parents[2] / "data" / "products_coles.csv"
SUPPLIER = "Coles"
# When the list was added to the project. The real price check may have been earlier.
PRICED = datetime(2025, 11, 22)


def read() -> List[Dict[str, Any]]:
    """The products, with the fields in product_list_schema.json."""
    with SOURCE.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    products = []
    for row in rows:
        by_weight = row["unit"] == "kg"
        cost = float(row["unit_cost"])
        products.append({
            "name": row["name"],
            "INGREDIENT": row["name"],
            "SUPPLIER": SUPPLIER,
            "category": row["categories"].split(";"),
            "common_units": ["g", "kg"] if by_weight else ["EA"],
            "PU": row["pack"],
            "SU": row["unit"],
            "SUC": cost,
            "RU": "g" if by_weight else "EA",
            "RUC": round(cost / 1000, 6) if by_weight else cost,
            "currency": "AUD",
            "description": "Coles shelf price from November 2025 or earlier. Check it before you cost a recipe.",
            "last_updated": PRICED,
        })
    return products


def load(collection, save: bool = False) -> Dict[str, List[str]]:
    now = datetime.now(UTC).replace(tzinfo=None)
    result: Dict[str, List[str]] = {"added": [], "left alone": []}
    for product in read():
        label = f"{product['name']} {product['PU']}"
        same = {field: {"$regex": f"^{re.escape(product[field])}$", "$options": "i"}
                for field in ("INGREDIENT", "SUPPLIER", "PU")}
        if collection.find_one(same, {"_id": 1}):
            result["left alone"].append(label)
            continue
        result["added"].append(label)
        if save:
            collection.insert_one({**product, "created_at": now, "updated_at": now})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the Coles products into the product list.")
    parser.add_argument("--save", action="store_true", help="add the products, not just list them")
    options = parser.parse_args()

    from mongoengine.connection import get_db

    from app import create_app
    from app.api.v1.features.product_search.bp import _get_collection_name

    with create_app().app_context():
        collection = get_db()[_get_collection_name()]
        print(f"Collection: {collection.full_name}. {'Saving.' if options.save else 'Nothing is saved without --save.'}")
        for what, names in load(collection, options.save).items():
            print(f"{what}: {len(names)}")
            for name in names:
                print(f"  {name}")


if __name__ == "__main__":
    main()
