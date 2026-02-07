"""Question repository."""
import random
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import Question


class QuestionRepo:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, question_id: str) -> Question | None:
        result = await self.db.execute(select(Question).where(Question.id == question_id))
        return result.scalar_one_or_none()

    async def get_random_by_difficulty(
        self, difficulty: int, exclude_ids: list[str] | None = None
    ) -> Question | None:
        q = select(Question).where(Question.difficulty == difficulty)
        if exclude_ids:
            q = q.where(Question.id.notin_(exclude_ids))
        result = await self.db.execute(q)
        questions = result.scalars().all()
        if not questions:
            return None
        return random.choice(questions)

    async def get_fallback_difficulty(self, preferred: int) -> int | None:
        """Find nearest difficulty with questions if preferred has none."""
        for d in [preferred, preferred - 1, preferred - 2, preferred + 1, preferred + 2]:
            if d < 1 or d > 5:
                continue
            result = await self.db.execute(
                select(func.count()).select_from(Question).where(Question.difficulty == d)
            )
            if result.scalar() > 0:
                return d
        return None

    async def count_by_difficulty(self, difficulty: int) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Question).where(Question.difficulty == difficulty)
        )
        return result.scalar() or 0
