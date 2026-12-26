"""
Lock an account for a while after repeated failed sign-ins.

Attempts are counted in MongoDB, so clearing cookies, restarting the app or
reaching a different server process doesn't reset the count.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.config.base_config import Config

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
WINDOW = timedelta(minutes=5)
LOCK_TIME = timedelta(minutes=15)
LOCKED_MESSAGE = "Too many failed sign-in attempts. Please try again in 15 minutes."

_MAX_KEY_LENGTH = 200


def _collection(db):
    return db[Config.COLLECTION_AUTH_LOCKOUTS]


def _key(account: str) -> str:
    return account.strip().lower()[:_MAX_KEY_LENGTH]


def _count_attempt(attempts, key: str, now: datetime) -> int:
    """Add one attempt to the current window, or start a new window."""
    for _ in range(2):
        current = attempts.find_one_and_update(
            {"_id": key, "expires_at": {"$gt": now}},
            {"$inc": {"attempts": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if current:
            return current["attempts"]
        try:
            attempts.update_one(
                {"_id": key, "expires_at": {"$lte": now}},
                {
                    "$set": {"attempts": 1, "expires_at": now + WINDOW},
                    # This collection has a unique index on payroll_id
                    "$setOnInsert": {"payroll_id": key},
                },
                upsert=True,
            )
            return 1
        except DuplicateKeyError:
            continue  # another request has just started this window: count in that one
    raise RuntimeError("Could not record the sign-in attempt")


def start_attempt(db, account: str) -> bool:
    """
    Count a sign-in attempt. Return False if the account is locked.

    Attempts are counted before the password is checked, so many requests sent
    at once can't all get in ahead of the lock. Call clear_attempts() on success.
    """
    attempts, key, now = _collection(db), _key(account), datetime.utcnow()
    count = _count_attempt(attempts, key, now)
    if count == MAX_ATTEMPTS:
        # Trying again while locked doesn't extend the lock
        attempts.update_one({"_id": key}, {"$set": {"expires_at": now + LOCK_TIME}})
    if count > MAX_ATTEMPTS:
        logger.warning("Sign-in refused: account locked after %s attempts", MAX_ATTEMPTS)
        return False
    return True


def clear_attempts(db, account: str) -> None:
    _collection(db).delete_one({"_id": _key(account)})


def ensure_indexes(db) -> None:
    """Let MongoDB delete old records. Lockouts work without this."""
    try:
        _collection(db).create_index("expires_at", expireAfterSeconds=0)
    except PyMongoError as e:
        logger.warning("Could not create the sign-in attempts index: %s", e)
