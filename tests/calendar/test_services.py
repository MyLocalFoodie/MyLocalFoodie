"""Calendar persistence, audit fields and invitation lifecycle."""
from datetime import timedelta
import pytest

from app.services.calendar.calendar_services import (
    CalendarService, CalendarEventService, InvitationService,
    UnauthorizedError, InvalidStateError,
)


@pytest.mark.parametrize("kind", ["company", "venue", "work_area", "user"])
def test_calendar_round_trip(db, admin_executive_a, user_company_b, kind):
    owner = admin_executive_a
    calendar = CalendarService.create_calendar(owner, kind, "Bookings")
    key = str(calendar.id)
    assert CalendarService.get_calendar_by_id(owner, key).display_name == "Bookings"
    assert calendar in CalendarService.list_calendars_for_user(owner, kind)
    CalendarService.update_calendar(owner, key, display_name="Events", company_id="other")
    calendar.reload()
    assert calendar.display_name == "Events"
    assert calendar.company_id == owner.company_id
    assert calendar.updated_by_payroll_id == owner.payroll_id
    assert not CalendarService.list_calendars_for_user(user_company_b, kind)
    with pytest.raises(UnauthorizedError):
        CalendarService.get_calendar_by_id(user_company_b, key)
    with pytest.raises(UnauthorizedError):
        CalendarService.update_calendar(user_company_b, key, display_name="Changed")


@pytest.fixture
def meeting(db, admin_executive_a, tomorrow):
    return CalendarEventService.create_event(
        admin_executive_a, "company", "Meeting", tomorrow, tomorrow + timedelta(hours=1)
    )


def test_event_lifecycle(meeting, admin_executive_a, user_company_b):
    owner = admin_executive_a
    key = str(meeting.id)
    assert CalendarEventService.get_event_by_id(owner, key).title == "Meeting"
    with pytest.raises(UnauthorizedError):
        CalendarEventService.update_event(user_company_b, key, title="Changed")
    CalendarEventService.update_event(owner, key, title="Team meeting")
    assert meeting.reload().title == "Team meeting"
    CalendarEventService.delete_event(owner, key)
    assert meeting.reload().deleted_at is not None
    assert not CalendarEventService.list_events_in_range(owner)


@pytest.mark.parametrize("action,status", [("accept_invitation", "ACCEPTED"),
                                           ("decline_invitation", "DECLINED")])
def test_invitation(meeting, admin_executive_a, regular_user_a, action, status):
    owner, guest = admin_executive_a, regular_user_a
    invite = InvitationService.create_invitation(owner, str(meeting.id), guest.payroll_id)
    key = str(invite.id)
    assert invite.status == "NEW"
    with pytest.raises(UnauthorizedError):
        InvitationService.send_invitation(guest, key)
    assert InvitationService.send_invitation(owner, key).status == "SENT"
    respond = getattr(InvitationService, action)
    with pytest.raises(UnauthorizedError):
        respond(owner, key)
    assert respond(guest, key).status == status
    with pytest.raises(InvalidStateError):
        respond(guest, key)


def test_invitations_are_company_scoped(meeting, admin_executive_a, regular_user_a, user_company_b):
    from app.services.calendar.calendar_services import NotFoundError

    invite = InvitationService.create_invitation(
        admin_executive_a, str(meeting.id), regular_user_a.payroll_id
    )
    key = str(invite.id)
    user_company_b.payroll_id = admin_executive_a.payroll_id
    with pytest.raises(NotFoundError):
        InvitationService.send_invitation(user_company_b, key)
    InvitationService.send_invitation(admin_executive_a, key)
    user_company_b.payroll_id = regular_user_a.payroll_id
    assert not InvitationService.list_invitations_for_guest(user_company_b)
    with pytest.raises(NotFoundError):
        InvitationService.accept_invitation(user_company_b, key)
    assert invite.reload().status == "SENT"
