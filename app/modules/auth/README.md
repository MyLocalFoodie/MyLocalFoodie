# `app.modules.auth`

`permissions_system_module.py` is the one table of which roles can do what, and how far it
reaches. Services ask it instead of checking role IDs themselves:

```python
from app.modules.auth import Access

access = Access(staff_record)
access.can("wages.see")
access.whole_company("costs.see")   # every venue, or only their own?
access.departments("costs.see")     # {"BOH": "Kitchen"}
```

To change who can do something, edit `PERMISSIONS` and its tests in `tests/test_permissions.py`.

Takings and costs use it so far. Other features still decide for themselves, in the table at
the top of each service.

`context_validator.py` is older code that nothing uses.
