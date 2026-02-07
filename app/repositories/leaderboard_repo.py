"""Leaderboard repository - DB as source of truth for consistency with metrics."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db_models import LeaderboardScore, LeaderboardStreak


class LeaderboardRepo:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upsert_score(self, user_id: str, total_score: float) -> None:
        stmt = select(LeaderboardScore).where(LeaderboardScore.user_id == user_id)
        result = await self.db.execute(stmt)
        row = result.scalar_one_or_none()
        if row:
            row.total_score = total_score
        else:
            self.db.add(LeaderboardScore(user_id=user_id, total_score=total_score))
        await self.db.flush()

    async def upsert_streak(self, user_id: str, max_streak: int) -> None:
        stmt = select(LeaderboardStreak).where(LeaderboardStreak.user_id == user_id)
        result = await self.db.execute(stmt)
        row = result.scalar_one_or_none()
        if row:
            if max_streak > row.max_streak:
                row.max_streak = max_streak
        else:
            self.db.add(LeaderboardStreak(user_id=user_id, max_streak=max_streak))
        await self.db.flush()

    async def get_top_scores(
        self, limit: int
    ) -> list[tuple[str, float, int | None]]:
        """Returns [(user_id, total_score, max_streak), ...] ordered by total_score desc, then max_streak desc."""
        result = await self.db.execute(
            select(LeaderboardScore.user_id, LeaderboardScore.total_score, LeaderboardStreak.max_streak)
            .outerjoin(
                LeaderboardStreak,
                LeaderboardScore.user_id == LeaderboardStreak.user_id,
            )
            .order_by(
                LeaderboardScore.total_score.desc(),
                LeaderboardStreak.max_streak.desc(),
            )
            .limit(limit)
        )
        return [(r[0], float(r[1]), r[2] if r[2] is not None else 0) for r in result.all()]

    async def get_top_streaks(
        self, limit: int
    ) -> list[tuple[str, int, float | None]]:
        """Returns [(user_id, max_streak, total_score), ...] ordered by streak desc, then total_score desc (tiebreaker)."""
        result = await self.db.execute(
            select(LeaderboardStreak.user_id, LeaderboardStreak.max_streak, LeaderboardScore.total_score)
            .outerjoin(
                LeaderboardScore,
                LeaderboardStreak.user_id == LeaderboardScore.user_id,
            )
            .order_by(
                LeaderboardStreak.max_streak.desc(),
                LeaderboardScore.total_score.desc(),
            )
            .limit(limit)
        )
        return [(r[0], r[1], float(r[2]) if r[2] is not None else 0.0) for r in result.all()]

    async def get_user_score_rank(self, user_id: str) -> int | None:
        """1-based rank by total_score desc, then max_streak desc (higher = better)."""
        result = await self.db.execute(
            select(LeaderboardScore.user_id)
            .outerjoin(LeaderboardStreak, LeaderboardScore.user_id == LeaderboardStreak.user_id)
            .order_by(
                LeaderboardScore.total_score.desc(),
                LeaderboardStreak.max_streak.desc(),
            )
        )
        rows = result.scalars().all()
        for idx, uid in enumerate(rows, 1):
            if uid == user_id:
                return idx
        return None

    async def get_user_streak_rank(self, user_id: str) -> int | None:
        """1-based rank by max_streak desc, then total_score desc (higher = better)."""
        result = await self.db.execute(
            select(LeaderboardStreak.user_id)
            .outerjoin(LeaderboardScore, LeaderboardStreak.user_id == LeaderboardScore.user_id)
            .order_by(
                LeaderboardStreak.max_streak.desc(),
                LeaderboardScore.total_score.desc(),
            )
        )
        rows = result.scalars().all()
        for idx, uid in enumerate(rows, 1):
            if uid == user_id:
                return idx
        return None
