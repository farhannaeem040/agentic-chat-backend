# Workflow: the app calls setup_logging() once at startup, then calls log_request() once per
# request. log_request() is the only function allowed to write a per-request log line, and its
# parameters hold facts only (method, path, status code, request id) — never message text, a
# prompt, or a tool argument, so that content can never reach a log line at INFO level or above.
# Every line is written as one line of JSON, through the one JsonFormatter class below.
# Returns: setup_logging() returns nothing (it configures the "app" logger as a side effect).
#          log_request() returns nothing (it writes one log line as a side effect).
# Sample input: setup_logging() with no arguments; log_request(method="GET", path="/healthz",
#               status_code=200, request_id="3fa85f64-5717-4562-b3fc-2c963f66afa6")
# Sample output: {"time": "2026-12-20T15:04:05.123456+00:00", "level": "INFO",
#                 "message": "GET /healthz 200", "request_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6"}
import json  # json = turns the per-line dict into one JSON string, e.g. '{"level": "INFO"}'
import logging  # logging = the standard library module used for all log output in this app
import os  # os = creates the log folder and joins its path with the file name
from datetime import date, datetime, timezone  # date/datetime/timezone = build an ISO 8601 UTC time string

logger = logging.getLogger("app")  # logger = the one logger this app writes to, named "app"


class JsonFormatter(logging.Formatter):  # JsonFormatter = turns one LogRecord into one JSON line
    def format(self, record: logging.LogRecord) -> str:
        # record.created = e.g. 1798038245.123456, a Unix timestamp set by logging itself
        time_text = datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat()
        # time_text = e.g. "2026-12-20T15:04:05.123456+00:00"
        payload = {
            "time": time_text,  # time = e.g. "2026-12-20T15:04:05.123456+00:00"
            "level": record.levelname,  # level = e.g. "INFO"
            "message": record.getMessage(),  # message = e.g. "GET /healthz 200"
            "request_id": getattr(record, "request_id", ""),  # request_id = e.g. "" or a real id
        }
        return json.dumps(payload)  # one line of JSON, e.g. '{"time": "...", "level": "INFO", ...}'


class DailyFileHandler(logging.Handler):  # DailyFileHandler = also writes each JSON line to a daily file
    def __init__(self, log_dir: str) -> None:
        super().__init__()  # sets up the base Handler (level, lock, formatter slot)
        self.log_dir = log_dir  # log_dir = e.g. "logs" or "custom-logs"
        self._current_date: date | None = None  # _current_date = e.g. date(2026, 12, 20); None until the first line
        self._file = None  # _file = the currently open file object, or None if nothing is open

    def emit(self, record: logging.LogRecord) -> None:
        try:
            # record_date = e.g. date(2026, 12, 20), the UTC calendar day this record belongs to
            record_date = datetime.fromtimestamp(record.created, tz=timezone.utc).date()
            if record_date != self._current_date:  # a new day (or the very first line) needs a new file
                self.close()  # close yesterday's file, if one is open
                os.makedirs(self.log_dir, exist_ok=True)  # create the folder, e.g. "logs", if missing
                path = os.path.join(self.log_dir, f"app-{record_date.isoformat()}.log")  # path = e.g. "logs/app-2026-12-20.log"
                self._file = open(path, mode="a", encoding="utf-8")  # append mode, utf-8, e.g. opens "logs/app-2026-12-20.log"
                self._current_date = record_date  # remember which day this open file belongs to
            self._file.write(self.format(record) + "\n")  # one JSON line, e.g. '{"time": "...", ...}\n'
            self._file.flush()  # flush = makes the line visible on disk right away
        except Exception:
            return  # a file problem (bad LOG_DIR, full disk, ...) never reaches the console or the caller

    def close(self) -> None:
        if self._file is not None:  # only act if a file is actually open
            self._file.close()  # close = release the OS file handle
        self._file = None  # _file = None, so the next emit() knows to open a fresh one
        self._current_date = None  # _current_date = None, so the next emit() always re-evaluates the day


def setup_logging(log_dir: str = "logs", app_env: str = "prod") -> None:
    # log_dir = e.g. "logs"; where DailyFileHandler below writes app-YYYY-MM-DD.log files
    # app_env = e.g. "local", "test" or "prod"; default "prod" keeps every old bare call's behavior
    if app_env in ("local", "test"):  # app_env="local" or app_env="test" -> level=DEBUG
        logger.setLevel(logging.DEBUG)  # level=DEBUG = also emits log_message_for_debug's own line
    else:  # app_env="prod" (or anything else) -> level=INFO, the old, unconditional behavior
        logger.setLevel(logging.INFO)  # level=INFO = the lowest level this app will emit
    if not any(isinstance(h, logging.StreamHandler) for h in logger.handlers):
        stream_handler = logging.StreamHandler()  # stream_handler = writes each formatted line to the console
        stream_handler.setFormatter(JsonFormatter())  # every line through this handler becomes JSON
        logger.addHandler(stream_handler)  # attach the console handler to the "app" logger
    if not any(isinstance(h, DailyFileHandler) for h in logger.handlers):
        file_handler = DailyFileHandler(log_dir)  # file_handler = e.g. DailyFileHandler("logs")
        file_handler.setFormatter(JsonFormatter())  # the same JSON line goes to the console and the file
        logger.addHandler(file_handler)  # attach the file handler to the "app" logger
    logger.info("app startup", extra={"request_id": ""})  # request_id="" — no request exists yet


def log_request(method: str, path: str, status_code: int, request_id: str = "") -> None:
    # method = e.g. "GET"; path = e.g. "/healthz"; status_code = e.g. 200 — facts only, never text
    # request_id = e.g. "3fa85f64-5717-4562-b3fc-2c963f66afa6"; default "" keeps old callers working
    logger.info("%s %s %s", method, path, status_code, extra={"request_id": request_id})
    # one log line per request, e.g. "GET /healthz 200", with request_id carried in the JSON output


def log_database_not_ready(error_class: str) -> None:
    # error_class = e.g. "OperationalError" — a class name only, never the exception's own message,
    # so a caught connection or authentication failure can never leak a password through this line
    logger.warning("database not ready: %s", error_class, extra={"request_id": ""})
    # one fixed-shape log line, e.g. "database not ready: OperationalError"; request_id="" — no
    # request_id is threaded through here since database_is_up() is called outside any one request



def log_key_file_not_saved(error_class: str) -> None:
    # error_class = e.g. "PermissionError" — a class name only, never the key or the error's own text
    logger.warning("local key file not saved: %s", error_class, extra={"request_id": ""})
    # one fixed-shape log line, e.g. "local key file not saved: PermissionError"; the app still runs


# log_message_for_debug is the only function in this project with a free-text parameter (every other
# log line above takes facts only: a method, a path, a status code, a class name). It exists so a
# developer running the project locally can see what a caller actually said, feature 1d3's one
# allowed exception to the no-leak rule, and the prod check below is why that exception is still
# safe: it is the first thing this function does, before the logger is touched at all, so a message
# can never reach a log line while app_env="prod" — however the ambient log level is set elsewhere.
# The one place that calls this function passes the raw text. No input is masked (decision of
# 2026-12-23, docs/nodes/03-check-input.md), so this stays a local and test only debug aid.
def log_message_for_debug(message: str, app_env: str) -> None:
    # message = e.g. "refund the extra payment for invoice INV-1043" — the caller's own free text
    # app_env = e.g. "local", "test" or "prod"
    if app_env not in ("local", "test"):  # app_env="prod" or a typo like "production" -> stop here
        return  # returns nothing; no logger call happened; this line is this function's first check
    logger.debug(message, extra={"request_id": ""})  # e.g. one DEBUG line carrying message in full
