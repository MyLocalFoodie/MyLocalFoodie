"""
Square. See developer.squareup.com/docs: OAuth code flow, Locations and Orders.

Needs SQUARE_APPLICATION_ID, SQUARE_APPLICATION_SECRET and TILL_TOKEN_KEY. Set
SQUARE_ENVIRONMENT to "sandbox" to use Square's test system. The redirect address to
enter at Square is https://<this site>/takings/linked
"""
from __future__ import annotations

import logging
import os
from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import requests

from app.services.takings.tills import TillError, can_keep_keys

logger = logging.getLogger(__name__)

ID, NAME = "square", "Square"
SETTINGS = ("SQUARE_APPLICATION_ID", "SQUARE_APPLICATION_SECRET", "TILL_TOKEN_KEY")
VERSION = "2026-12-16"
SCOPES = "ORDERS_READ MERCHANT_PROFILE_READ"  # read only
PAGE_SIZE, MOST_PAGES = 500, 60


def _now() -> datetime:
    return datetime.now(UTC)


def _setting(name: str) -> str:
    return os.environ.get(name, "").strip()


def ready() -> bool:
    return all(map(_setting, SETTINGS)) and can_keep_keys()


def _base() -> str:
    return f"https://connect.squareup{'sandbox' if _setting('SQUARE_ENVIRONMENT') == 'sandbox' else ''}.com"


def _ask(method: str, path: str, body: Optional[Dict[str, Any]] = None, authorization: str = "") -> Dict[str, Any]:
    headers = {"Square-Version": VERSION, **({"Authorization": authorization} if authorization else {})}
    try:
        response = requests.request(method, _base() + path, headers=headers, json=body, timeout=15)
        data = response.json()
    except (requests.RequestException, ValueError) as e:
        logger.error("Couldn't reach Square for %s: %s", path, type(e).__name__)
        raise TillError("Couldn't reach Square. Try again later.") from e
    if response.ok and isinstance(data, dict):
        return data
    logger.error("Square refused %s with %s", path, response.status_code)
    if response.status_code in (401, 403):
        raise TillError("Square no longer lets us read your sales. Unlink it, then link it again.")
    raise TillError("Square couldn't do that right now. Try again later.")


def sign_in_url(state: str) -> str:
    return f"{_base()}/oauth2/authorize?" + urlencode({
        "client_id": _setting("SQUARE_APPLICATION_ID"), "scope": SCOPES, "session": "false", "state": state})


def _get_keys(**grant: str) -> Tuple[Dict[str, Any], datetime]:
    data = _ask("POST", "/oauth2/token", {
        "client_id": _setting("SQUARE_APPLICATION_ID"), "client_secret": _setting("SQUARE_APPLICATION_SECRET"), **grant})
    try:
        expires = datetime.fromisoformat(data["expires_at"])
        return {"access": data["access_token"], "refresh": data["refresh_token"]}, expires
    except (KeyError, TypeError, ValueError) as e:
        raise TillError("Square's answer wasn't complete. Try linking it again.") from e


def finish_sign_in(code: str) -> Tuple[Dict[str, Any], datetime]:
    """The keys for this seller, and when they expire."""
    return _get_keys(grant_type="authorization_code", code=code)


def renew(keys: Dict[str, Any]) -> Tuple[Dict[str, Any], datetime]:
    return _get_keys(grant_type="refresh_token", refresh_token=keys["refresh"])


def get_locations(keys: Dict[str, Any]) -> List[Dict[str, str]]:
    found = _ask("GET", "/v2/locations", authorization=f"Bearer {keys['access']}").get("locations") or []
    return [{"id": place["id"], "name": place.get("name") or "Unnamed location",
             "timezone": place.get("timezone") or "UTC", "currency": place.get("currency") or ""}
            for place in found if place.get("status") == "ACTIVE"]


def today(location: Dict[str, str]) -> date:
    return _now().astimezone(ZoneInfo(location["timezone"])).date()


def _taken(order: Dict[str, Any]) -> int:
    """Cents taken for one order, with tax and after refunds, without tips."""
    amount = lambda money: int((money or {}).get("amount") or 0)  # noqa: E731
    net = order.get("net_amounts")
    if net:
        return amount(net.get("total_money")) - amount(net.get("tip_money"))
    back = order.get("return_amounts") or {}
    return (amount(order.get("total_money")) - amount(order.get("total_tip_money"))
            - amount(back.get("total_money")) + amount(back.get("tip_money")))


def get_days(keys: Dict[str, Any], location: Dict[str, str], first: date, last: date) -> Dict[date, int]:
    """Cents taken each day from first to last, by the venue's own clock. Days without orders are left out."""
    zone = ZoneInfo(location["timezone"])
    midnight = lambda day: datetime.combine(day, time(), zone)  # noqa: E731
    body = {
        "location_ids": [location["id"]], "limit": PAGE_SIZE,
        "query": {
            "filter": {
                "state_filter": {"states": ["COMPLETED"]},
                "date_time_filter": {"closed_at": {
                    "start_at": midnight(first).isoformat(),
                    "end_at": (midnight(last + timedelta(days=1)) - timedelta(milliseconds=1)).isoformat()}},
            },
            "sort": {"sort_field": "CLOSED_AT", "sort_order": "ASC"},
        },
    }
    days: Dict[date, int] = defaultdict(int)
    for _ in range(MOST_PAGES):
        data = _ask("POST", "/v2/orders/search", body, f"Bearer {keys['access']}")
        for order in data.get("orders") or []:
            day = datetime.fromisoformat(order["closed_at"]).astimezone(zone).date()
            if first <= day <= last:
                days[day] += _taken(order)
        if not data.get("cursor"):
            return dict(days)
        body = {**body, "cursor": data["cursor"]}
    raise TillError("There are too many sales to read at once. Enter these days by hand.")


def end_access(keys: Dict[str, Any]) -> None:
    _ask("POST", "/oauth2/revoke", {"client_id": _setting("SQUARE_APPLICATION_ID"), "access_token": keys["access"]},
         f"Client {_setting('SQUARE_APPLICATION_SECRET')}")
