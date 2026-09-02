from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.analysis import router as analysis_router
from backend.api.documents import router as documents_router
from backend.database.db import init_db
from backend.services.retrieval_service import get_retrieval_service


load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(
    title="NPA Compare Assistant",
    description="AI MVP for comparing legal act revisions and detecting legal risks.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(analysis_router)


@app.on_event("startup")
def startup_event() -> None:
    init_db()
    get_retrieval_service()


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "NPA Compare Assistant API is running."}
