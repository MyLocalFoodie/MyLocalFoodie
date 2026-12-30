"""Run pipelines on real MongoDB to catch unsupported server expressions."""
from datetime import UTC, datetime, timedelta

import pytest
from app.api.v1.features.repositories.query_builder import PermissionQueryBuilder, UserQueryBuilder


def test_only_current_sessions_are_returned(mongo_database):
    db = mongo_database
    uid = db.business_users.insert_one({"payroll_id": "staff"}).inserted_id
    for days in (-1, 1):
        db.active_sessions.insert_one({
            "user_id": "staff", "days": days,
            "expires_at": datetime.now(UTC) + timedelta(days=days),
        })
    pipeline = UserQueryBuilder.build_user_detail_pipeline(uid, include_sessions=True)
    user, = db.business_users.aggregate(pipeline)
    assert [session["days"] for session in user["sessions"]] == [1]


@pytest.mark.parametrize("venue,permission,allowed", [
    ("A", "view", True), ("B", "view", False), ("A", "edit", False),
])
def test_venue_role_permissions(mongo_database, venue, permission, allowed):
    db = mongo_database
    db.role_assignments.insert_one({
        "role_id": "worker", "user_id": "staff", "status": "active",
        "context": {"venue_id": "A"},
    })
    db.business_roles.insert_one({"role_id": "worker", "permissions": [{"name": "view"}]})
    pipeline = PermissionQueryBuilder.build_permission_check_pipeline(
        "staff", permission, {"venue_id": venue}
    )
    rows = list(db.role_assignments.aggregate(pipeline))
    assert [row["has_permission"] for row in rows] == ([True] if allowed else [])
