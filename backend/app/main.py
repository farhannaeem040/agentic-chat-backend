import re  # re = used to check an incoming X-Request-ID against FR-011's allowed shape
import uuid  # uuid = used to generate a new request id, e.g. uuid.uuid4()
from fastapi import FastAPI, Request  # Request = the incoming HTTP request, e.g. GET /healthz
from app.api.chat import router as chat_router  # chat_router = the POST /api/v1/chat route
from app.api.health import router as health_router  # health_router = the GET /healthz route
from app.api.ready import router as ready_router  # ready_router = the GET /readyz route
from app.core.config import Settings  # Settings = reads APP_ENV; missing APP_ENV stops the app here
from app.gateway.keys import setup_keys  # setup_keys = prepares the key that checks login tokens
from app.core.logging import setup_logging, log_request  # setup_logging/log_request = startup + per-request logging

# REQUEST_ID_PATTERN = matches FR-011: at most 64 chars of letters, digits, dash or underscore
REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")

settings = Settings()  # settings = e.g. Settings(app_env="local"); raises and stops the app if APP_ENV is missing
setup_logging(settings.log_dir, settings.app_env)  # settings.app_env = e.g. "local" -> the app's real log level
setup_keys(settings)  # makes a key pair (local, test) or reads JWT_PUBLIC_KEY (prod); a bad key stops the app here

app = FastAPI()  # app = the ASGI application uvicorn runs, e.g. served at http://localhost:8000
app.include_router(health_router)  # registers /healthz on app, e.g. GET /healthz -> {"status": "ok"}
app.include_router(ready_router)  # registers /readyz on app, e.g. GET /readyz -> {"status": "ok"} or 503
app.include_router(chat_router)  # registers /api/v1/chat on app, e.g. POST /api/v1/chat -> {"reply": "..."}


@app.middleware("http")  # wraps every request, e.g. GET /healthz, so one log line is written per request
async def log_each_request(request: Request, call_next):
    incoming = request.headers.get("X-Request-ID")  # incoming = e.g. "my-own-id-123" or None if absent
    if incoming is not None and REQUEST_ID_PATTERN.fullmatch(incoming):
        request_id = incoming  # request_id = the caller's own id, reused exactly, e.g. "my-own-id-123"
    else:
        request_id = str(uuid.uuid4())  # request_id = a new id, e.g. "3fa85f64-5717-4562-b3fc-2c963f66afa6"
    response = await call_next(request)  # response = the result of handling the request, e.g. status 200
    response.headers["X-Request-ID"] = request_id  # every response carries this request's id back
    log_request(request.method, request.url.path, response.status_code, request_id)  # e.g. ("GET", "/healthz", 200, "3fa85f64-...")
    return response  # response = passed back to uvicorn unchanged, now with the X-Request-ID header
