from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Avlokan Setu API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Each owner adds routes in their own module via APIRouter, then includes it here with one line, e.g.:
# from routes_students import router as students_router; app.include_router(students_router)


@app.get("/health")
def health():
    return {"status": "ok"}
