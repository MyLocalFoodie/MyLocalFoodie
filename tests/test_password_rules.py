"""New passwords must meet the PASSWORD_POLICY_* settings, and pay and leave lookups must load."""
from datetime import datetime, timedelta

import bcrypt
import mongomock
import pytest
from mongoengine import connect, disconnect

from app.models.business_entities.employees_models import Employee, EmployeeCreate
from app.models.business_entities.base_models import SecurityStatus
from app.models.users.business_users_dao import BusinessUserModel
from app.utils.auth import auth_utils

GOOD = "Correct-horse-9!"
BAD = [
    ("Short-horse9", "PASSWORD_POLICY_MIN_LENGTH", "at least 13 characters"),
    ("correct-horse-9!", "PASSWORD_POLICY_REQUIRE_UPPER", "uppercase"),
    ("CORRECT-HORSE-9!", "PASSWORD_POLICY_REQUIRE_LOWER", "lowercase"),
    ("Correct-horse-nine!", "PASSWORD_POLICY_REQUIRE_DIGIT", "digit"),
    ("CorrectHorse99", "PASSWORD_POLICY_REQUIRE_SPECIAL", "special character"),
]


def employee_create(password):
    EmployeeCreate({"password": password})


def employee_set_password(password):
    Employee(security_status=SecurityStatus()).set_password(password)


@pytest.fixture(autouse=True)
def policy(monkeypatch):
    """The .env.example rules, except a 13-character minimum to show the setting is read."""
    monkeypatch.setenv("PASSWORD_POLICY_MIN_LENGTH", "13")
    for rule in ("UPPER", "LOWER", "DIGIT", "SPECIAL"):
        monkeypatch.setenv(f"PASSWORD_POLICY_REQUIRE_{rule}", "true")
    monkeypatch.delenv("PASSWORD_POLICY_SPECIAL_CHARS", raising=False)


@pytest.mark.parametrize("set_password", [auth_utils.hash_password, employee_create, employee_set_password])
@pytest.mark.parametrize("password, setting, message", BAD)
def test_each_rule_is_enforced(set_password, password, setting, message):
    with pytest.raises(ValueError, match=message):
        set_password(password)


@pytest.mark.parametrize("set_password", [auth_utils.hash_password, employee_create, employee_set_password])
def test_a_password_meeting_every_rule_is_accepted(set_password):
    set_password(GOOD)


@pytest.mark.parametrize("password, setting, message", BAD)
def test_each_rule_follows_its_setting(monkeypatch, password, setting, message):
    monkeypatch.setenv(setting, "12" if setting.endswith("LENGTH") else "false")
    assert auth_utils.check_password(auth_utils.hash_password(password), password)


def test_existing_passwords_that_break_the_rules_still_work():
    stored = bcrypt.hashpw(b"oldpassword", bcrypt.gensalt(4)).decode()
    assert auth_utils.check_password(stored, "oldpassword")
    assert not auth_utils.check_password(stored, "wrongpassword")
    assert Employee(hashed_password=stored).verify_password("oldpassword")


def test_google_settings_load():
    assert auth_utils.HAS_GOOGLE_OAUTH


@pytest.fixture
def staff(monkeypatch):
    disconnect()
    connect("password_rules_test", host="mongodb://localhost",
            mongo_client_class=mongomock.MongoClient, uuidRepresentation="standard")
    user = {
        "payroll_id": "DK-123456", "company_id": "C-1", "status": "active",
        "employment_details": {
            "employment_type": "full time", "hired_date": datetime.utcnow() - timedelta(days=400),
            "pay_rate": {"per_annum_rate": 78000},
        },
        "leave_entitlements": {"holiday_accrued": 40, "holiday_taken": 8},
    }
    model = BusinessUserModel()
    model.collection.delete_many({})
    model.collection.insert_one(dict(user))
    monkeypatch.setattr(model, "find_by_payroll_id", lambda payroll_id: user)
    yield model
    disconnect()


def test_leave_summary(staff):
    assert staff.get_leave_summary("DK-123456")["holiday"]["balance"] == 32


def test_payroll_details(staff):
    amounts = staff.get_payroll_details("DK-123456")["period_amounts"]
    assert float(amounts["gross"]) == 3000
    assert 0 < amounts["tax"] < amounts["gross"]


def test_payslip(staff):
    day = datetime(2026, 12, 1)
    payslip = staff.generate_payslip("DK-123456", day, day, day)
    assert payslip["success"], payslip
    assert payslip["earnings"]["gross"] == 3000
    assert payslip["leave"]["holiday"]["balance"] == 32


def test_batch_leave_update(staff):
    assert staff.batch_update_accruals("C-1") == {"success_count": 1, "failed_count": 0, "total_users": 1}
    saved = staff.collection.find_one({"payroll_id": "DK-123456"})
    assert saved["leave_entitlements"]["holiday_accrued"] == pytest.approx(40 + 152 / 26)
