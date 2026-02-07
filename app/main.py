"""FastAPI application entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import auth, leaderboard, quiz
from app.config import settings
from app.core.database import async_engine, init_db
from app.core.redis_client import init_redis, close_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources."""
    await init_db()
    await init_redis()
    yield
    await close_redis()


app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Auth routes (no JWT required)
app.include_router(auth.router, prefix="/v1/auth", tags=["auth"])

# Quiz routes (JWT required)
app.include_router(quiz.router, prefix="/v1/quiz", tags=["quiz"])

# Leaderboard routes (JWT required for userRank, optional for public view)
app.include_router(leaderboard.router, prefix="/v1/leaderboard", tags=["leaderboard"])


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}
