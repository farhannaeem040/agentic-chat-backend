# Workflow: the app calls setup_logging() once at startup, then calls log_request() once per
# request. log_request() is the only function allowed to write a per-request log line, and its
# parameters hold facts only (method, path, status code) — never message text, a prompt, or a
# tool argument, so that content can never reach a log line at INFO level or above.
# Returns: setup_logging() returns nothing (it configures the root logger as a side effect).
#          log_request() returns nothing (it writes one log line as a side effect).
# Sample input: setup_logging() with no arguments; log_request(method="GET", path="/healthz", status_code=200)
# Sample output: a log line such as: INFO:app:GET /healthz 200
import logging  # logging = the standard library module used for all log output in this app

logger = logging.getLogger("app")  # logger = the one logger this app writes to, named "app"


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO)  # level=INFO = the lowest level this app will emit
    logger.info("app startup")  # one fixed startup log line, no message text or variables in it


def log_request(method: str, path: str, status_code: int) -> None:
    # method = e.g. "GET"; path = e.g. "/healthz"; status_code = e.g. 200 — facts only, never text content
    logger.info("%s %s %s", method, path, status_code)  # one log line per request, e.g. "GET /healthz 200"
