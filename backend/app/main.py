from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.webhooks import router as webhook_router
from app.api.reviews import router as reviews_router
from app.services.database import init_db

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("starting PRism backend")
    await init_db()
    yield
    log.info("shutting down PRism backend")


app = FastAPI(
    title="PRism",
    description="Multi-agent AI PR review system",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook_router, prefix="/webhooks", tags=["webhooks"])
app.include_router(reviews_router, prefix="/api/reviews", tags=["reviews"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": "prism-backend"}
