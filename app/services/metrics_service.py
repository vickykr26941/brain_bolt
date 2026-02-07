"""Metrics service - user stats, accuracy, histogram."""
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.db_models import AnswerLog
from app.repositories.answer_repo import AnswerRepo
from app.repositories.user_state_repo import UserStateRepo


class MetricsService:
    def __init__(self, db: Annotated[AsyncSession, Depends(get_db)]):
        self.db = db
        self.user_state_repo = UserStateRepo(db)
        self.answer_repo = AnswerRepo(db)

    async def get_metrics(self, user_id: str) -> dict:
        state = await self.user_state_repo.get_by_user_id(user_id)
        if state is None:
            return {
                "current_difficulty": 1,
                "streak": 0,
                "max_streak": 0,
                "total_score": 0.0,
                "accuracy": 0.0,
                "difficulty_histogram": {},
                "recent_performance": [],
            }

        # Accuracy and difficulty histogram from answer_log
        recent = await self.answer_repo.get_recent_by_user(user_id, limit=10)
        recent_performance = ["correct" if a.correct else "wrong" for a in recent]

        # Total and correct count
        total_result = await self.db.execute(
            select(func.count(AnswerLog.id)).where(AnswerLog.user_id == user_id)
        )
        total = total_result.scalar() or 0
        correct_result = await self.db.execute(
            select(func.count(AnswerLog.id)).where(
                AnswerLog.user_id == user_id, AnswerLog.correct == True
            )
        )
        correct_count = correct_result.scalar() or 0
        accuracy = correct_count / total if total > 0 else 0.0

        # Difficulty histogram
        diff_result = await self.db.execute(
            select(AnswerLog.difficulty, func.count(AnswerLog.id))
            .where(AnswerLog.user_id == user_id)
            .group_by(AnswerLog.difficulty)
        )
        histogram = {str(r[0]): r[1] for r in diff_result.all()}

        return {
            "current_difficulty": state.current_difficulty,
            "streak": state.streak,
            "max_streak": state.max_streak,
            "total_score": float(state.total_score),
            "accuracy": round(accuracy, 4),
            "difficulty_histogram": histogram,
            "recent_performance": recent_performance,
        }
