"""Password login must refuse staff who have been deactivated."""
import mongomock
import pytest
from flask import Flask

from app.utils.auth.auth_utils import USERS_COLLECTION, AuthUtils, hash_password

PASSWORD = "Correct-horse-9!"
PAYROLL_ID, EMAIL = "DK-123456", "sam@example.com"


@pytest.fixture
def staff():
    app = Flask(__name__)
    app.config["MONGO_DB"] = mongomock.MongoClient().db
    with app.app_context():
        yield app.config["MONGO_DB"][USERS_COLLECTION]


@pytest.fixture(scope="module")
def hashed():
    result = hash_password(PASSWORD)
    return result[0] if isinstance(result, tuple) else result


def record(hashed, nested, **extra):
    if nested:
        return {"pay_details": {"payroll_id": PAYROLL_ID, "email_work": EMAIL, "password": hashed}, **extra}
    return {"payroll_id": PAYROLL_ID, "work_email": EMAIL, "password": hashed, **extra}


@pytest.mark.parametrize("nested", [False, True])
@pytest.mark.parametrize("login", [PAYROLL_ID, EMAIL])
@pytest.mark.parametrize("extra, allowed", [({}, True), ({"status": "active"}, True), ({"status": "inactive"}, False)],
                         ids=["no-status", "active", "inactive"])
def test_only_active_staff_can_sign_in(staff, hashed, nested, login, extra, allowed):
    staff.insert_one(record(hashed, nested, **extra))
    assert (AuthUtils.authenticate_user(login, PASSWORD) is not None) is allowed


def test_wrong_password_is_still_refused(staff, hashed):
    staff.insert_one(record(hashed, False, status="active"))
    assert AuthUtils.authenticate_user(PAYROLL_ID, "wrong") is None


def test_reused_email_signs_in_the_active_person(staff, hashed):
    staff.insert_one({**record(hashed, False, status="inactive"), "payroll_id": "DK-000001"})
    staff.insert_one(record(hashed, False, status="active"))
    assert AuthUtils.authenticate_user(EMAIL, PASSWORD)["payroll_id"] == PAYROLL_ID
