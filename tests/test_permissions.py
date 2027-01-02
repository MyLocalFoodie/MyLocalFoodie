"""The permissions table: what each role can do, and how far it reaches."""
import pytest

from app.modules.auth import COMPANY, DEPARTMENT, DEPARTMENTS, PERMISSIONS, VENUE, WORK_AREA, Access
from app.utils.onboarding.onboarding_helper_utils import load_role_mappings

ROLES = {role["role_id"]: role["role"] for levels in load_role_mappings().values() for roles in levels.values() for role in roles}
VENUE_HEADS = {  # Chefs de Cuisine, Head Chef, General, Hotel and Venue Managers
    "BOH-EXE-205", "BOH-EXE-206", "BOH-EXE-207", "FOH-EXE-301", "FOH-EXE-304", "FOH-EXE-307", "GSH-EXE-405"}
VENUE_SENIORS = {  # Sous Chefs and every senior manager in front of house and guest services
    "BOH-SRM-201", "BOH-SRM-202", "FOH-SRM-301", "FOH-SRM-302", "FOH-SRM-303", "FOH-SRM-304", "FOH-SRM-305",
    "GSH-SRM-401", "GSH-SRM-402", "GSH-SRM-403", "GSH-SRM-404"}


def access(role_id):
    return Access({"role_id": role_id})


@pytest.mark.parametrize("role_id, costs, wages, company", [
    ("ADM-EXE-101", "BOH FOH GSH ADM", "BOH FOH GSH ADM", True),  # CEO
    ("ADM-EXE-001", "BOH FOH GSH ADM", "BOH FOH GSH ADM", True),  # whoever sets the company up
    ("ADM-MGT-101", "BOH FOH GSH ADM", "BOH FOH GSH ADM", True),  # Finance Manager
    ("FOH-EXE-307", "BOH FOH GSH ADM", "BOH FOH GSH ADM", False),  # Venue Manager
    ("BOH-EXE-201", "BOH", "BOH", True),  # Group Executive Chef
    ("BOH-EXE-202", "BOH", "BOH", True),  # Executive Chef
    ("BOH-EXE-203", "BOH", "BOH", True),  # Executive Sous Chef
    ("BOH-EXE-204", "BOH", "BOH", True),  # Executive Sous Chef Banquets
    ("BOH-EXE-205", "BOH", "BOH", False),  # Chef de Cuisine Banquets
    ("BOH-EXE-206", "BOH", "BOH", False),  # Chef de Cuisine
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


@pytest.mark.parametrize("permission, reach", [  # department doesn't matter for these
    ("rosters.see", {"EXE": COMPANY, "SRM": COMPANY, "MGT": VENUE, "DPM": VENUE}),
    ("calendars.see", {"EXE": COMPANY, "SRM": COMPANY, "MGT": VENUE, "DPM": VENUE}),
    ("rosters.change", {"EXE": COMPANY, "SRM": VENUE, "MGT": WORK_AREA, "DPM": WORK_AREA}),
    ("timesheets.approve", {"EXE": COMPANY, "SRM": VENUE, "MGT": WORK_AREA, "DPM": WORK_AREA}),
    ("notices.see", {"EXE": COMPANY, "SRM": VENUE}),
    ("notices.post_to_venue", {"EXE": COMPANY, "SRM": VENUE}),
    ("notices.post_to_work_area", {"EXE": COMPANY, "SRM": VENUE, "MGT": WORK_AREA, "DPM": WORK_AREA, "SDM": WORK_AREA}),
    ("recipes.edit", {"EXE": DEPARTMENT, "SRM": DEPARTMENT, "MGT": WORK_AREA, "DPM": WORK_AREA}),
    ("recipes.remove_from_venue", {"EXE": DEPARTMENT, "SRM": DEPARTMENT}),
    ("staff.see", {"EXE": COMPANY, "SRM": COMPANY}),
    ("staff.see_pay", {"EXE": COMPANY}),
    ("staff.change", {"EXE": COMPANY, "SRM": COMPANY}),
    ("maestro.manage", {"EXE": COMPANY, "SRM": VENUE, "MGT": VENUE}),
    ("maestro.change_budget", {"EXE": COMPANY, "SRM": VENUE}),
    ("calendars.change_venue", {"EXE": VENUE, "SRM": VENUE}),
])
def test_what_each_level_can_do(permission, reach):
    for role_id in ROLES:
        who = access(role_id)
        leads_a_venue = role_id in VENUE_HEADS and not permission.startswith(("maestro", "recipes"))
        if role_id in VENUE_SENIORS and permission in ("rosters.see", "calendars.see", "staff.see", "staff.change"):
            leads_a_venue = True
        assert who.scope(permission) == (VENUE if leads_a_venue else reach.get(who.level)), role_id


def test_payslips_job_descriptions_and_calendars_have_named_roles():
    can = lambda permission: {r for r in ROLES if access(r).can(permission)}  # noqa: E731
    level = lambda *levels: {r for r in ROLES if r.split("-")[1] in levels}  # noqa: E731
    assert can("payslips.issue") == level("EXE") | {
        "ADM-SRM-101", "ADM-MGT-101", "ADM-DPM-101", "ADM-DPM-108", "ADM-EMP-104"}
    assert can("job_descriptions.write") == level("EXE", "SRM", "MGT") | {"ADM-DPM-106"}
    assert {r for r in ROLES if access(r).scope("job_descriptions.write") == COMPANY} == level("EXE") | {
        "ADM-SRM-104", "ADM-MGT-106", "ADM-DPM-106"}
    assert can("calendars.change_company") == {r for r in ROLES if r.startswith(("ADM-EXE", "ADM-SRM"))}
    assert can("calendars.change_work_area") == level("EXE", "SRM", "MGT")


def test_ranks_go_up_the_ladder():
    ladder = [access(role_id) for role_id in ("BOH-EMP-201", "BOH-SDM-201", "BOH-DPM-201", "BOH-MGT-201", "BOH-SRM-202", "BOH-EXE-207")]
    assert [who.rank for who in ladder] == [0, 1, 2, 3, 4, 5]
    assert ladder[3].outranks(ladder[2]) and not ladder[3].outranks(ladder[3]) and access(None).rank == 0
