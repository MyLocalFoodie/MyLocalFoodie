# `app.modules.auth`

`permissions_system_module.py` is the one table of which roles can do what, and how far it
reaches. Services ask it instead of checking role IDs themselves:

```python
from app.modules.auth import Access

access = Access(staff_record)
access.can("wages.see")
access.whole_company("costs.see")   # every venue, or only their own?
access.departments("costs.see")     # {"BOH": "Kitchen"}
access.scope("rosters.see")         # exactly how far, such as VENUE
access.outranks(Access(someone))    # are they at a higher level?
```

To change who can do something, edit `PERMISSIONS` and its tests in `tests/test_permissions.py`.

Every feature uses it except onboarding, which still decides for itself. What everyone can do,
such as seeing their own payslips, is at the top of each service.

A Head Chef or Venue Manager can lead more than one venue: `other_venue_ids` on their staff
record, set on their profile by a group executive. Takings and costs use it.

`context_validator.py` is older code that nothing uses.
