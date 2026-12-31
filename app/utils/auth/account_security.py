"""Password rotation and single-use offline recovery for staff."""

from hashlib import sha256
import secrets

from pymongo.errors import PyMongoError
from flask import current_app

from app.utils.auth import login_lockout
from app.utils.auth.auth_utils import (
    USERS_COLLECTION,
    _get_db,
    _find_login_user,
    check_password,
    get_user_field_value,
    hash_password,
)


def _digest(code):
    return sha256(code.encode()).hexdigest()


def rotate_password(identity, proof, password, confirmation):
    """A missing identity requires a high-entropy recovery code, never an email."""
    db = _get_db()
    users = db[USERS_COLLECTION]
    if identity is None:
        proof = proof.strip()
        if len(proof) != 43:
            raise ValueError("Invalid or already used recovery code.")
        user = users.find_one(
            {"recovery_digest": _digest(proof), "status": {"$ne": "inactive"}}
        )
        if not user:
            raise ValueError("Invalid or already used recovery code.")
    else:
        payroll = identity["payroll_id"]
        if not login_lockout.start_attempt(db, payroll):
            raise PermissionError(login_lockout.LOCKED_MESSAGE)
        user = _find_login_user(payroll)
        if not user or identity.get("business_id") != user.get(
            "company_id", get_user_field_value(user, "linked.business_id")
        ):
            raise ValueError("Sign in again to verify your account.")

    field = "password" if "password" in user else "pay_details.password"
    stored = get_user_field_value(user, field)
    if not stored or (
        identity is not None
        and (len(proof.encode()) > 72 or not check_password(stored, proof))
    ):
        raise ValueError("Check your current password and try again.")
    if password != confirmation:
        raise ValueError("The new passwords must match.")
    if len(password) < 12 or len(password.encode()) > 72:
        raise ValueError("Use at least 12 characters and no more than 72 bytes.")
    if check_password(stored, password):
        raise ValueError("Choose a different password.")
    code = secrets.token_urlsafe(32)
    # Compare and set so concurrent submissions cannot reuse a code or old password.
    match = {
        "_id": user["_id"],
        field: stored,
        "status": {"$ne": "inactive"},
        "recovery_digest": user.get("recovery_digest"),
    }
    result = users.update_one(
        match,
        {
            "$set": {
                field: hash_password(password),
                "recovery_digest": _digest(code),
                "auth_version": secrets.token_hex(16),
            }
        },
    )
    if not result.modified_count:
        raise ValueError("Account changed. Please start again.")
    payroll = user.get("payroll_id") or get_user_field_value(
        user, "pay_details.payroll_id"
    )
    # Rotation has committed. Always deliver the only copy of the new code.
    try:
        login_lockout.clear_attempts(db, payroll)
    except PyMongoError:
        current_app.logger.warning("Lockout cleanup failed after password update")
    return code
