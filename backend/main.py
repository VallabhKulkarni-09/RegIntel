import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from .routers import documents, indexing, qa, config

# Load .env from the backend directory (where this file lives)
_backend_dir = Path(__file__).resolve().parent
load_dotenv(_backend_dir / ".env", override=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Validate that at least one LLM provider is configured.
    # LiteLLM routes based on LLM_MODEL — the specific API key is
    # picked up automatically from the environment (e.g. GEMINI_API_KEY,
    # GROQ_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY, etc.)
    # If LLM_MODEL is missing, we log a warning but don't crash —
    # the user can configure the provider via the Settings UI in the frontend.
    if not os.environ.get("LLM_MODEL"):
        import warnings
        warnings.warn(
            "LLM_MODEL is not set. Use the Settings panel in the UI to configure "
            "your LLM provider, or set it in backend/.env before starting."
        )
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
app.include_router(config.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": os.environ.get("LLM_MODEL", "not configured"),
    }
