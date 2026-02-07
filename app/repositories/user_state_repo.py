"""User state repository."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import UserState


class UserStateRepo:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_user_id(self, user_id: str) -> UserState | None:
        result = await self.db.execute(
            select(UserState).where(UserState.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_or_create(self, user_id: str) -> UserState:
        state = await self.get_by_user_id(user_id)
        if state is None:
            state = UserState(user_id=user_id)
            self.db.add(state)
            await self.db.flush()
        return state

    async def update_after_answer(
        self,
        user_id: str,
        new_difficulty: int,
        new_streak: int,
        new_max_streak: int,
        score_delta: float,
        last_question_id: str,
        state_version: int,
    ) -> UserState:
        state = await self.get_or_create(user_id)
        state.current_difficulty = new_difficulty
        state.streak = new_streak
        state.max_streak = max(state.max_streak, new_max_streak)
        state.total_score = float(state.total_score) + score_delta
        state.last_question_id = last_question_id
        state.state_version = state_version
        state.last_answer_at = datetime.utcnow()
        await self.db.flush()
        return state
