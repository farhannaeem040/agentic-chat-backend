from fastapi import FastAPI, Request  # Request = the incoming HTTP request, e.g. GET /healthz
from app.api.health import router as health_router  # health_router = the GET /healthz route
from app.core.config import Settings  # Settings = reads APP_ENV; missing APP_ENV stops the app here
from app.core.logging import setup_logging, log_request  # setup_logging/log_request = startup + per-request logging

settings = Settings()  # settings = e.g. Settings(app_env="local"); raises and stops the app if APP_ENV is missing
setup_logging()  # writes the one startup log line, e.g. "app startup"

app = FastAPI()  # app = the ASGI application uvicorn runs, e.g. served at http://localhost:8000
app.include_router(health_router)  # registers /healthz on app, e.g. GET /healthz -> {"status": "ok"}


@app.middleware("http")  # wraps every request, e.g. GET /healthz, so one log line is written per request
async def log_each_request(request: Request, call_next):
    response = await call_next(request)  # response = the result of handling the request, e.g. status 200
    log_request(request.method, request.url.path, response.status_code)  # e.g. log_request("GET", "/healthz", 200)
    return response  # response = passed back to uvicorn unchanged
