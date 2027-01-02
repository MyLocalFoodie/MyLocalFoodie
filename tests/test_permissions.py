"""The permissions table: what each role can do, and how far it reaches."""
import pytest

from app.modules.auth import DEPARTMENTS, PERMISSIONS, Access
from app.utils.onboarding.onboarding_helper_utils import load_role_mappings

ROLES = {role["role_id"]: role["role"] for levels in load_role_mappings().values() for roles in levels.values() for role in roles}


def access(role_id):
    return Access({"role_id": role_id})


@pytest.mark.parametrize("role_id, costs, wages, company", [
    ("ADM-EXE-101", "BOH FOH GSH ADM", "BOH FOH GSH ADM", True),  # CEO
    ("ADM-EXE-001", "BOH FOH GSH ADM", "BOH FOH GSH ADM", True),  # whoever sets the company up
    ("ADM-MGT-101", "BOH FOH GSH ADM", "BOH FOH GSH ADM", True),  # Finance Manager
    ("FOH-EXE-307", "BOH FOH GSH ADM", "BOH FOH GSH ADM", False),  # Venue Manager
    ("BOH-EXE-201", "BOH", "BOH", True),  # Group Executive Chef
    ("BOH-EXE-202", "BOH", "BOH", False),  # Executive Chef
    ("BOH-EXE-207", "BOH", "BOH", False),  # Head Chef
    ("BOH-SRM-202", "BOH", "BOH", False),  # Sous Chef
    ("BOH-MGT-201", "BOH", "", False),  # Junior Sous Chef
    ("BOH-DPM-201", "", "", False),  # Chef de Partie
    ("FOH-SRM-303", "FOH", "FOH", False),  # Restaurant Manager
    ("FOH-MGT-303", "FOH", "", False),  # Bar Manager
    ("FOH-EMP-304", "", "", False),
])
def test_costs_and_wages_by_role(role_id, costs, wages, company):
    who = access(role_id)
    assert " ".join(who.departments("costs.see")) == costs
    assert " ".join(who.departments("wages.see")) == wages
    assert who.whole_company("costs.see") is company


@pytest.mark.parametrize("role_id", [None, "", "BOH", "EXE", "BOH-EXE", "--", "BOH-XXX-1", "boh-exe-207", 7, "XXX-EMP-1"])
def test_anyone_without_a_real_role_can_do_nothing(role_id):
    assert not any(access(role_id).can(permission) for permission in PERMISSIONS)


def test_an_unknown_department_has_no_costs():
    assert access("XXX-SRM-1").departments("costs.see") == {}


def test_a_permission_has_to_exist():
    with pytest.raises(KeyError):
        access("ADM-EXE-101").can("costs.sea")


def test_wages_and_targets_never_reach_further_than_costs():
    for role_id in ROLES:
        who = access(role_id)
        for permission in ("wages.see", "costs.set_targets"):
            assert set(who.departments(permission)) <= set(who.departments("costs.see"))


def test_every_rule_is_for_a_role_or_level_that_exists():
    departments_and_levels = {role_id.rsplit("-", 1)[0] for role_id in ROLES}
    levels = {key.split("-")[1] for key in departments_and_levels}
    for rules in PERMISSIONS.values():
        assert set(rules) <= set(ROLES) | departments_and_levels | levels
    assert {key.split("-")[0] for key in departments_and_levels} == set(DEPARTMENTS)


def test_restaurant_manager_is_one_role():
    assert [role_id for role_id, name in ROLES.items() if name == "Restaurant Manager"] == ["FOH-SRM-303"]
