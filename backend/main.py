import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from .routers import documents, indexing, qa

# Load .env from the backend directory (where this file lives)
_backend_dir = Path(__file__).resolve().parent
load_dotenv(_backend_dir / ".env", override=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate required env vars on startup
    required = ["OPENAI_API_KEY"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {missing}")
    yield


app = FastAPI(
    title="RegIntel API",
    description="Pharmaceutical regulatory document intelligence powered by PageIndex",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router, prefix="/api/v1")
app.include_router(indexing.router, prefix="/api/v1")
app.include_router(qa.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
    }
