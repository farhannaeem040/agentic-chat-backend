from fastapi import FastAPI  # FastAPI = the web framework class that builds the app
from app.api.health import router as health_router  # health_router = the GET /healthz route

app = FastAPI()  # app = the ASGI application uvicorn runs, e.g. served at http://localhost:8000
app.include_router(health_router)  # registers /healthz on app, e.g. GET /healthz -> {"status": "ok"}
