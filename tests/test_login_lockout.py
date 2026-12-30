"""Repeated failed sign-ins lock the account, whichever browser they come from."""
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import bcrypt
import mongomock
import pytest

import app.utils.auth.login_lockout as lockout
from app.config.mongo.mongoDB_config import create_indexes
from app.utils.auth.auth_utils import USERS_COLLECTION
from tests.support.auth import build_test_app

PASSWORD = "Correct-horse-9!"
PAYROLL_ID, EMAIL = "DK-123456", "sam@example.com"


class Clock(datetime):
    offset = timedelta()

    @classmethod
    def utcnow(cls):
        return datetime.now(UTC).replace(tzinfo=None) + cls.offset


@pytest.fixture(scope="module")
def hashed():
    # The lowest cost keeps these tests quick; each one signs in many times
    return bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(4)).decode()


@pytest.fixture(params=["flat", "nested"])
def app(request, monkeypatch, hashed):
    app = build_test_app(monkeypatch)
    app.config["MONGO_DB"] = mongomock.MongoClient().db
    create_indexes(app.config["MONGO_DB"])
    monkeypatch.setattr(lockout, "utc_naive", Clock.utcnow)
    monkeypatch.setattr(Clock, "offset", timedelta())
    user = {"payroll_id": PAYROLL_ID, "work_email": EMAIL, "password": hashed}
    if request.param == "nested":
        user = {"pay_details": {
            "payroll_id": PAYROLL_ID, "email_work": EMAIL, "password": hashed}}
    app.config["MONGO_DB"][USERS_COLLECTION].insert_one(user)
    return app


def sign_in(app, user_id=PAYROLL_ID, password="wrong"):
    # A new client each time, so no cookies are carried over
    return app.test_client().post(
        "/auth/login", json={"user_id": user_id, "password": password}).status_code


def wait(**time):
    Clock.offset += timedelta(**time)


def test_locks_after_five_failures_even_with_the_right_password(app):
    assert [sign_in(app) for _ in range(6)] == [401] * 5 + [429]
    assert sign_in(app, password=PASSWORD) == 429
    assert sign_in(app, "DK-999999") == 401  # others aren't affected


def test_email_and_payroll_id_count_together(app):
    assert [sign_in(app, u) for u in (EMAIL, PAYROLL_ID) * 3] == [401] * 5 + [429]


def test_lock_ends_after_15_minutes_and_retries_do_not_extend_it(app):
    for _ in range(5):
        sign_in(app)
    wait(minutes=14)
    assert sign_in(app, password=PASSWORD) == 429
    wait(minutes=1, seconds=1)
    assert sign_in(app, password=PASSWORD) == 200


def test_success_resets_the_count(app):
    for _ in range(2):
        assert [sign_in(app) for _ in range(4)] == [401] * 4
        assert sign_in(app, password=PASSWORD) == 200


def test_old_failures_are_forgotten(app):
    assert [sign_in(app) for _ in range(4)] == [401] * 4
    wait(minutes=5, seconds=1)
    assert [sign_in(app) for _ in range(4)] == [401] * 4


def test_the_five_minutes_are_rolling(app):
    assert sign_in(app) == 401
    wait(minutes=4, seconds=59)
    assert [sign_in(app) for _ in range(3)] == [401] * 3
    wait(seconds=2)  # only the first failure is now too old to count
    assert [sign_in(app) for _ in range(3)] == [401, 401, 429]


def test_unknown_accounts_lock_the_same_way(app):
    for user_id in ("DK-999999", "nobody@example.com", "x" * 5000):
        assert [sign_in(app, user_id) for _ in range(6)] == [401] * 5 + [429]


def test_database_failure_does_not_let_anyone_in(app, monkeypatch):
    def fail(*_):
        raise RuntimeError("database down")
    monkeypatch.setattr(lockout, "start_attempt", fail)
    assert sign_in(app, password=PASSWORD) == 500


@pytest.mark.parametrize("user_id, password", [({"$ne": ""}, "x"), (PAYROLL_ID, ["x"]), ("  ", "x")])
def test_only_text_is_accepted(app, user_id, password):
    assert sign_in(app, user_id, password) == 400


def test_parallel_guesses_cannot_get_ahead_of_the_lock(app):
    db = app.config["MONGO_DB"]
    with ThreadPoolExecutor(20) as pool:
        allowed = list(pool.map(lambda _: lockout.start_attempt(db, PAYROLL_ID), range(100)))
    assert sum(allowed) == lockout.MAX_ATTEMPTS


def test_compact_payroll_sign_in_shares_account_lockout(app):
    compact = PAYROLL_ID.replace("-", "").lower()
    assert sign_in(app, compact, PASSWORD) == 200
    for identifier in [compact, PAYROLL_ID, EMAIL, compact, PAYROLL_ID]:
        assert sign_in(app, identifier) == 401
    assert sign_in(app, compact, PASSWORD) == 429
