import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Explicit path: a bare load_dotenv() guesses the location from the call stack, which fails inside the
# worker process that `uvicorn --reload` spawns (the API then reports "GEMINI_API_KEY missing").
_HERE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_HERE, "..", ".env"))      # repo root (the documented place)
load_dotenv(os.path.join(_HERE, ".env"))            # backend/.env also works; root wins if both set a key

from db import init_db  # noqa: E402
from routes_core import router as core_router  # noqa: E402  (owner: Aditya)
from ai.routes_ai import router as ai_router  # noqa: E402  (owner: Om)

app = FastAPI(title="Avlokan Setu API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Both routers are already wired in. Add endpoints inside your own router file; you should not need to edit this file.
app.include_router(core_router)
app.include_router(ai_router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}
