"""Dependencies for the application's future identity and file access providers."""

from typing import Annotated

from fastapi import Depends, HTTPException


def get_authenticated_user_id() -> int:
    """Return the database user ID after the application's login check."""
    raise HTTPException(status_code=401, detail="Authentication required")


def get_authorized_file_ids(
    course_id: int,
    user_id: Annotated[int, Depends(get_authenticated_user_id)],
) -> frozenset[int]:
    """Resolve files the authenticated user may access in this course."""
    return frozenset()
