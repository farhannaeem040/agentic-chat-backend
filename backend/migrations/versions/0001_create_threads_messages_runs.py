"""create threads messages runs

Revision ID: 0001
Revises:
Create Date: 2026-12-20

Hand-written (not left as raw autogenerate output), per FR-012, so it stays easy to read and review.
Creates exactly the three tables threads/messages/runs; does not touch any other table in the database.
"""
from typing import Sequence, Union  # Sequence/Union = typing for the revision-id fields Alembic expects below

import sqlalchemy as sa  # sa = SQLAlchemy's own column/constraint types, e.g. sa.Uuid(), sa.DateTime(timezone=True)
from alembic import op  # op = Alembic's operations object; op.create_table/op.drop_table do the real DDL work

# revision identifiers, used by Alembic.
revision: str = "0001"  # revision = "0001", this migration's own id, stored in the database's alembic_version table
down_revision: Union[str, Sequence[str], None] = None  # down_revision = None, this is the first migration
branch_labels: Union[str, Sequence[str], None] = None  # branch_labels = None, no branching needed for one migration
depends_on: Union[str, Sequence[str], None] = None  # depends_on = None, nothing else must run before this


def upgrade() -> None:
    # threads is created first: messages and runs both have a foreign key pointing at it, e.g. thread_id.
    op.create_table(
        "threads",  # "threads" = the table name the app's Thread model maps to
        sa.Column("id", sa.Uuid(), nullable=False),  # id = e.g. UUID('a1b2c3d4-...'); app-generated, never a db default
        sa.Column("user_id", sa.String(), nullable=False),  # user_id = e.g. "user_8812"; required, no default
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False
        ),  # created_at = e.g. 2026-12-20 10:30:00+00:00; required, timezone-aware
        sa.PrimaryKeyConstraint("id"),  # PrimaryKeyConstraint("id") = threads.id is the primary key
    )
    # messages is created second: each row names the thread it belongs to via thread_id.
    op.create_table(
        "messages",  # "messages" = the table name the app's Message model maps to
        sa.Column("id", sa.Uuid(), nullable=False),  # id = e.g. UUID('b2c3d4e5-...'); app-generated
        sa.Column(
            "thread_id", sa.Uuid(), nullable=False
        ),  # thread_id = e.g. UUID('a1b2c3d4-...'), the thread this message belongs to
        sa.Column("role", sa.String(), nullable=False),  # role = e.g. "user" or "assistant"; required
        sa.Column("content", sa.String(), nullable=False),  # content = e.g. "I was charged twice..."; required
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False
        ),  # created_at = e.g. 2026-12-20 10:31:05+00:00; required
        sa.ForeignKeyConstraint(
            ["thread_id"], ["threads.id"], ondelete="CASCADE"
        ),  # ondelete="CASCADE" = deleting a thread deletes its messages too (FR-015)
        sa.PrimaryKeyConstraint("id"),  # PrimaryKeyConstraint("id") = messages.id is the primary key
    )
    # runs is created third: each row also names the thread it belongs to via thread_id.
    op.create_table(
        "runs",  # "runs" = the table name the app's Run model maps to
        sa.Column("id", sa.Uuid(), nullable=False),  # id = e.g. UUID('c3d4e5f6-...'); app-generated
        sa.Column(
            "thread_id", sa.Uuid(), nullable=False
        ),  # thread_id = e.g. UUID('a1b2c3d4-...'), the thread this run belongs to
        sa.Column("status", sa.String(), nullable=False),  # status = e.g. "running", "done" or "failed"; required
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False
        ),  # created_at = e.g. 2026-12-20 10:32:00+00:00; required
        sa.Column(
            "finished_at", sa.DateTime(timezone=True), nullable=True
        ),  # finished_at = e.g. None while running, or 2026-12-20 10:33:00+00:00 once done (FR-015's only optional column)
        sa.ForeignKeyConstraint(
            ["thread_id"], ["threads.id"], ondelete="CASCADE"
        ),  # ondelete="CASCADE" = deleting a thread deletes its runs too (FR-015)
        sa.PrimaryKeyConstraint("id"),  # PrimaryKeyConstraint("id") = runs.id is the primary key
    )


def downgrade() -> None:
    # Drop in the reverse order of creation, so a table is never dropped while something still references it.
    op.drop_table("runs")  # drop runs first: it has a foreign key into threads, so it must go before threads does
    op.drop_table("messages")  # drop messages second: it also has a foreign key into threads
    op.drop_table("threads")  # drop threads last: nothing references it anymore once messages/runs are gone
