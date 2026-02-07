"""Leaderboard service - score and streak rankings. Uses DB as source of truth for consistency with metrics."""
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.leaderboard_repo import LeaderboardRepo


class LeaderboardService:
    def __init__(self, db: Annotated[AsyncSession, Depends(get_db)]):
        self.leaderboard_repo = LeaderboardRepo(db)

    async def get_score_leaderboard(
        self, limit: int = 10, user_id: str | None = None
    ) -> dict:
        entries_rows = await self.leaderboard_repo.get_top_scores(limit)
        result = []
        for idx, (uid, score, max_streak) in enumerate(entries_rows, 1):
            result.append({
                "user_id": uid,
                "total_score": score,
                "max_streak": max_streak,
                "rank": idx,
            })
        user_rank = await self.leaderboard_repo.get_user_score_rank(user_id) if user_id else None
        return {"entries": result, "user_rank": user_rank}

    async def get_streak_leaderboard(
        self, limit: int = 10, user_id: str | None = None
    ) -> dict:
        entries_rows = await self.leaderboard_repo.get_top_streaks(limit)
        result = []
        for idx, (uid, streak, total_score) in enumerate(entries_rows, 1):
            result.append({
                "user_id": uid,
                "total_score": total_score,
                "max_streak": streak,
                "rank": idx,
            })
        user_rank = await self.leaderboard_repo.get_user_streak_rank(user_id) if user_id else None
        return {"entries": result, "user_rank": user_rank}
