"""Production entry point: one server for the API and the built frontend (for hosted demos).

The API (main.app) is mounted at /api, matching the Vite dev proxy, and frontend/dist is served at /,
with index.html as the fallback for client-side routes. main.py is unchanged.
Run: uvicorn serve:root --host 0.0.0.0 --port $PORT   (after `npm run build` in frontend/)
"""
import os

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from main import app as api_app
from db import init_db

DIST = os.environ.get("FRONTEND_DIST") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist")

root = FastAPI(title="Avlokan Setu", docs_url=None, redoc_url=None, openapi_url=None)


@root.on_event("startup")
def _startup():
    init_db()  # a mounted app's startup hooks don't run, so call it here


root.mount("/api", api_app)

if os.path.isdir(os.path.join(DIST, "assets")):
    root.mount("/assets", StaticFiles(directory=os.path.join(DIST, "assets")), name="assets")


@root.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    candidate = os.path.realpath(os.path.join(DIST, path))
    if path and candidate.startswith(os.path.realpath(DIST)) and os.path.isfile(candidate):
        return FileResponse(candidate)
    return FileResponse(os.path.join(DIST, "index.html"))
