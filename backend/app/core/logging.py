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
from datetime import datetime, timezone  # datetime/timezone = build an ISO 8601 UTC time string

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


def setup_logging() -> None:
    logger.setLevel(logging.INFO)  # level=INFO = the lowest level this app will emit
    if not logger.handlers:  # only add a handler the first time, so calling this twice is safe
        handler = logging.StreamHandler()  # handler = writes each formatted line to the console
        handler.setFormatter(JsonFormatter())  # every line through this handler becomes JSON
        logger.addHandler(handler)  # attach the one handler to the "app" logger
    logger.info("app startup", extra={"request_id": ""})  # request_id="" — no request exists yet


def log_request(method: str, path: str, status_code: int, request_id: str = "") -> None:
    # method = e.g. "GET"; path = e.g. "/healthz"; status_code = e.g. 200 — facts only, never text
    # request_id = e.g. "3fa85f64-5717-4562-b3fc-2c963f66afa6"; default "" keeps old callers working
    logger.info("%s %s %s", method, path, status_code, extra={"request_id": request_id})
    # one log line per request, e.g. "GET /healthz 200", with request_id carried in the JSON output
