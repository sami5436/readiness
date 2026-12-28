"""The API application. Every route lives under /api."""

from fastapi import APIRouter, FastAPI

from readiness_api import actions, downtime, fleet, gaps, questions

app = FastAPI(title="Readiness API", docs_url="/api/docs", openapi_url="/api/openapi.json")

api = APIRouter(prefix="/api")
for module in (fleet, downtime, gaps, actions, questions):
    api.include_router(module.router)
app.include_router(api)
