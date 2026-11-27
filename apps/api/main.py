"""GigBid FastAPI Application Entrypoint."""

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault("MARKETPLACE_ADAPTER", "gigsim")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.db import get_all_jobs, init_db, save_jobs
from apps.api.routers import (
    analytics,
    approvals,
    auth,
    jobs,
    messages,
    proposals,
    runs,
    settings,
    upwork_oauth,
)
from apps.api.state_manager import get_api_state
from apps.api.streaming import router as streaming_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite schema and auto-seed reviewer jobs if empty on startup."""
    init_db()
    adapter = os.getenv("MARKETPLACE_ADAPTER", "gigsim").lower()
    if adapter != "upwork_live" and not get_all_jobs():
        job_file = Path(__file__).resolve().parents[2] / "data" / "processed" / "job_stream.json"
        if job_file.exists():
            seed_jobs = json.loads(job_file.read_text(encoding="utf-8"))
            if isinstance(seed_jobs, list) and seed_jobs:
                for j in seed_jobs:
                    j.setdefault("source", "gigsim")
                save_jobs(seed_jobs)
    get_api_state()
    yield


app = FastAPI(
    title="GigBid Autonomous Bidding API",
    description="Multi-agent freelance intake, proposal generation, and client lifecycle backend.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(auth.router)
app.include_router(upwork_oauth.router)
app.include_router(jobs.router)
app.include_router(jobs.router, prefix="/api")
app.include_router(proposals.router)
app.include_router(approvals.router)
app.include_router(messages.router)
app.include_router(runs.router)
app.include_router(analytics.router)
app.include_router(settings.router)
app.include_router(streaming_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "gigbid-api", "version": "1.0.0"}
