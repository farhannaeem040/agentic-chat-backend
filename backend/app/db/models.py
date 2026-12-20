# Workflow: this file defines the three tables the app's schema has, in plain SQLAlchemy 2.0 style.
# Nothing here reads or writes a row — that comes in a later feature. Alembic's migrations/env.py
# imports Base from here to know what the database should look like; the hand-written migration in
# migrations/versions/ creates these same tables with matching columns.
# Returns: nothing executable — just class definitions. Base.metadata.tables holds the schema once
# this module is imported.
# Sample input: none.
# Sample output: Base.metadata.tables.keys() == dict_keys(["threads", "messages", "runs"])
import uuid  # uuid = used for uuid.uuid4, the Python-side id generator, e.g. uuid.uuid4() -> UUID('12345678-...')
from datetime import datetime, timezone  # datetime/timezone = used to build the Python-side UTC timestamp default

from sqlalchemy import DateTime, ForeignKey, Uuid  # DateTime/ForeignKey/Uuid = the column types this file uses
from sqlalchemy.orm import (  # DeclarativeBase/Mapped/mapped_column = SQLAlchemy 2.0's typed mapping style
    DeclarativeBase,
    Mapped,
    mapped_column,
)


def _utc_now() -> datetime:  # _utc_now = a small helper so every created_at/finished_at uses the same default
    return datetime.now(timezone.utc)  # returns e.g. datetime(2026, 12, 20, 10, 30, 0, tzinfo=timezone.utc)


class Base(DeclarativeBase):  # Base = the one declarative base every mapped class below inherits from
    pass  # pass = no extra behavior needed; Base only exists to collect metadata for Thread/Message/Run


class Thread(Base):  # Thread = one conversation
    __tablename__ = "threads"  # __tablename__ = "threads", the real table name created by the migration

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,  # Uuid = the column type; stored as PostgreSQL's native uuid type
        primary_key=True,  # primary_key = True, so each thread is looked up by this id
        default=uuid.uuid4,  # default = uuid.uuid4, called in Python, e.g. UUID('a1b2c3d4-...'), never by the database
    )
    user_id: Mapped[str] = mapped_column(
        nullable=False,  # nullable = False, so every thread names the user it belongs to, e.g. "user_8812"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),  # timezone=True, so PostgreSQL stores this as "timestamp with time zone"
        nullable=False,  # nullable = False, every thread records when it was created
        default=_utc_now,  # default = _utc_now, called in Python, e.g. datetime(2026, 12, 20, 10, 30, 0, tzinfo=utc)
    )


class Message(Base):  # Message = one message inside a thread
    __tablename__ = "messages"  # __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,  # default = uuid.uuid4, e.g. UUID('b2c3d4e5-...'), set in Python before insert
    )
    thread_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"),  # ondelete="CASCADE", so deleting a thread deletes its messages
        nullable=False,  # nullable = False, every message belongs to exactly one thread
    )
    role: Mapped[str] = mapped_column(
        nullable=False,  # nullable = False, e.g. "user" or "assistant"
    )
    content: Mapped[str] = mapped_column(
        nullable=False,  # nullable = False, e.g. "I was charged twice for invoice INV-1043"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,  # default = _utc_now, e.g. datetime(2026, 12, 20, 10, 31, 5, tzinfo=utc)
    )


class Run(Base):  # Run = one attempt by the app to handle a message inside a thread
    __tablename__ = "runs"  # __tablename__ = "runs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,  # default = uuid.uuid4, e.g. UUID('c3d4e5f6-...'), set in Python before insert
    )
    thread_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"),  # ondelete="CASCADE", so deleting a thread deletes its runs
        nullable=False,  # nullable = False, every run belongs to exactly one thread
    )
    status: Mapped[str] = mapped_column(
        nullable=False,  # nullable = False, e.g. "running", "done" or "failed"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,  # default = _utc_now, e.g. datetime(2026, 12, 20, 10, 32, 0, tzinfo=utc)
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,  # nullable = True, the only optional column across all three tables (FR-015)
        default=None,  # default = None, unset while a run is still in progress, e.g. status="running"
    )
