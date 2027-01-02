"""Who sees which venue and work area calendars: the same people who see that roster."""
from datetime import timedelta

import pytest

from app.services.calendar.calendar_services import CalendarEventService, CalendarService, UnauthorizedError

V1, V2 = {"V1 BAR", "V1 KITCHEN"}, {"V2 BAR", "V2 KITCHEN"}


def person(role_id, venue="V1", area="BAR", company="C1", **extra):
    return {"payroll_id": f"{role_id}-{venue}", "linking_id": "L", "company_id": company, "company_name": company,
            "venue_id": venue, "venue_name": venue, "work_area_id": area, "work_area_name": area,
            "role_id": role_id, "role_name": "Role", **extra}


@pytest.fixture
def shared(db, tomorrow):
    """A calendar and an event for every venue and work area. Work area IDs repeat between venues."""
    made = {}
    for company, venue in (("C1", "V1"), ("C1", "V2"), ("C2", "V9")):
        for kind, area in (("venue", "BAR"), ("work_area", "BAR"), ("work_area", "KITCHEN")):
            name = venue if kind == "venue" else f"{venue} {area}"
            owner = person("ADM-EXE-101", venue, area, company)
            CalendarService.create_calendar(owner, kind, name)
            made[name] = CalendarEventService.create_event(owner, kind, name, tomorrow, tomorrow + timedelta(hours=1))
    return made


@pytest.mark.parametrize("who, seen", [
    (person("FOH-EMP-304"), {"V1", "V1 BAR"}),
    (person("FOH-SDM-301"), {"V1", "V1 BAR"}),
    (person("FOH-MGT-303"), {"V1"} | V1),  # Bar Manager
    (person("BOH-EXE-207", area="KITCHEN"), {"V1"} | V1),  # Head Chef
    (person("BOH-EXE-207", area="KITCHEN", other_venue_ids=["V2", "V9"]), {"V1", "V2"} | V1 | V2),
    (person("FOH-EXE-301"), {"V1"} | V1),  # General Manager
    (person("FOH-EXE-303"), {"V1", "V2"} | V1 | V2),  # Director of Operations
])
def test_calendars_and_events_follow_the_roster(shared, who, seen):
    assert {c.display_name for c in CalendarService.list_calendars_for_user(who)} == seen
    assert {e.title for e in CalendarEventService.list_events_in_range(who)} == seen
    for name, event in shared.items():
        if name in seen:
            assert CalendarEventService.get_event_by_id(who, str(event.id)).title == name
        else:
            with pytest.raises(UnauthorizedError):
                CalendarEventService.get_event_by_id(who, str(event.id))


def test_seeing_a_calendar_is_not_changing_it(shared):
    bar_manager = person("FOH-MGT-303")
    assert CalendarEventService.update_event(bar_manager, str(shared["V1 BAR"].id), title="Tasting").title == "Tasting"
    for name in ("V1 KITCHEN", "V2 BAR", "V1"):  # V2 BAR has the same work area ID, at another venue
        with pytest.raises(UnauthorizedError):
            CalendarEventService.update_event(bar_manager, str(shared[name].id), title="Tasting")
