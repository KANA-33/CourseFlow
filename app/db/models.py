"""MVP tables adapted from the agreed CourseFlow ERD/SQL.

Canvas IDs are strings to support large integer and string identifiers.
"""
from datetime import datetime
from sqlalchemy import (
    CheckConstraint, DateTime, Float, ForeignKey, ForeignKeyConstraint,
    Index, Integer, JSON, String, Text, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector
from app.db.base import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("canvas_base_url", "canvas_user_id", name="uq_users_canvas"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    canvas_base_url: Mapped[str | None] = mapped_column(String(500))
    canvas_user_id: Mapped[str | None] = mapped_column(String(100))
    display_name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(255))


class AccountCredential(Base):
    __tablename__ = 'account_credentials'
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    active: Mapped[bool] = mapped_column(default=True, server_default='true')


class AccountSession(Base):
    __tablename__ = 'account_sessions'
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('account_credentials.user_id', ondelete='CASCADE'), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuthRateBucket(Base):
    __tablename__ = 'auth_rate_buckets'
    bucket_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    count: Mapped[int] = mapped_column(Integer)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (UniqueConstraint("canvas_base_url", "canvas_course_id", name="uq_courses_canvas"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    canvas_base_url: Mapped[str] = mapped_column(String(500))
    canvas_course_id: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(255))
    course_code: Mapped[str | None] = mapped_column(String(80))
    term_name: Mapped[str | None] = mapped_column(String(120))


class Enrollment(Base):
    __tablename__ = "enrollments"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True)
    role: Mapped[str] = mapped_column(String(50), default="student", server_default="student")


class Assignment(Base):
    __tablename__ = "assignments"
    __table_args__ = (
        UniqueConstraint("course_id", "canvas_assignment_id", name="uq_assignments_canvas"),
        Index("idx_assignments_course_due", "course_id", "due_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    canvas_assignment_id: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(255))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    points_possible: Mapped[float | None] = mapped_column(Float)
    html_url: Mapped[str | None] = mapped_column(Text)


class Module(Base):
    __tablename__ = "modules"
    __table_args__ = (UniqueConstraint("course_id", "canvas_module_id", name="uq_modules_canvas"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    canvas_module_id: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(255))
    position: Mapped[int | None] = mapped_column(Integer)


class CourseFile(Base):
    __tablename__ = "course_files"
    __table_args__ = (
        UniqueConstraint("course_id", "canvas_file_id", name="uq_course_files_canvas"),
        CheckConstraint("parse_status IN ('pending','processing','ready','failed')", name="ck_files_parse_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    canvas_file_id: Mapped[str] = mapped_column(String(100))
    filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str | None] = mapped_column(String(120))
    storage_path: Mapped[str | None] = mapped_column(Text)
    parse_status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")


class StudyTask(Base):
    __tablename__ = "study_tasks"
    __table_args__ = (
        ForeignKeyConstraint(["user_id", "course_id"], ["enrollments.user_id", "enrollments.course_id"], ondelete="CASCADE"),
        CheckConstraint("status IN ('todo','in_progress','done')", name="ck_study_tasks_status"),
        Index("idx_study_tasks_user_due", "user_id", "status", "due_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer)
    course_id: Mapped[int] = mapped_column(Integer)
    assignment_id: Mapped[int | None] = mapped_column(ForeignKey("assignments.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(255))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estimated_minutes: Mapped[int | None] = mapped_column(Integer)
    priority_score: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="todo", server_default="todo")


class StudyContent(Base):
    __tablename__ = "study_contents"
    __table_args__ = (
        ForeignKeyConstraint(["user_id", "course_id"], ["enrollments.user_id", "enrollments.course_id"], ondelete="CASCADE"),
        CheckConstraint("content_type IN ('preview','review','quiz')", name="ck_study_contents_type"),
        Index("idx_content_user_course", "user_id", "course_id"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer)
    course_id: Mapped[int] = mapped_column(Integer)
    source_file_id: Mapped[int | None] = mapped_column(ForeignKey("course_files.id", ondelete="SET NULL"))
    content_type: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(255))
    content_json: Mapped[dict] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint("file_id", "chunk_index", name="uq_document_chunks_index"),
        Index("idx_chunks_file", "file_id"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_id: Mapped[int] = mapped_column(ForeignKey("course_files.id", ondelete="CASCADE"))
    chunk_index: Mapped[int] = mapped_column(Integer)
    chunk_text: Mapped[str] = mapped_column(Text)
    source_page: Mapped[int | None] = mapped_column(Integer)
    vector_ref: Mapped[str | None] = mapped_column(String(255))
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1536).with_variant(JSON(none_as_null=True), "sqlite"))


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    study_content_id: Mapped[int] = mapped_column(ForeignKey("study_contents.id", ondelete="CASCADE"))
    score: Mapped[float] = mapped_column(Float)
    max_score: Mapped[float] = mapped_column(Float)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CanvasSyncState(Base):
    __tablename__ = 'canvas_sync_states'
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    run_id: Mapped[str | None] = mapped_column(String(36))
    status: Mapped[str] = mapped_column(String(32), default='idle', server_default='idle')
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    progress: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    message: Mapped[str | None] = mapped_column(String(500))
    warnings: Mapped[list] = mapped_column(JSONType, default=list)
    counts: Mapped[dict] = mapped_column(JSONType, default=dict)
    snapshot: Mapped[dict | None] = mapped_column(JSONType)
