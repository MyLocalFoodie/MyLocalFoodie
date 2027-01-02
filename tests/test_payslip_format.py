"""What's printed on a payslip: the address, each line's year to date, and the company's logo."""
import io

import pytest
from PIL import Image

from tests.support.payroll import api, db, flask_app, issue  # noqa: F401  (fixtures)

HOME = {"address": "1 Sample St", "suburb": "Southbank", "state": "VIC", "post_code": "3006"}


def picture(kind="PNG", size=(900, 300), colour=(200, 0, 0, 0)):
    out = io.BytesIO()
    Image.new("RGBA" if kind != "JPEG" else "RGB", size, colour if kind != "JPEG" else colour[:3]).save(out, kind)
    return out.getvalue()


def send(api, who="exec", content=None, name="logo.png"):  # noqa: F811
    return api(who, "PUT", "/logo", data={"logo": (io.BytesIO(picture() if content is None else content), name)})


def test_the_address_is_copied_when_it_is_issued(api, db):  # noqa: F811
    assert issue(api, period_end="2026-12-19").json["address"] == []  # nothing on their record
    db.business_users.update_one({"payroll_id": "cook"}, {"$set": HOME})
    slip = issue(api).json
    db.business_users.update_one({"payroll_id": "cook"}, {"$set": {"address": "2 New St"}})
    assert api("cook", path=f"/{slip['id']}").json["address"] == ["1 Sample St", "Southbank VIC 3006"]
    assert "Sample St" not in api("exec").get_data(as_text=True)  # only on the payslip itself
    assert "Sample St" not in api("exec", path="/employees/L-cook").get_data(as_text=True)


def test_an_address_with_gaps_or_odd_values(api, db):  # noqa: F811
    db.business_users.update_one({"payroll_id": "cook"}, {"$set": {"address": {"x": 1}, "suburb": " Southbank ", "post_code": 3006}})
    assert issue(api).json["address"] == ["Southbank 3006"]


def test_each_line_has_its_year_to_date(api):  # noqa: F811
    def pay(date, *lines, **extra):
        return issue(api, payment_date=date, tax="1", earnings=[
            {"description": name, "hours": hours, "rate": "10"} for name, hours in lines], **extra).json

    pay("2026-06-30", ("Ordinary hours", "9"))  # the tax year before
    pay("2026-07-10", ("Ordinary hours", "5"), ("Overtime", "2"))
    slip = pay("2026-07-20", ("ordinary hours ", "3"), ("Sunday hours", "1"), ("Sunday hours", "1"))
    later = pay("2026-07-30", ("Ordinary hours", "1"), deductions=[])
    assert slip["earnings_to_date"] == [
        {"description": "ordinary hours", "amount": "80.00"}, {"description": "Sunday hours", "amount": "20.00"},
        {"description": "Overtime", "amount": "20.00"}]  # this pay's lines first, then any others this year
    assert sum(float(line["amount"]) for line in slip["earnings_to_date"]) == float(slip["year_to_date"]["gross"])
    assert slip["deductions_to_date"] == [{"description": "Union fees", "paid_to": "Union", "amount": "20.20"}]
    assert later["deductions_to_date"] == slip["deductions_to_date"]
    cancelled = api("exec", "POST", f"/{slip['id']}/cancel", json={"reason": "x"}).json
    assert cancelled["earnings_to_date"] == cancelled["deductions_to_date"] == []


def test_the_logo_is_shown_to_everyone_in_the_company(api):  # noqa: F811
    slip = issue(api).json
    assert slip["logo"] is None and api("exec").json["logo"] is None
    assert api("cook", path="/logo").status_code == 404
    saved = send(api).json
    assert saved["logo"] == api("exec").json["logo"] == api("cook", path=f"/{slip['id']}").json["logo"]
    response = api("cook", path="/logo")
    assert response.mimetype == "image/png" and response.headers["X-Content-Type-Options"] == "nosniff"
    shown = Image.open(io.BytesIO(response.data))
    assert shown.size == (600, 200) and shown.mode == "RGBA" and shown.getpixel((0, 0))[3] == 0  # still see-through
    assert api("rival", path="/logo").status_code == 404 and api("rival").json["logo"] is None
    assert api(None, path="/logo").status_code == 401


def test_a_new_logo_replaces_the_old_one_and_it_can_be_removed(api, db):  # noqa: F811
    first = send(api).json["logo"]
    second = send(api, content=picture("JPEG", (100, 100)), name="logo.jpg").json["logo"]
    assert first != second and db.company_logos.count_documents({}) == 1  # a new address, so the old one isn't shown
    assert Image.open(io.BytesIO(api("exec", path="/logo").data)).size == (100, 100)  # never made bigger
    assert api("exec", "DELETE", "/logo").json == {"logo": None}
    assert api("exec", path="/logo").status_code == 404


def test_only_people_who_issue_payslips_can_change_the_logo(api):  # noqa: F811
    send(api)
    for who in ("senior", "manager", "cook"):
        assert send(api, who).status_code == api(who, "DELETE", "/logo").status_code == 403
        assert "logo" not in api(who).json
    api("rival", "DELETE", "/logo")
    assert api("cook", path="/logo").status_code == 200  # another company's stays


@pytest.mark.parametrize("content, message", [
    (b"", "Choose"), (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "JPEG, PNG or WebP"),
    (picture()[:60], "JPEG, PNG or WebP"), (b"x" * (5 * 1024 * 1024 + 1), "5 MB"),
], ids=["empty", "svg", "broken", "too big"])
def test_bad_logos_are_refused(api, content, message):  # noqa: F811
    response = send(api, content=content)
    assert response.status_code == 400 and message in response.json["error"]
    assert api("exec", "PUT", "/logo").status_code == 400
    assert api("exec").json["logo"] is None
