import logging  # logging = used to build a fake LogRecord with a chosen date, and for caplog's level
import os  # os = reads the LOG_DIR conftest.py set, so this test can find today's real log file
import time  # time = turns a date into a Unix timestamp for record.created, e.g. time.mktime(...)
from datetime import date, datetime, timezone  # date/datetime/timezone = build the fake records' dates
from pathlib import Path  # Path = reads back file content from tmp_path in a readable way

import pytest  # pytest = provides the tmp_path and caplog fixtures used below
from fastapi.testclient import TestClient  # TestClient = calls the app in-process, no server needed
from app.main import app  # app = the real FastAPI app under test
from app.core.logging import DailyFileHandler, JsonFormatter  # under test here

SAMPLE_TEXT = "refund the extra payment for invoice INV-1043"  # sample text standing in for a user message


def _record_for(day: date) -> logging.LogRecord:
    # moment = midday UTC on `day`, e.g. datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    moment = datetime(day.year, day.month, day.day, 12, 0, tzinfo=timezone.utc)
    record = logging.LogRecord(
        name="app", level=logging.INFO, pathname=__file__, lineno=0,
        msg="GET /healthz 200", args=(), exc_info=None,
    )  # record = a fake LogRecord, built the same way logger.info() builds a real one
    record.created = time.mktime(moment.timetuple())  # created = the Unix timestamp emit() reads the date from
    record.request_id = ""  # request_id = "" — matches the attribute JsonFormatter expects to find
    return record  # record = ready to pass straight to DailyFileHandler.emit()


def test_two_dated_records_give_two_files_and_leave_the_first_unchanged(tmp_path: Path) -> None:
    handler = DailyFileHandler(str(tmp_path))  # handler = writes into tmp_path, e.g. a fresh pytest temp folder
    handler.setFormatter(JsonFormatter())  # same JSON line shape the app really uses

    handler.emit(_record_for(date(2026, 12, 20)))  # first line, dated 2026-12-20
    first_file = tmp_path / "app-2026-12-20.log"  # first_file = e.g. tmp_path/"app-2026-12-20.log"
    assert first_file.exists()  # the first day's file was created
    first_content_after_day_one = first_file.read_text(encoding="utf-8")  # snapshot right after day one's line

    handler.emit(_record_for(date(2026, 12, 21)))  # second line, dated the next UTC day
    second_file = tmp_path / "app-2026-12-21.log"  # second_file = e.g. tmp_path/"app-2026-12-21.log"
    assert second_file.exists()  # a new, second file was created for the new day
    assert first_file.read_text(encoding="utf-8") == first_content_after_day_one  # the first file was not touched

    handler.close()  # close = release the second file's OS handle before the test ends


def test_sample_message_text_never_reaches_the_log_file() -> None:
    client = TestClient(app)  # client = triggers the real app startup the first time it is used
    response = client.get("/healthz", headers={"X-Sample": SAMPLE_TEXT})  # SAMPLE_TEXT is in play during this call
    assert response.status_code == 200  # 200 = the expected HTTP status, unchanged from Feature 1a

    today = datetime.now(tz=timezone.utc).date()  # today = the UTC date used to name today's file
    log_path = Path(os.environ["LOG_DIR"]) / f"app-{today.isoformat()}.log"  # log_path = this test session's file
    file_content = log_path.read_text(encoding="utf-8")  # file_content = everything written to the file so far
    assert SAMPLE_TEXT not in file_content  # SAMPLE_TEXT must not appear anywhere in the file's content


def test_unwritable_log_dir_does_not_raise(tmp_path: Path) -> None:
    blocker = tmp_path / "blocker"  # blocker = a path that will be a plain file, not a folder
    blocker.write_text("not a directory", encoding="utf-8")  # create it as a file, so it can never be a folder
    broken_log_dir = blocker / "sub"  # broken_log_dir = e.g. tmp_path/"blocker"/"sub"; impossible to create

    handler = DailyFileHandler(str(broken_log_dir))  # handler = points at a folder that can never exist
    handler.setFormatter(JsonFormatter())  # same formatter the app really uses

    handler.emit(_record_for(date(2026, 12, 20)))  # must not raise, per FR-007

    assert handler._file is None  # the handler never managed to open a file
