"""
Load the allergens and tags in app/data into the database.

    .venv/bin/python -m app.scripts.resources.load_reference_data            # say what would change
    .venv/bin/python -m app.scripts.resources.load_reference_data --save     # add what's missing
    .venv/bin/python -m app.scripts.resources.load_reference_data --save --update
                                                    # also refresh allergens already there

Nothing is ever deleted. It is safe to run again.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

DATA = Path(__file__).resolve().parents[2] / "data"

# Names used by an earlier list, so the same food isn't added twice and is still found by them
OLD_NAMES = {
    "almond": "almonds", "apple": "apples", "cashew": "cashews", "hazelnut": "hazelnuts",
    "kiwifruit": "kiwis", "peanut": "peanuts",
}


def read(name: str) -> List[Dict[str, Any]]:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _exactly(text: str) -> Dict[str, str]:
    return {"$regex": f"^{re.escape(text)}$", "$options": "i"}


def load_allergens(db, save: bool = False, update: bool = False) -> Dict[str, List[str]]:
    now = datetime.now(UTC).replace(tzinfo=None)
    result: Dict[str, List[str]] = {"added": [], "updated": [], "left alone": [], "not in the list": []}
    seen = []
    for allergen in read("allergens.json"):
        name = allergen["ingredient"]
        key = name.lower()
        old = [OLD_NAMES[key]] if key in OLD_NAMES else []
        names = [key] + old
        # Prefer the current name when an old one is there too
        found = next(filter(None, (db.allergens.find_one({"ingredient": _exactly(n)}, {"_id": 1}) for n in names)), None)
        content = {**allergen, "aliases": allergen["aliases"] + [n.capitalize() for n in old],
                   "ingredient_key": key, "updatedAt": now}
        if not found:
            result["added"].append(name)
            if save:
                db.allergens.insert_one({**content, "is_active": True, "createdAt": now})
        else:
            seen.append(found["_id"])
            result["updated" if update else "left alone"].append(name)
            if save and update:
                db.allergens.update_one({"_id": found["_id"]}, {"$set": content})
    listed = {a["ingredient"] for a in read("allergens.json")}
    result["not in the list"] = sorted(
        str(doc.get("ingredient")) for doc in db.allergens.find({"_id": {"$nin": seen}}, {"ingredient": 1})
        if doc.get("ingredient") not in listed)
    return result


def load_tags(db, save: bool = False) -> Dict[str, List[str]]:
    now = datetime.now(UTC).replace(tzinfo=None)
    result: Dict[str, List[str]] = {"added": [], "left alone": []}
    for tag in read("tags.json"):
        if db.tags.find_one({"name": _exactly(tag["name"]), "type": tag["type"]}, {"_id": 1}):
            result["left alone"].append(tag["name"])
            continue
        result["added"].append(tag["name"])
        if save:
            db.tags.insert_one({**tag, "created_at": now, "updated_at": now})
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Load allergens and tags into the database.")
    parser.add_argument("--save", action="store_true", help="make the changes, not just list them")
    parser.add_argument("--update", action="store_true", help="refresh allergens that are already there")
    options = parser.parse_args()

    from mongoengine.connection import get_db

    from app import create_app

    with create_app().app_context():
        db = get_db()
        print(f"Database: {db.name}. {'Saving changes.' if options.save else 'Nothing is saved without --save.'}")
        for title, result in (("Allergens", load_allergens(db, options.save, options.update)),
                              ("Tags", load_tags(db, options.save))):
            print(title)
            for what, names in result.items():
                print(f"  {what}: {len(names)}" + (f" ({', '.join(names)})" if names else ""))


if __name__ == "__main__":
    main()
