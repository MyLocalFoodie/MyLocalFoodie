"""A Head Chef or Sous Chef sees rosters, notices and staff at the venues they lead, and a Head Chef has Maestro across the company."""
import pytest
from mongoengine import disconnect

from app.models.notes.notes_models import Note
from app.models.roster.roster_models import Shift
from app.services.maestro.maestro_access_services import MaestroAccessService
from app.services.notes import notes_services as notes
from app.services.profiles import profiles_services as profiles
from app.services.rostering import rostering_services as rosters
from app.services.staff_directory.directory_services import DirectoryService
from tests.support.database import connect_mock


def person(who, role_id, venue, company="C1", **extra):
    return {"payroll_id": who, "linking_id": f"L-{who}", "first_name": who, "last_name": "Test", "role_id": role_id,
            "company_id": company, "venue_id": venue, "venue_name": venue, "work_area_id": f"K-{venue}",
            "work_area_name": "Kitchen", "employment_details": {"pay_rate": 30}, **extra}


STAFF = [
    person("one", "BOH-EXE-207", "V1"),
    person("two", "BOH-EXE-206", "V1", other_venue_ids=["V2", "V9"]),  # V9 is another company's
    person("placeless", "BOH-EXE-207", None), person("execchef", "BOH-EXE-202", "V1"),
    person("sous", "BOH-SRM-202", "V1"), person("seniorsous", "BOH-SRM-201", "V1", other_venue_ids=["V2"]),
    person("restaurant", "FOH-SRM-303", "V1"),
    person("cook1", "BOH-EMP-201", "V1"), person("cook2", "BOH-EMP-201", "V2"), person("cook3", "BOH-EMP-201", "V3"),
    person("rival", "BOH-EMP-201", "V9", company="C2"),
]
REACH = [("one", {"V1"}), ("two", {"V1", "V2"}), ("execchef", {"V1", "V2", "V3"}), ("sous", {"V1"}), ("seniorsous", {"V1", "V2"})]


@pytest.fixture(autouse=True)
def db(monkeypatch):
    disconnect()
    db = connect_mock("venue_chefs")["venue_chefs"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    for name in ("rostering.rostering", "notes.notes", "profiles.profiles", "staff_directory.directory"):
        monkeypatch.setattr(f"app.services.{name}_services._get_db", lambda: db)
    monkeypatch.setattr("app.services.maestro.maestro_access_services._get_db", lambda: db)
    yield db
    disconnect()


def shift(who):
    return {"linking_id": f"L-{who}", "date": "2026-03-03", "start_time": "09:00", "end_time": "17:00", "status": "draft"}


@pytest.mark.parametrize("who, venues", REACH)
def test_rosters(who, venues):
    service = rosters.RosterService(who)
    assert {v["id"] for v in service.get_week("2026-03-02")["venues"]} == venues
    for cook, venue in (("cook1", "V1"), ("cook2", "V2"), ("cook3", "V3"), ("rival", "V9")):
        if venue in venues:
            service.create_shift(shift(cook))
            week = service.get_week("2026-03-02", venue)
            assert [s["can_edit"] for s in week["shifts"]] == [True] and all(a["can_edit"] for a in week["work_areas"])
        else:
            with pytest.raises(rosters.NotAllowedError):
                service.create_shift(shift(cook))
            with pytest.raises(rosters.NotAllowedError):
                service.get_week("2026-03-02", venue)


def test_a_venue_whose_staff_have_left_stays_on_the_roster(db):
    rosters.RosterService("execchef").create_shift({**shift("cook2"), "status": "published"})
    rosters.RosterService("execchef").create_shift({**shift("cook3"), "status": "published"})
    db.business_users.delete_many({"venue_id": {"$in": ["V2", "V3"]}})
    assert Shift.objects.count() == 2
    assert {v["id"] for v in rosters.RosterService("two").get_week("2026-03-02")["venues"]} == {"V1", "V2"}


@pytest.mark.parametrize("who, venues", REACH)
def test_notices(who, venues):
    service = notes.NotesService(who)
    seen = service.get_notes()
    assert {v["id"] for v in seen["venues"]} == venues and seen["venue_id"] == "V1"
    for venue in ("V1", "V2", "V3", "V9"):
        for place in ({"scope": "venue"}, {"scope": "work_area", "work_area_id": f"K-{venue}"}):
            notice = {"title": "Hello", "venue_id": venue, **place}
            if venue in venues:
                service.create_note(notice)
            else:
                with pytest.raises(notes.NotAllowedError):
                    service.create_note(notice)
    assert Note.objects.count() == 2 * len(venues)


@pytest.mark.parametrize("who, venues", REACH)
def test_staff_records(who, venues):
    service, directory = profiles.ProfilesService(who), DirectoryService()
    viewer = directory.get_viewer(who)
    listed = directory.get_directory(viewer)
    assert {p["venue_name"] for p in listed if p["payroll_id"].startswith("cook")} == venues
    assert all(("employment_details" in p) is ("sous" not in who) for p in listed)  # Sous Chefs don't see pay
    for cook, venue in (("cook1", "V1"), ("cook2", "V2"), ("cook3", "V3")):
        assert bool(directory.get_profile(viewer, cook)) is (venue in venues)
        if venue in venues:
            assert service.update_profile(cook, {"preferred_name": "Sam"})["preferred_name"] == "Sam"
        else:
            for action in (lambda c=cook: service.get_profile(c), lambda c=cook: service.get_photo(c),
                           lambda c=cook: service.update_profile(c, {"preferred_name": "Sam"})):
                with pytest.raises(profiles.NotAllowedError):
                    action()
    assert directory.get_profile(viewer, "rival") is None


def test_a_head_chef_with_no_venue_sees_nobody_else():
    assert DirectoryService().get_directory(DirectoryService().get_viewer("placeless")) == []
    service = profiles.ProfilesService("placeless")
    assert service.get_profile()["is_self"] is True
    with pytest.raises(profiles.NotAllowedError):
        service.get_profile("cook1")
    with pytest.raises(rosters.NotAllowedError):
        rosters.RosterService("placeless").get_week("2026-03-02")


def test_a_restaurant_manager_still_sees_every_venue():
    assert {v["id"] for v in rosters.RosterService("restaurant").get_week("2026-03-02")["venues"]} == {"V1", "V2", "V3"}
    assert len(DirectoryService().get_directory(DirectoryService().get_viewer("restaurant"))) == len(STAFF) - 1


def test_maestro_covers_their_venue_and_the_company():
    service = MaestroAccessService("one")
    assert {v["id"] for v in service.overview()["venues"]} >= {"V1", "V2", "V3"}
    assert service.change_budget({"venue_id": "V3", "limit": 20}) == {"budget": 20.0}
