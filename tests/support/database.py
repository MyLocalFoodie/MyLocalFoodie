"""MongoEngine setup shared by pytest fixtures and unittest classes."""
import mongomock
from mongoengine import connect


def connect_mock(name: str):
    return connect(
        name,
        host="mongodb://localhost",
        mongo_client_class=mongomock.MongoClient,
        uuidRepresentation="standard",
    )
