# Feature 1e, Layer rules and test commands (specs/012-feature-layer-rules).
#
# This file enforces the layer-import rules from CLAUDE.md: api may import services, core and
# gateway; services may import agent and core; agent may import tools, policy, safety, llm and
# core; gateway may import core; and only db may import db. It also proves, with a self-test, that
# the checker logic itself works,
# using a planted fake file in a temp folder, not just that today's real code happens to be
# clean.

import ast  # ast = the standard library module that reads Python source as a syntax tree
import pathlib  # pathlib = used to walk folders and build file paths
import shutil  # shutil = used to delete the self-test's own temp folder afterward
import tempfile  # tempfile = used to create the self-test's own throwaway folder

import pytest  # pytest = the test runner; pytest.fail() reports a real violation

# ALLOWED_TARGETS = which layers each restricted layer may import from, e.g. "api" may import
# "services" or "core". A layer not listed here as a key (for example "core") has no
# restriction from this table; "db" is handled separately below, never as a key or a value here.
ALLOWED_TARGETS: dict[str, list[str]] = {
    "api": ["services", "core", "gateway"],  # api -> services, core, gateway
    "services": ["agent", "core"],  # services -> agent, core
    "agent": ["tools", "policy", "safety", "llm", "core"],  # agent -> tools, policy, safety, llm, core
    "gateway": ["core"],  # gateway -> core
}

DB_LAYER_NAME = "db"  # the one layer allowed to import itself; no other layer may import it

# KNOWN_EXCEPTIONS = violations that already existed before this feature's rule was written.
# Each entry is one (file_relpath, imported_module) pair. A violation found here is reported as
# known, not as a new failure. See OPEN-1 in specs/012-feature-layer-rules/spec.md: this one
# entry predates the layer rule (it was added in feature 1c2, before feature 1e), and this
# feature does not change app code to fix it.
KNOWN_EXCEPTIONS: list[tuple[str, str]] = [
    ("api/ready.py", "app.db.check"),  # app/api/ready.py imports app/db/check.py directly
]


def layer_of(file_relpath: str) -> str | None:
    # file_relpath = e.g. "api/chat.py" or "agent/nodes/check_input.py" or "main.py"
    path = pathlib.PurePosixPath(file_relpath)  # path = file_relpath split into its parts
    parts = path.parts  # parts = e.g. ("api", "chat.py") or ("main.py",)
    if len(parts) < 2:
        return None  # a file directly in the scanned root (e.g. "main.py") has no layer
    return parts[0]  # the first folder name, e.g. "api" or "agent"


def imports_in_file(file_path: pathlib.Path, package_prefix: str) -> list[str]:
    # file_path = e.g. Path(".../backend/app/api/ready.py")
    # package_prefix = e.g. "app"; used to catch the form "from app import db"
    source_text = file_path.read_text()  # source_text = the file's full text
    tree = ast.parse(source_text, filename=str(file_path))  # tree = the parsed syntax tree
    imported_modules: list[str] = []  # imported_modules = every dotted import path found below
    for node in ast.walk(tree):  # node = each piece of syntax in the file, one at a time
        if isinstance(node, ast.Import):
            # node = e.g. "import os" or "import app.db.check"
            for alias in node.names:
                imported_modules.append(alias.name)  # alias.name = e.g. "os" or "app.db.check"
        elif isinstance(node, ast.ImportFrom):
            # node = e.g. "from app.db.check import database_is_up"
            if node.module is not None:
                imported_modules.append(node.module)  # node.module = e.g. "app.db.check"
            if node.module == package_prefix:
                # node = e.g. "from app import db": the layer name is in the imported names, not in
                # node.module, so without this a forbidden import in this form would slip through
                for alias in node.names:
                    imported_modules.append(package_prefix + "." + alias.name)  # e.g. "app.db"
    return imported_modules  # e.g. ["fastapi", "app.db.check"]


def find_layer_violations(root_dir: str, package_prefix: str) -> list[tuple[str, str]]:
    # root_dir = e.g. ".../backend/app" or a temp folder used by the self-test
    # package_prefix = e.g. "app"; only imports starting with "app." are ever checked
    root_path = pathlib.Path(root_dir)  # root_path = root_dir as a Path object
    violations: list[tuple[str, str]] = []  # violations = every forbidden import found
    for file_path in root_path.rglob("*.py"):
        # file_path = e.g. Path(".../backend/app/api/ready.py")
        file_relpath = file_path.relative_to(root_path).as_posix()
        # file_relpath = e.g. "api/ready.py" — always forward-slash, even on this Windows host,
        # because .as_posix() is used here instead of plain str(); without it, Path.relative_to()
        # would give "api\\ready.py" on Windows, which would never match KNOWN_EXCEPTIONS below.
        importer_layer = layer_of(file_relpath)  # importer_layer = e.g. "api", or None for main.py
        if importer_layer is None:
            continue  # a root-level file (e.g. main.py) is exempt; check the next file
        for imported_module in imports_in_file(file_path, package_prefix):
            # imported_module = e.g. "fastapi" or "app.db.check"
            prefix = package_prefix + "."  # prefix = e.g. "app."
            if not imported_module.startswith(prefix):
                continue  # a third-party/stdlib import (e.g. "fastapi") is always allowed
            remainder = imported_module[len(prefix):]  # remainder = e.g. "db.check"
            target_layer = remainder.split(".")[0]  # target_layer = e.g. "db"
            if importer_layer == DB_LAYER_NAME:
                continue  # db may import db; always allowed
            if target_layer == DB_LAYER_NAME:
                violations.append((file_relpath, imported_module))  # only db may import db
                continue
            if importer_layer not in ALLOWED_TARGETS:
                continue  # this layer (e.g. core) has no restriction from this table
            if target_layer == importer_layer:
                continue  # importing within one's own layer is always allowed
            if target_layer in ALLOWED_TARGETS[importer_layer]:
                continue  # this import is on the importer's own allow-list
            violations.append((file_relpath, imported_module))  # not allowed; record it
    return violations  # every forbidden import found, as (file, import) pairs


def test_backend_app_follows_layer_rules() -> None:
    this_file = pathlib.Path(__file__)  # this_file = backend/tests/test_layer_rules.py
    tests_dir = this_file.parent  # tests_dir = backend/tests
    backend_dir = tests_dir.parent  # backend_dir = backend
    app_dir = backend_dir / "app"  # app_dir = backend/app
    violations = find_layer_violations(str(app_dir), "app")  # violations found in the real app
    for violation in violations:
        # violation = e.g. ("api/ready.py", "app.db.check")
        if violation not in KNOWN_EXCEPTIONS:
            file_relpath = violation[0]  # file_relpath = e.g. "api/health.py"
            imported_module = violation[1]  # imported_module = e.g. "app.agent.graph"
            pytest.fail(file_relpath + " imports forbidden module " + imported_module)


def test_checker_detects_a_planted_bad_import() -> None:
    temp_dir = tempfile.mkdtemp()  # temp_dir = a fresh, empty folder, outside backend/app
    try:
        fake_api_dir = pathlib.Path(temp_dir) / "api"  # fake_api_dir = temp_dir/api
        fake_api_dir.mkdir()  # creates that one folder
        fake_file = fake_api_dir / "bad.py"  # fake_file = temp_dir/api/bad.py
        # The line below mirrors a real api -> agent violation, forbidden by FR-002a, planted on
        # purpose so this test does not depend on today's real backend/app/ having any violation.
        fake_file.write_text("from app.agent.graph import build_graph\n")
        violations = find_layer_violations(temp_dir, "app")  # violations = what the checker found
        assert violations == [("api/bad.py", "app.agent.graph")]  # exactly the one planted import
    finally:
        shutil.rmtree(temp_dir)  # always clean up the temp folder, even if the assertion fails


def test_checker_detects_from_app_import_form() -> None:
    temp_dir = tempfile.mkdtemp()  # temp_dir = a fresh, empty folder, outside backend/app
    try:
        fake_api_dir = pathlib.Path(temp_dir) / "api"  # fake_api_dir = temp_dir/api
        fake_api_dir.mkdir()  # creates that one folder
        fake_file = fake_api_dir / "bad2.py"  # fake_file = temp_dir/api/bad2.py
        fake_file.write_text("from app import agent\n")  # api -> agent, written in the "from app import" form
        violations = find_layer_violations(temp_dir, "app")  # violations = what the checker found
        assert violations == [("api/bad2.py", "app.agent")]  # this form must be caught too
    finally:
        shutil.rmtree(temp_dir)  # always clean up the temp folder, even if the assertion fails
