"""
Mimir-LoCoMo Test Platform - FastAPI Backend
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import engine, Base
from app.api import scenarios, versions, test_runs, metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    Base.metadata.create_all(bind=engine)
    yield
    # Shutdown


app = FastAPI(
    title="Mimir-LoCoMo Test Platform",
    description="Backend API for testing Mimir memory layer against LoCoMo dataset",
    version="0.1.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(scenarios.router, prefix="/api/scenarios", tags=["scenarios"])
app.include_router(versions.router, prefix="/api/versions", tags=["versions"])
app.include_router(test_runs.router, prefix="/api/test-runs", tags=["test-runs"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "mimir-locomo-testbed"}
