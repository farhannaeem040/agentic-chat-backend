# Workflow: tests app/db/cxi.py (feature 4c) offline. create_engine is replaced with a fake that records
# what it was given, so no test opens a real connection. A fixture in conftest.py hides any real setting.
# Returns: nothing; pytest reports pass/fail.
# Sample input: get_cxi_engine("admin", "CXI_PDM") with ADMIN_DB_URL set to a made-up login.
# Sample output: the fake received the address with database "CXI_PDM" and the three fixed options.
import traceback  # traceback = the full error text, as Python would print it
from pathlib import Path  # Path = temporary .env files and the source of cxi.py

import pytest  # pytest = fixtures and raises()
from fastapi.testclient import TestClient  # TestClient = calls the app's routes without a server
from sqlalchemy import URL  # URL = the parsed connection address

from app.db import cxi  # cxi = the module under test
from app.main import app  # app = the real app, for the tests of the routes
from tests.conftest import build_valid_token  # build_valid_token = a login token for the chat route

ADMIN_URL = "mssql+pymssql://admin_login:admin_pw@server:1433"  # ADMIN_URL = made up, never a real login
USER_URL = "mssql+pymssql://user_login:user_pw@server:1433"  # USER_URL = made up, a different login


class FakeResult:
    def scalar(self) -> int:
        return 1  # 1 = what SELECT 1 gives


class FakeConnection:
    def __init__(self, database: str, statements: list[str]) -> None:
        self.database = database  # database = e.g. "CXI_PDM"
        self.statements = statements  # statements = shared with FakeServer, e.g. ["CXI_PDM: SELECT 1"]

    def __enter__(self) -> "FakeConnection":
        return self  # makes "with engine.connect() as connection" work

    def __exit__(self, error_type: object, error: object, error_traceback: object) -> None:
        return None  # None = an error inside the "with" block is not hidden

    def execute(self, statement: object) -> FakeResult:
        self.statements.append(self.database + ": " + str(statement))  # e.g. "CXI_PDM: SELECT 1"
        return FakeResult()


class FakeEngine:
    def __init__(self, url: URL, server: "FakeServer") -> None:
        self.url = url  # url = the address this engine was made with
        self.server = server  # server = where everything is recorded

    def connect(self) -> FakeConnection:
        return FakeConnection(self.url.database, self.server.statements)

    def dispose(self) -> None:
        self.server.disposed.append(self.url.database)  # e.g. "CXI_PDM"


class FakeServer:  # FakeServer = stands in for SQL Server and records every call
    def __init__(self) -> None:
        self.urls: list[URL] = []  # urls = every address create_engine was given
        self.options: list[dict] = []  # options = every connect_args create_engine was given
        self.statements: list[str] = []  # statements = every query, e.g. ["CXI_PDM: SELECT 1"]
        self.disposed: list[str] = []  # disposed = every engine that was closed, by database

    def create_engine(self, url: URL, connect_args: dict) -> FakeEngine:
        self.urls.append(url)
        self.options.append(connect_args)
        return FakeEngine(url, self)


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> FakeServer:
    fake = FakeServer()  # fake = empty at the start of each test
    monkeypatch.setattr(cxi, "create_engine", fake.create_engine)  # cxi.py now builds only fake engines
    return fake


def _set_both_roles(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", ADMIN_URL)
    monkeypatch.setenv("USER_DB_URL", USER_URL)


# ---- User story 1: each role reaches CXI with its own login ----


def test_each_role_uses_its_own_login(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    _set_both_roles(monkeypatch)
    cxi.get_cxi_engine("admin", "CXI_PDM")
    cxi.get_cxi_engine("user", "CXI_PDM")
    assert server.urls[0].username == "admin_login"
    assert server.urls[0].password == "admin_pw"
    assert server.urls[1].username == "user_login"
    assert server.urls[1].password == "user_pw"


def test_one_setting_reaches_both_databases(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", ADMIN_URL + "/OTHER")  # OTHER = a database name that must be replaced
    cxi.get_cxi_engine("admin", "CXI_PDM")
    cxi.get_cxi_engine("admin", "CXI_SEM")
    assert server.urls[0].database == "CXI_PDM"
    assert server.urls[1].database == "CXI_SEM"
    assert server.urls[1].host == "server"
    assert server.urls[1].port == 1433


def test_connection_is_encrypted_and_has_a_time_limit(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", ADMIN_URL)
    cxi.get_cxi_engine("admin", "CXI_PDM")
    # without encryption the driver sends plain text; without tds_version a silent server takes 13 seconds
    assert server.options[0] == {"encryption": "require", "tds_version": "7.4", "login_timeout": 4}


def test_password_written_with_codes_is_read_back(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", "mssql+pymssql://login:p%40ss%25%24@server:1433")
    cxi.get_cxi_engine("admin", "CXI_PDM")
    assert server.urls[0].password == "p@ss%$"  # %40 = @, %25 = %, %24 = $


def test_setting_comes_from_the_file_when_the_environment_has_none(
    server: FakeServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / "test.env"  # env_file = a temporary file, never backend/.env
    env_file.write_text("ADMIN_DB_URL=" + ADMIN_URL + "\nUSER_DB_URL=" + USER_URL + "\n")
    monkeypatch.setattr(cxi, "ENV_FILE", str(env_file))
    monkeypatch.setenv("USER_DB_URL", "mssql+pymssql://from_environment:pw@server:1433")
    cxi.get_cxi_engine("admin", "CXI_PDM")
    cxi.get_cxi_engine("user", "CXI_PDM")
    assert server.urls[0].username == "admin_login"  # only the file has this one
    assert server.urls[1].username == "from_environment"  # both have this one, and the environment wins


def test_check_runs_select_1_once_in_each_database(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", ADMIN_URL)
    results = cxi.check_cxi_databases("admin")
    assert results == [
        cxi.DatabaseCheck(database="CXI_PDM", answered=True),
        cxi.DatabaseCheck(database="CXI_SEM", answered=True),
    ]
    assert server.statements == ["CXI_PDM: SELECT 1", "CXI_SEM: SELECT 1"]  # nothing else ran
    assert server.disposed == ["CXI_PDM", "CXI_SEM"]  # no connection is left open


# ---- User story 2: a new role needs only a login and a setting ----


def test_new_role_uses_its_own_setting(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MONITOR_DB_URL", "mssql+pymssql://monitor_login:pw@server:1433")
    cxi.get_cxi_engine("monitor", "CXI_SEM")
    assert server.urls[0].username == "monitor_login"


def test_new_role_without_setting_names_it(server: FakeServer) -> None:
    with pytest.raises(cxi.CxiConnectionError) as exc_info:
        cxi.get_cxi_engine("monitor", "CXI_SEM")
    assert str(exc_info.value) == "MONITOR_DB_URL is not set."
    assert server.urls == []


def test_new_role_with_digits_and_underscore() -> None:
    assert cxi.setting_name_for_role("branch_2") == "BRANCH_2_DB_URL"


def test_new_role_is_not_named_in_the_code() -> None:
    source = Path(cxi.__file__).read_text(encoding="utf-8")  # source = the whole of app/db/cxi.py
    for line in source.splitlines():
        code = line.split("#")[0].lower()  # code = the line without its comment
        for role in ["admin", "user_db", "\"user\"", "monitor"]:  # role = a name the code must not know
            assert role not in code


# ---- User story 3: a role without a connection gets none ----


@pytest.mark.parametrize("role", ["", "Admin", "admin ", "admin\n", "2admin", "_admin", "ad-min"])
def test_refused_badly_written_role(server: FakeServer, monkeypatch: pytest.MonkeyPatch, role: str) -> None:
    _set_both_roles(monkeypatch)
    with pytest.raises(cxi.CxiConnectionError) as exc_info:
        cxi.check_cxi_databases(role)
    assert str(exc_info.value) == "The role name is not valid."
    assert server.urls == []  # nothing was even prepared


def test_refused_role_without_setting(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    _set_both_roles(monkeypatch)
    with pytest.raises(cxi.CxiConnectionError) as exc_info:
        cxi.check_cxi_databases("customer")
    assert str(exc_info.value) == "CUSTOMER_DB_URL is not set."
    assert server.urls == []


def test_refused_empty_setting_uses_no_other_login(server: FakeServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", ADMIN_URL)  # the admin login is there and must not be used
    monkeypatch.setenv("USER_DB_URL", "")
    with pytest.raises(cxi.CxiConnectionError) as exc_info:
        cxi.check_cxi_databases("user")
    assert str(exc_info.value) == "USER_DB_URL is not set."
    assert server.urls == []


# ---- User story 4: a problem gives nothing away, and the app does not depend on CXI ----

# each value cannot be used; "marker" stands in for a real server, login or password
UNUSABLE_SETTINGS = [
    "Data Source=marker;Password=marker",  # another form
    "mssql+pymssql://marker:marker@marker:14marker",  # a bad port; Python's own error repeats it
    "mssql+pymssql://:marker@marker:1433",  # no login
    "mssql+pymssql://marker@marker:1433",  # no password
    "mssql+pymssql://marker:marker@",  # no host
    "postgresql+psycopg://marker:marker@marker:1433",  # another driver
    "mssql+pymssql://marker:mar@ker@marker:1433",  # an uncoded "@" in the password
]


@pytest.mark.parametrize("value", UNUSABLE_SETTINGS)
def test_no_leak_from_unusable_setting(
    server: FakeServer, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, value: str
) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", value)
    with pytest.raises(cxi.CxiConnectionError) as exc_info:
        cxi.check_cxi_databases("admin")
    assert str(exc_info.value) == "ADMIN_DB_URL is not a usable connection address."
    printed = "".join(traceback.format_exception(exc_info.value))  # printed = the error with any earlier error behind it
    assert "marker" not in printed
    assert "ker@" not in printed  # the part after the uncoded "@"
    assert "marker" not in caplog.text
    assert server.urls == []


def test_app_does_not_need_cxi(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []  # calls = stays empty when nothing in the app connects to CXI

    def record_call(url: URL, connect_args: dict) -> None:
        calls.append("create_engine")

    monkeypatch.setattr(cxi, "create_engine", record_call)
    client = TestClient(app)  # client = the app, with no CXI setting at all
    headers = {"Authorization": "Bearer " + build_valid_token(role="admin")}
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json() == {"status": "database unavailable"}  # the tests have no PostgreSQL
    chat = client.post("/api/v1/chat", json={"message": "hello"}, headers=headers)
    assert chat.status_code == 200
    assert chat.json() == {"reply": "Not built yet"}
    assert calls == []
