"""Initial CourseFlow relational schema (PostgreSQL)."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("canvas_base_url", sa.String(500)),
        sa.Column("canvas_user_id", sa.String(100)),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255)),
        sa.UniqueConstraint("canvas_base_url", "canvas_user_id", name="uq_users_canvas"),
    )
    op.create_table("courses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("canvas_base_url", sa.String(500), nullable=False),
        sa.Column("canvas_course_id", sa.String(100), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("course_code", sa.String(80)),
        sa.Column("term_name", sa.String(120)),
        sa.UniqueConstraint("canvas_base_url", "canvas_course_id", name="uq_courses_canvas"),
    )
    op.create_table("enrollments",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role", sa.String(50), nullable=False, server_default="student"),
    )
    op.create_table("assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("canvas_assignment_id", sa.String(100), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True)),
        sa.Column("points_possible", sa.Float()),
        sa.Column("html_url", sa.Text()),
        sa.UniqueConstraint("course_id", "canvas_assignment_id", name="uq_assignments_canvas"),
    )
    op.create_index("idx_assignments_course_due", "assignments", ["course_id", "due_at"])
    op.create_table("modules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("canvas_module_id", sa.String(100), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("position", sa.Integer()),
        sa.UniqueConstraint("course_id", "canvas_module_id", name="uq_modules_canvas"),
    )
    op.create_table("course_files",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("canvas_file_id", sa.String(100), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(120)),
        sa.Column("storage_path", sa.Text()),
        sa.Column("parse_status", sa.String(20), nullable=False, server_default="pending"),
        sa.UniqueConstraint("course_id", "canvas_file_id", name="uq_course_files_canvas"),
        sa.CheckConstraint("parse_status IN ('pending','processing','ready','failed')", name="ck_files_parse_status"),
    )
    op.create_table("study_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("assignments.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True)),
        sa.Column("estimated_minutes", sa.Integer()),
        sa.Column("priority_score", sa.Float()),
        sa.Column("status", sa.String(20), nullable=False, server_default="todo"),
        sa.ForeignKeyConstraint(["user_id", "course_id"], ["enrollments.user_id", "enrollments.course_id"], ondelete="CASCADE"),
        sa.CheckConstraint("status IN ('todo','in_progress','done')", name="ck_study_tasks_status"),
    )
    op.create_index("idx_study_tasks_user_due", "study_tasks", ["user_id", "status", "due_at"])
    op.create_table("study_contents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("course_files.id", ondelete="SET NULL")),
        sa.Column("content_type", sa.String(20), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("content_json", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id", "course_id"], ["enrollments.user_id", "enrollments.course_id"], ondelete="CASCADE"),
        sa.CheckConstraint("content_type IN ('preview','review','quiz')", name="ck_study_contents_type"),
    )
    op.create_index("idx_content_user_course", "study_contents", ["user_id", "course_id"])
    op.create_table("document_chunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("file_id", sa.Integer(), sa.ForeignKey("course_files.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("source_page", sa.Integer()),
        sa.Column("vector_ref", sa.String(255)),
        sa.UniqueConstraint("file_id", "chunk_index", name="uq_document_chunks_index"),
    )
    op.create_index("idx_chunks_file", "document_chunks", ["file_id"])
    op.create_table("quiz_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("study_content_id", sa.Integer(), sa.ForeignKey("study_contents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("max_score", sa.Float(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    for table in ["quiz_attempts", "document_chunks", "study_contents", "study_tasks", "course_files", "modules", "assignments", "enrollments", "courses", "users"]:
        op.drop_table(table)
