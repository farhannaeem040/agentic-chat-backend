# Workflow: reads the migration file and alembic.ini as plain text/AST, never imports them and never
# connects to a database. Confirms the migration creates exactly the three expected tables (FR-002,
# FR-012) and that alembic.ini never holds a real connection string, so no password can ever be
# committed there unnoticed (FR-005, SC-005).
# Returns: nothing; pytest reports pass/fail for each assertion.
# Sample input: none.
# Sample output: table_names == ["threads", "messages", "runs"]
import ast  # ast = parses the migration file's Python source without executing it
from pathlib import Path  # Path = used to find the migration file and alembic.ini relative to this test file

MIGRATIONS_DIR = Path(__file__).parent.parent / "migrations"  # MIGRATIONS_DIR = e.g. "D:/.../backend/migrations"
MIGRATION_FILE = MIGRATIONS_DIR / "versions" / "0001_create_threads_messages_runs.py"  # MIGRATION_FILE = that file
ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"  # ALEMBIC_INI = e.g. "D:/.../backend/alembic.ini"


def _table_names_created_by_upgrade() -> list[str]:
    # parses the migration file's source and returns the table name from every op.create_table(...) call,
    # in the order they appear, without importing or running the file (no Alembic context needed)
    source = MIGRATION_FILE.read_text()  # source = the migration file's full text
    tree = ast.parse(source)  # tree = the file's syntax tree, e.g. Module(body=[...])
    table_names = []  # table_names = e.g. [] while walking the tree, then ["threads", "messages", "runs"]
    for node in ast.walk(tree):  # node = each AST node in turn, e.g. a Call, a FunctionDef, a Constant, ...
        is_create_table_call = (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "create_table"
        )  # is_create_table_call = True only for calls shaped like op.create_table(...)
        if is_create_table_call and node.args:  # node.args = e.g. [Constant(value="threads"), ...]
            first_arg = node.args[0]  # first_arg = the table name argument, e.g. Constant(value="threads")
            if isinstance(first_arg, ast.Constant):  # isinstance check = skips any non-literal first argument
                table_names.append(first_arg.value)  # appends e.g. "threads"
    return table_names  # e.g. ["threads", "messages", "runs"]


def test_migration_creates_exactly_three_tables() -> None:
    table_names = _table_names_created_by_upgrade()  # table_names = e.g. ["threads", "messages", "runs"]
    assert table_names == ["threads", "messages", "runs"]  # exact names, exact order, matching the model file


def test_alembic_ini_has_no_connection_string() -> None:
    # FR-005 / SC-005: the real address is built in env.py from Settings, never written to alembic.ini
    lines = ALEMBIC_INI.read_text().splitlines()  # lines = every line of alembic.ini, e.g. [..., "sqlalchemy.url ="]
    url_lines = [
        line for line in lines if line.strip().startswith("sqlalchemy.url")
    ]  # url_lines = e.g. ["sqlalchemy.url ="]
    assert len(url_lines) == 1  # exactly one sqlalchemy.url line exists, uncommented
    key, _, value = url_lines[0].partition("=")  # key = "sqlalchemy.url ", value = "" (nothing after the "=")
    assert value.strip() == ""  # value.strip() = "", so no address and no password is written here
