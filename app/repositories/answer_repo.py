"""Answer log repository."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import AnswerLog


class AnswerRepo:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_idempotency_key(self, key: str) -> AnswerLog | None:
        result = await self.db.execute(
            select(AnswerLog).where(AnswerLog.idempotency_key == key)
        )
        return result.scalar_one_or_none()

    async def get_by_user_and_question(
        self, user_id: str, question_id: str
    ) -> AnswerLog | None:
        """Check if user has already answered this question."""
        result = await self.db.execute(
            select(AnswerLog).where(
                AnswerLog.user_id == user_id, AnswerLog.question_id == question_id
            )
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: str,
        question_id: str,
        session_id: str,
        difficulty: int,
        answer: str,
        correct: bool,
        score_delta: float,
        streak_at_answer: int,
        idempotency_key: str,
    ) -> AnswerLog:
        log = AnswerLog(
            user_id=user_id,
            question_id=question_id,
            session_id=session_id,
            difficulty=difficulty,
            answer=answer,
            correct=correct,
            score_delta=score_delta,
            streak_at_answer=streak_at_answer,
            idempotency_key=idempotency_key,
        )
        self.db.add(log)
        await self.db.flush()
        return log

    async def get_recent_by_user(self, user_id: str, limit: int = 10) -> list[AnswerLog]:
        result = await self.db.execute(
            select(AnswerLog)
            .where(AnswerLog.user_id == user_id)
            .order_by(AnswerLog.answered_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
