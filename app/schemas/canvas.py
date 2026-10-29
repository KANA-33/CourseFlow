"""Normalized data contract: Zipeng's Canvas adapter -> database layer."""
from datetime import datetime
from pydantic import BaseModel, Field


class CanvasCourse(BaseModel):
    canvas_base_url: str = Field(min_length=1)
    canvas_course_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    course_code: str | None = None
    term_name: str | None = None


class CanvasAssignment(BaseModel):
    canvas_assignment_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    due_at: datetime | None = None
    points_possible: float | None = None
    html_url: str | None = None


class CanvasFile(BaseModel):
    canvas_file_id: str = Field(min_length=1)
    filename: str = Field(min_length=1)
    mime_type: str | None = None
