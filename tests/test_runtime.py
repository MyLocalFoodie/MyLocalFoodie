"""Application contracts shared by local development and deployment."""
import secrets
import time
from unittest.mock import Mock

import pytest
from flask import url_for
from pymongo.errors import ServerSelectionTimeoutError

from app import create_app
from app.config.base_config import ProductionConfig, get_config, validate_flask_config


@pytest.fixture(scope="module")
def runtime():
    return create_app("testing")


def test_unknown_environment_is_rejected():
    with pytest.raises(ValueError, match="FLASK_ENV"):
        get_config("prodution")


def test_production_rejects_missing_secret(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")


def test_production_secret_validation(monkeypatch, runtime):
    monkeypatch.setenv("SECRET_KEY", secrets.token_hex(32))
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    assert validate_flask_config(runtime, ProductionConfig)


def test_mongo_readiness(runtime):
    client = runtime.test_client()
    assert client.get("/healthz").json == {"status": "ok"}
    assert client.get("/readyz").json == {"status": "ready"}
    assert runtime.extensions["mongodb"].db.name.startswith("food_test_")


@pytest.mark.parametrize("failure", ["missing", "timeout"])
def test_health_independent_of_database(runtime, monkeypatch, failure):
    manager = Mock()
    manager.client.admin.command.side_effect = ServerSelectionTimeoutError("private details")
    monkeypatch.setitem(runtime.extensions, "mongodb", manager if failure == "timeout" else None)
    client = runtime.test_client()
    assert client.get("/healthz").status_code == 200
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json == {"status": "unavailable"}


@pytest.mark.parametrize("alias,path", [
    ("root_redirect", "/"),
    ("resources_venue_history", "/resources/venue/history"),
    ("resources_venue_sequence", "/resources/venue/sequence"),
    ("resources_venue_emergency", "/resources/venue/emergency"),
])
def test_legacy_links(runtime, alias, path):
    with runtime.test_request_context():
        assert url_for("navigation." + alias) == path
    assert runtime.test_client().get(path).status_code in (200, 302)


def test_calendar_identity():
    from app.api.v1.features.calendar.services import calendar_services as current
    from app.services.calendar import calendar_services as legacy
    for name in current.__all__:
        assert getattr(legacy, name) is getattr(current, name)


@pytest.mark.parametrize("feature", [True, False])
def test_agent_response_adapter(feature, monkeypatch, tmp_path):
    if feature:
        from app.api.v1.features.chatbot.openai_api import multi_agent_orchestrator as agents
        from app.api.v1.features.chatbot.openai_api import responses
    else:
        from app.api.v1.chatbot import multi_agent_orchestrator as agents
        from app.api.v1.chatbot import responses

    generate = Mock(return_value=responses.ChatResponse(text="ok", usage_tokens_total=9))
    monkeypatch.setattr(responses, "generate_response", generate)
    agent = agents.create_orchestrator(tmp_path, tmp_path)
    result = agent._execute_single_agent("hello", "demo", [], None, None, time.perf_counter())
    assert result.primary_response == "ok"
    assert result.total_tokens == 9
    assert isinstance(generate.call_args.kwargs["messages"][0], responses.ChatMessage)


def test_permissions_and_session_queries():
    from bson import ObjectId
    from app.api.v1.features.repositories.query_builder import PermissionQueryBuilder, UserQueryBuilder

    uid = ObjectId()
    permission = PermissionQueryBuilder.build_permission_check_pipeline(str(uid), "view")
    assert any(step.get("$project", {}).get("has_permission") == {"$literal": True}
               for step in permission)
    detail = UserQueryBuilder.build_user_detail_pipeline(uid, include_sessions=True)
    sessions = detail[-1]["$project"]["sessions"]["$filter"]
    assert sessions["cond"] == {"$gt": ["$$session.expires_at", "$$NOW"]}


@pytest.mark.parametrize("module", [
    "app.extensions.maestro_vector",
    "app.utils.chatbot.maestro.maestro_guardrails_utils",
])
def test_optional_modules_import(module):
    from importlib import import_module

    assert import_module(module)


def test_service_discovery_without_provider_credentials(runtime):
    from app.services.calendar.calendar_services import CalendarService
    from app.services.calendar.calendar_access_services import can_user_read_calendar

    registry = runtime.extensions["services_registry"]
    assert registry.get_class("calendar.CalendarService") is CalendarService
    assert registry.get_func("calendar.can_user_read_calendar") is can_user_read_calendar
    assert registry.get_module("app.services.payslips.payslips_services")
    assert not any(".ingestion." in name for name in registry.all_modules())


def test_probe_routes_have_one_handler(runtime):
    for path in ["/", "/health", "/healthz", "/readyz", "/directory/health"]:
        matches = [rule for rule in runtime.url_map.iter_rules()
                   if rule.rule == path and not rule.build_only and "GET" in rule.methods]
        assert len(matches) == 1, path
