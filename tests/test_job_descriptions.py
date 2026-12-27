"""Job descriptions: who reads and writes them, and confirming they've been read."""
import json

import mongomock
import pytest
from mongoengine import connect, disconnect

from app import create_app
from app.models.job_descriptions.job_descriptions_models import JobDescription, JobDescriptionConfirmation
from app.services.job_descriptions import job_descriptions_services as services

API = "/api/v1/job-descriptions"
COOK, SOUS, WAITER = "BOH-EMP-201", "BOH-SRM-201", "FOH-EMP-301"


def person(payroll_id, role_id, company="C1", **extra):
    return {"payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id.title(),
            "last_name": "Test", "role_id": role_id, "company_id": company, "company_name": f"Company {company}",
            "password": "SECRET", **extra}


STAFF = [
    person("exec", "FOH-EXE-301"), person("hr", "ADM-DPM-106"), person("sous", SOUS),
    person("junior", "BOH-MGT-201"), person("partie", "BOH-DPM-201"), person("cook", COOK),
    person("waiter", WAITER), person("rival", "BOH-EXE-202", company="C2"), person("gone", COOK, status="inactive"),
]
JOB = {
    "job_title": "Commis Chef", "job_type": "Full-time", "location": "Main kitchen", "supervisor": "Sous Chef",
    "job_description": "Prepares food.", "main_duties": ["Prep vegetables", " ", "Clean down "],
    "qualifications": [], "experience_summary": "", "skills": ["Knife skills"], "performance_goals": [], "version": None,
}


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture
def db(monkeypatch):
    disconnect()
    db = connect("jobs_test", host="mongodb://localhost", mongo_client_class=mongomock.MongoClient)["jobs_test"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    monkeypatch.setattr(services, "_get_db", lambda: db)
    yield db
    disconnect()


@pytest.fixture
def api(flask_app, db):
    def call(who, method="GET", path="", **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"{API}{path}", method=method, **kwargs)
    return call


def save(api, who="exec", role=COOK, **changes):
    return api(who, "PUT", f"/{role}", json={**JOB, **changes})


@pytest.mark.parametrize("who,role,read,write", [
    ("exec", COOK, 200, 200), ("exec", "FOH-EXE-301", 200, 200),  # the whole company, own role included
    ("hr", COOK, 200, 200), ("hr", "BOH-EXE-202", 200, 200),
    ("sous", COOK, 200, 200), ("sous", "BOH-MGT-201", 200, 200),
    ("sous", SOUS, 200, 403),  # own role: reads only
    ("sous", "BOH-SRM-202", 404, 404), ("sous", "BOH-EXE-202", 404, 404),  # same level and above
    ("sous", WAITER, 404, 404),  # another department
    ("junior", COOK, 200, 200),
    ("partie", COOK, 200, 403),
    ("cook", COOK, 200, 403), ("cook", "BOH-EMP-202", 404, 404), ("cook", "BOH-SRM-201", 404, 404),
    ("exec", "BOH-EMP-999", 404, 404),
])
def test_who_reads_and_writes(api, who, role, read, write):
    assert api(who, path=f"/{role}").status_code == read
    assert save(api, who, role).status_code == write
    assert JobDescription.objects.count() == (write == 200)


def test_sign_in_and_active_account_needed(api):
    assert api(None).status_code == 401
    assert api("gone").status_code == 403


def test_companies_are_separate(api):
    save(api)
    assert api("rival", path=f"/{COOK}").json["description"] is None
    assert save(api, "rival", job_title="Other").status_code == 200
    assert api("cook", path=f"/{COOK}").json["description"]["job_title"] == "Commis Chef"
    assert [s["name"] for s in api("rival", path="/BOH-EMP-202").json["starters"]][2:] == ["Other"]


def test_overview(api):
    save(api)
    data = api("sous").json
    roles = {r["id"]: r for r in data["roles"]}
    assert roles[COOK] == {"id": COOK, "name": "Commis Chef", "group": "Employee", "written": True, "staff": 1, "can_edit": True}
    assert {r[:3] for r in roles} == {"BOH"} and SOUS not in roles
    assert data["mine"]["written"] is False
    assert api("cook").json == {"roles": [], "mine": {
        "role_id": COOK, "role_name": "Commis Chef", "written": True, "confirmed": False}}


def test_confirming(api):
    save(api)
    confirm = lambda who, version: api(who, "POST", f"/{COOK}/confirm", json={"version": version})
    assert confirm("sous", 1).status_code == 403  # not their role
    assert confirm("cook", 2).status_code == 400
    assert confirm("cook", 1).json["confirmed_at"]
    assert confirm("cook", 1).status_code == 200  # twice is harmless
    assert [(p["name"], bool(p["confirmed_at"])) for p in api("sous", path=f"/{COOK}").json["staff"]] == [("Cook Test", True)]
    assert "staff" not in api("cook", path=f"/{COOK}").json and "staff" not in api("partie", path=f"/{COOK}").json

    # Saving without changing anything keeps it confirmed, but a change asks again
    assert save(api, version=1).json["description"]["version"] == 1
    assert api("cook").json["mine"]["confirmed"] is True
    assert save(api, version=1, job_description="Cooks food.").json["description"]["version"] == 2
    assert api("cook").json["mine"]["confirmed"] is False
    # What they agreed to is kept
    assert JobDescriptionConfirmation.objects.get().content["job_description"] == "Prepares food."


def test_someone_elses_changes_are_not_overwritten(api):
    save(api)
    assert save(api).status_code == 400
    save(api, version=1, job_title="Changed")
    assert "Someone else" in save(api, version=1, job_title="Mine").json["error"]
    assert JobDescription.objects.get().job_title == "Changed"


def test_blank_lines_are_dropped(api):
    assert save(api).json["description"]["main_duties"] == ["Prep vegetables", "Clean down"]


@pytest.mark.parametrize("changes", [
    {"job_title": " "}, {"job_title": 5}, {"job_title": "x" * 101}, {"job_type": "Volunteer"}, {"job_type": []},
    {"job_description": ""}, {"main_duties": []}, {"main_duties": "Cook"}, {"main_duties": [{}]},
    {"skills": ["x"] * 41}, {"skills": ["x" * 301]}, {"location": "x" * 301},
])
def test_bad_details_are_refused(api, changes):
    assert save(api, **changes).status_code == 400
    assert JobDescription.objects.count() == 0


@pytest.mark.parametrize("body", [None, [], "x"])
def test_missing_details_are_refused(api, body):
    assert api("exec", "PUT", f"/{COOK}", json=body).status_code == 400


def test_samples_can_be_saved_as_they_are(api):
    samples = json.loads(services.STARTERS.read_text(encoding="utf-8"))
    assert len(samples) == 2
    for sample, role in zip(samples, (COOK, SOUS)):
        assert set(sample) == set(services.CONTENT)
        assert save(api, role=role, **sample).status_code == 200


def test_staff_details_are_not_leaked(api):
    save(api)
    assert "SECRET" not in api("exec", path=f"/{COOK}").get_data(as_text=True)
