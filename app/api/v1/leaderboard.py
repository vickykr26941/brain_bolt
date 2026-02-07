"""Leaderboard API - score and streak rankings."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.middleware.auth import get_current_user_id
from app.middleware.rate_limit import rate_limit_dependency
from app.models.schemas import LeaderboardEntry, LeaderboardResponse
from app.services.leaderboard_service import LeaderboardService

router = APIRouter()


@router.get("/score", response_model=LeaderboardResponse)
async def get_score_leaderboard(
    user_id: Annotated[str, Depends(rate_limit_dependency)],
    leaderboard_service: Annotated[LeaderboardService, Depends(LeaderboardService)],
    limit: int = Query(default=10, ge=1, le=100),
):
    """Get top users by total score. Includes authenticated user's rank."""
    result = await leaderboard_service.get_score_leaderboard(limit=limit, user_id=user_id)
    entries = [
        LeaderboardEntry(
            user_id=e["user_id"],
            total_score=e["total_score"],
            max_streak=e["max_streak"],
            rank=e["rank"],
        )
        for e in result["entries"]
    ]
    return LeaderboardResponse(entries=entries, user_rank=result["user_rank"])


@router.get("/streak", response_model=LeaderboardResponse)
async def get_streak_leaderboard(
    user_id: Annotated[str, Depends(rate_limit_dependency)],
    leaderboard_service: Annotated[LeaderboardService, Depends(LeaderboardService)],
    limit: int = Query(default=10, ge=1, le=100),
):
    """Get top users by max streak. Includes authenticated user's rank."""
    result = await leaderboard_service.get_streak_leaderboard(limit=limit, user_id=user_id)
    entries = [
        LeaderboardEntry(
            user_id=e["user_id"],
            total_score=e["total_score"],
            max_streak=e["max_streak"],
            rank=e["rank"],
        )
        for e in result["entries"]
    ]
    return LeaderboardResponse(entries=entries, user_rank=result["user_rank"])
