"""
What every till (POS system) we can link to has in common.

To add a till, write a module like square.py with the same names (ID, NAME, ready,
sign_in_url, finish_sign_in, renew, get_locations, get_days and end_access), then add
it to TILLS in takings_services.py.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict

from cryptography.fernet import Fernet, InvalidToken


class TillError(Exception):
    """The till can't be used right now. The message is shown to the user."""
    status = 502


class TillNotReady(TillError):
    """This app has no account with the till's maker yet."""
    status = 503

    def __init__(self, name: str):
        super().__init__(f"{name} isn't set up for this app yet")


def can_keep_keys() -> bool:
    """Whether TILL_TOKEN_KEY is set to a proper Fernet key."""
    try:
        return bool(_box())
    except (ValueError, TypeError):
        return False


def _box() -> Fernet:
    return Fernet(os.environ.get("TILL_TOKEN_KEY", "").strip())


def lock(keys: Dict[str, Any]) -> str:
    return _box().encrypt(json.dumps(keys).encode()).decode()


def unlock(locked: str) -> Dict[str, Any]:
    try:
        return json.loads(_box().decrypt(locked.encode()))
    except (InvalidToken, ValueError, TypeError) as e:
        raise TillError("The till's link can't be opened any more. Unlink it, then link it again.") from e
