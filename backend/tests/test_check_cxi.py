# Workflow: tests the command scripts/check_cxi.py (feature 4c) offline, through its main() function.
# Returns: nothing; pytest reports pass/fail.
# Sample input: check_cxi.main(["admin"]) with a fake in place of the databases.
# Sample output: the printed lines and the exit code in specs/018-role-connection/contracts/cxi-connection.md.
import pytest  # pytest = fixtures: monkeypatch, capsys, caplog
from sqlalchemy import URL  # URL = the address the fake engine is given

from app.db import cxi  # cxi = where create_engine is replaced
from scripts import check_cxi  # check_cxi = the script under test


def _use_results(monkeypatch: pytest.MonkeyPatch, pdm: bool, sem: bool) -> None:
    # pdm, sem = whether each database answers, e.g. False and True
    results = [cxi.DatabaseCheck("CXI_PDM", pdm), cxi.DatabaseCheck("CXI_SEM", sem)]

    def fake_check(role: str) -> list[cxi.DatabaseCheck]:
        assert role == "admin"  # the role typed on the command line arrives unchanged
        return results

    monkeypatch.setattr(check_cxi, "check_cxi_databases", fake_check)


def test_both_answered(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _use_results(monkeypatch, pdm=True, sem=True)
    assert check_cxi.main(["admin"]) == 0
    assert capsys.readouterr().out == "CXI_PDM: answered\nCXI_SEM: answered\n"


def test_one_failed(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _use_results(monkeypatch, pdm=False, sem=True)
    assert check_cxi.main(["admin"]) == 1  # 1 = failed, although one database answered
    expected = "CXI_PDM: could not be reached\nCXI_SEM: answered\n" + check_cxi.HINT + "\n"
    assert capsys.readouterr().out == expected


class FailingEngine:  # FailingEngine = its error text holds the server, login and password
    def __init__(self, url: URL, failing: list[str]) -> None:
        self.url = url  # url = the address it was made with
        self.failing = failing  # failing = the databases that do not answer, e.g. ["CXI_PDM"]

    def connect(self) -> "FailingEngine":
        if self.url.database in self.failing:
            raise RuntimeError("Login failed for marker_login on marker_server with marker_password")
        return self

    def __enter__(self) -> "FailingEngine":
        return self  # makes "with engine.connect() as connection" work

    def __exit__(self, error_type: object, error: object, error_traceback: object) -> None:
        return None

    def execute(self, statement: object) -> None:
        return None

    def dispose(self) -> None:
        return None


@pytest.mark.parametrize("failing", [["CXI_PDM"], ["CXI_SEM"], ["CXI_PDM", "CXI_SEM"]])
def test_no_leak_from_failed_database(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
    failing: list[str],
) -> None:
    def fake_create_engine(url: URL, connect_args: dict) -> FailingEngine:
        return FailingEngine(url, failing)

    monkeypatch.setattr(cxi, "create_engine", fake_create_engine)
    monkeypatch.setenv("ADMIN_DB_URL", "mssql+pymssql://marker_login:marker_password@marker_server:1433")
    assert check_cxi.main(["admin"]) == 1
    printed = capsys.readouterr()  # printed = the normal output and the error output
    for database in cxi.CXI_DATABASES:  # both are reported, also after the first one failed
        if database in failing:
            assert database + ": could not be reached\n" in printed.out
        else:
            assert database + ": answered\n" in printed.out
    assert check_cxi.HINT in printed.out
    assert "marker" not in printed.out + printed.err + caplog.text


@pytest.mark.parametrize(
    "role, message",
    [("monitor", "MONITOR_DB_URL is not set."), ("Admin", "The role name is not valid.")],
)
def test_no_leak_from_refused_role(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], role: str, message: str
) -> None:
    monkeypatch.setenv("ADMIN_DB_URL", "mssql+pymssql://marker_login:marker_password@marker_server:1433")
    assert check_cxi.main([role]) == 1
    printed = capsys.readouterr()
    assert printed.out == message + "\n"  # only the fixed message, with no traceback
    assert printed.err == ""
