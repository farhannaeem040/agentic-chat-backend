# Workflow: imports Base from app/db/models.py and inspects Base.metadata directly. No database
# connection or Docker is needed — Base.metadata is built purely from the Python class definitions
# at import time, so this test proves the model shapes without ever touching PostgreSQL.
# Returns: nothing; pytest reports pass/fail for each assertion.
# Sample input: none.
# Sample output: Base.metadata.tables.keys() == dict_keys(["threads", "messages", "runs"])
from app.db.models import Base  # Base = the one declarative base; Base.metadata holds the schema


def test_models_define_exactly_three_tables() -> None:
    table_names = set(Base.metadata.tables.keys())  # table_names = e.g. {"threads", "messages", "runs"}
    assert table_names == {"threads", "messages", "runs"}  # exactly these three, FR-002, no more, no fewer


def test_threads_table_has_expected_columns() -> None:
    columns = set(Base.metadata.tables["threads"].columns.keys())  # columns = e.g. {"id", "user_id", "created_at"}
    assert columns == {"id", "user_id", "created_at"}  # matches data-model.md's Thread columns, FR-006


def test_messages_table_has_expected_columns() -> None:
    columns = set(
        Base.metadata.tables["messages"].columns.keys()
    )  # columns = e.g. {"id", "thread_id", "role", "content", "created_at"}
    assert columns == {"id", "thread_id", "role", "content", "created_at"}  # matches Message columns, FR-007


def test_runs_table_has_expected_columns() -> None:
    columns = set(
        Base.metadata.tables["runs"].columns.keys()
    )  # columns = e.g. {"id", "thread_id", "status", "created_at", "finished_at"}
    assert columns == {"id", "thread_id", "status", "created_at", "finished_at"}  # matches Run columns, FR-008


def test_only_finished_at_is_nullable() -> None:
    # every column across all three tables is NOT NULL except runs.finished_at (FR-015)
    nullable_columns = []  # nullable_columns = e.g. [] while building up any nullable column found
    for table in Base.metadata.tables.values():  # table = e.g. the "threads" Table object, then "messages", "runs"
        for column in table.columns:  # column = e.g. the "id" Column object, then "user_id", "created_at", ...
            if column.nullable:  # column.nullable = True only for runs.finished_at
                nullable_columns.append(f"{table.name}.{column.name}")  # e.g. "runs.finished_at"
    assert nullable_columns == ["runs.finished_at"]  # the only nullable column anywhere, FR-015


def test_foreign_keys_cascade_on_delete() -> None:
    # messages.thread_id and runs.thread_id both delete their row when the referenced thread is deleted (FR-015)
    for table_name in ("messages", "runs"):  # table_name = "messages", then "runs"
        table = Base.metadata.tables[table_name]  # table = e.g. the "messages" Table object
        fk = next(iter(table.foreign_keys))  # fk = the one ForeignKey object on thread_id
        assert fk.ondelete == "CASCADE"  # fk.ondelete = "CASCADE", not None or "RESTRICT"
