"""
Lock an account for a while after repeated failed sign-ins.

Attempts are counted in MongoDB, so clearing cookies, restarting the app or
reaching a different server process doesn't reset the count.
"""
from __future__ import annotations

from app.clock import utc_naive
import logging
from datetime import datetime, timedelta
from typing import Optional

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.config.base_config import Config

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
WINDOW = timedelta(minutes=5)
LOCK_TIME = timedelta(minutes=15)
LOCKED_MESSAGE = "Sign-in is locked for 15 minutes after the fifth failed attempt. Trying again does not extend the lock."

_MAX_KEY_LENGTH = 200


def _collection(db):
    return db[Config.COLLECTION_AUTH_LOCKOUTS]


def _key(account: str) -> str:
    return account.strip().lower()[:_MAX_KEY_LENGTH]


def _record_attempt(attempts, key: str, now: datetime) -> Optional[int]:
    """Record an attempt and return how many are recent, or None if locked."""
    for _ in range(3):
        try:
            record = attempts.find_one_and_update(
                {"_id": key, "locked_until": {"$not": {"$gt": now}}},
                {
                    "$push": {"attempts": {"$each": [now], "$slice": -(MAX_ATTEMPTS + 1)}},
                    "$set": {"expires_at": now + WINDOW},
                    # This collection has a unique index on payroll_id
                    "$setOnInsert": {"payroll_id": key},
                },
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            return sum(attempt > now - WINDOW for attempt in record["attempts"])
        except DuplicateKeyError:
            # The record exists but didn't match, so it's locked, unless another
            # request created it at the same moment: then try again
            if attempts.find_one({"_id": key, "locked_until": {"$gt": now}}):
                return None
    raise RuntimeError("Could not record the sign-in attempt")


def start_attempt(db, account: str) -> bool:
    """
    Count a sign-in attempt. Return False if the account is locked.

    Attempts are counted before the password is checked, so many requests sent
    at once can't all get in ahead of the lock. Call clear_attempts() on success.
    """
    attempts, key, now = _collection(db), _key(account), utc_naive()
    recent = _record_attempt(attempts, key, now)
    if recent == MAX_ATTEMPTS:
        # Later attempts don't match the record while it's locked, so can't extend this
        unlock = now + LOCK_TIME
        attempts.update_one({"_id": key}, {"$set": {"locked_until": unlock, "expires_at": unlock}})
    if recent is None or recent > MAX_ATTEMPTS:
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
