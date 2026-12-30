"""Scope checks shared by calendar reads and writes."""
import pytest
from app.api.v1.features.calendar.services.calendar_access_services import (
    can_user_read_calendar, can_user_write_to_calendar,
)


@pytest.mark.parametrize("kind", ["company", "venue", "work_area", "user"])
def test_company_boundary_even_for_matching_identifiers(admin_executive_a, kind):
    user = admin_executive_a
    scope = dict(
        calendar_type=kind, user_role_id=user.role_id, user_payroll_id=user.payroll_id,
        user_company_id=user.company_id, user_venue_id=user.venue_id,
        user_work_area_id=user.work_area_id, calendar_company_id="unrelated",
        calendar_venue_id=user.venue_id, calendar_work_area_id=user.work_area_id,
        calendar_owner_payroll_id=user.payroll_id,
    )
    assert not can_user_read_calendar(**scope).allowed
    assert not can_user_write_to_calendar(**scope).can_write
