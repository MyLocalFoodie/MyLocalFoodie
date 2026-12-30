"""Unauthenticated probes. Never expose configuration or driver errors."""
import pymongo
from pymongo.errors import PyMongoError


def register_probes(app):
    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    @app.get("/readyz")
    def readiness():
        manager = app.extensions.get("mongodb")
        client = getattr(manager, "client", None)
        if client is not None:
            try:
                with pymongo.timeout(2):
                    client.admin.command("ping")
                return {"status": "ready"}
            except PyMongoError:
                pass
        return {"status": "unavailable"}, 503
