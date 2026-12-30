"""UTC timestamps compatible with existing naive PyMongo date fields."""
from datetime import UTC, datetime


def utc_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)
