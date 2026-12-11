"""Helpers for identifiers coming from the database or the session."""
from typing import Any, Optional
from uuid import UUID


def normalize_user_id(value: Any) -> Optional[UUID]:
    """Return a stdlib UUID for a str / uuid.UUID / asyncpg UUID, or None if invalid."""
    if value is None:
        return None
    if type(value) is UUID:
        return value
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return None
