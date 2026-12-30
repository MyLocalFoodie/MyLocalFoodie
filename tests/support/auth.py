from flask import Flask
import importlib


def build_test_app(monkeypatch):
    from app.api.v1.features.auth.bp import auth_bp

    app = Flask(__name__, template_folder="templates")
    app.secret_key = "test-secret"
    app.register_blueprint(auth_bp)

    # Avoid dependency on full app wiring in auth bp helper fallback
    app.config["EXTERNAL_BASE_URL"] = "http://localhost"

    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")

    monkeypatch.setattr(auth_bp_module, "render_template", lambda *args, **kwargs: "ok")

    return app
