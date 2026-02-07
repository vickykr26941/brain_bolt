"""Quiz service - next question, submit answer."""
import hashlib
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.adaptive import get_next_difficulty
from app.core.cache import (
    LEADERBOARD_SCORE_KEY,
    LEADERBOARD_STREAK_KEY,
    idempotency_key,
    user_state_key,
)
from app.core.redis_client import get_redis
from app.core.scoring import compute_score_delta
from app.core.database import get_db
from app.models.db_models import UserState
from app.repositories.answer_repo import AnswerRepo
from app.repositories.leaderboard_repo import LeaderboardRepo
from app.repositories.question_repo import QuestionRepo
from app.repositories.user_state_repo import UserStateRepo


def _hash_answer(answer: str) -> str:
    return hashlib.sha256(answer.strip().lower().encode()).hexdigest()


class QuizService:
    def __init__(
        self,
        db: Annotated[AsyncSession, Depends(get_db)],
    ):
        self.db = db
        self.user_state_repo = UserStateRepo(db)
        self.question_repo = QuestionRepo(db)
        self.answer_repo = AnswerRepo(db)
        self.leaderboard_repo = LeaderboardRepo(db)

    async def get_next_question(
        self, user_id: str, session_id: str | None = None
    ) -> dict:

        redis = await get_redis()
        state = await self.user_state_repo.get_or_create(user_id)

        # streak decay: if last_answer_at > 24h ago, reset streak
        if state.last_answer_at:
            decay_threshold = datetime.utcnow() - timedelta(
                hours=settings.streak_decay_hours
            )
            if state.last_answer_at < decay_threshold:
                state.streak = 0
                state.state_version += 1
                await self.db.flush()

        # determine difficulty for next question (first question = 1)
        difficulty = state.current_difficulty

        # exclude last question to avoid immediate repeat
        exclude = [state.last_question_id] if state.last_question_id else []
        question = await self.question_repo.get_random_by_difficulty(
            difficulty, exclude_ids=exclude
        )
        if question is None:
            fd = await self.question_repo.get_fallback_difficulty(difficulty)
            if fd is not None:
                question = await self.question_repo.get_random_by_difficulty(fd, exclude)
        if question is None:
            raise ValueError("No questions available")

        sid = session_id or str(uuid.uuid4())

        # cache user state
        await redis.setex(
            user_state_key(user_id),
            60 * 60 * 24,
            f"{state.state_version}:{state.streak}:{float(state.total_score)}",
        )

        return {
            "question_id": question.id,
            "difficulty": question.difficulty,
            "prompt": question.prompt,
            "choices": question.choices,
            "session_id": sid,
            "state_version": state.state_version,
            "current_score": float(state.total_score),
            "current_streak": state.streak,
        }

    async def submit_answer(
        self,
        user_id: str,
        session_id: str,
        question_id: str,
        answer: str,
        state_version: int,
        answer_idempotency_key: str,
    ) -> dict:
        redis = await get_redis()

        # idempotency: if same request retried, return cached result
        existing_by_key = await self.answer_repo.get_by_idempotency_key(
            answer_idempotency_key
        )
        if existing_by_key:
            state = await self.user_state_repo.get_by_user_id(user_id)
            rank_score = await self._get_user_rank(user_id, LEADERBOARD_SCORE_KEY)
            rank_streak = await self._get_user_rank(user_id, LEADERBOARD_STREAK_KEY)
            return {
                "correct": existing_by_key.correct,
                "new_difficulty": state.current_difficulty if state else 1,
                "new_streak": state.streak if state else 0,
                "score_delta": float(existing_by_key.score_delta),
                "total_score": float(state.total_score) if state else 0,
                "state_version": state.state_version if state else 0,
                "leaderboard_rank_score": rank_score,
                "leaderboard_rank_streak": rank_streak,
            }

        # already answered: user trying to answer same question again (different key)
        existing_by_question = await self.answer_repo.get_by_user_and_question(
            user_id, question_id
        )
        if existing_by_question:
            raise ValueError("Question already answered")

        # state version check
        state = await self.user_state_repo.get_or_create(user_id)
        if state.state_version != state_version:
            raise ValueError("State version mismatch - please refetch")

        question = await self.question_repo.get_by_id(question_id)
        if question is None:
            raise ValueError("Question not found")

        correct = _hash_answer(answer) == question.correct_answer_hash
        new_difficulty = get_next_difficulty(state.current_difficulty, correct)
        new_streak = (state.streak + 1) if correct else 0
        new_max_streak = max(state.max_streak, new_streak)
        score_delta = compute_score_delta(
            question.difficulty, correct, state.streak
        )
        new_version = state_version + 1

        # persist answer log
        await self.answer_repo.create(
            user_id=user_id,
            question_id=question_id,
            session_id=session_id,
            difficulty=question.difficulty,
            answer=answer,
            correct=correct,
            score_delta=score_delta,
            streak_at_answer=state.streak,
            idempotency_key=answer_idempotency_key,
        )

        # update user state
        await self.user_state_repo.update_after_answer(
            user_id=user_id,
            new_difficulty=new_difficulty,
            new_streak=new_streak,
            new_max_streak=new_max_streak,
            score_delta=score_delta,
            last_question_id=question_id,
            state_version=new_version,
        )

        # update leaderboards in DB (state.total_score already includes score_delta from update_after_answer)
        total_score = float(state.total_score)
        await self.leaderboard_repo.upsert_score(user_id, total_score)
        await self.leaderboard_repo.upsert_streak(user_id, new_max_streak)

        # update Redis sorted sets
        await redis.zadd(LEADERBOARD_SCORE_KEY, {user_id: total_score})
        await redis.zadd(LEADERBOARD_STREAK_KEY, {user_id: new_max_streak})

        # invalidate user state cache
        await redis.delete(user_state_key(user_id))

        rank_score = await self._get_user_rank(user_id, LEADERBOARD_SCORE_KEY)
        rank_streak = await self._get_user_rank(user_id, LEADERBOARD_STREAK_KEY)

        return {
            "correct": correct,
            "new_difficulty": new_difficulty,
            "new_streak": new_streak,
            "score_delta": score_delta,
            "total_score": total_score,
            "state_version": new_version,
            "leaderboard_rank_score": rank_score,
            "leaderboard_rank_streak": rank_streak,
        }

    async def _get_user_rank(self, user_id: str, key: str) -> int | None:
        """Rank 1-based. Both leaderboards use higher=better (zrevrank)."""
        try:
            redis = await get_redis()
            rank = await redis.zrevrank(key, user_id)
            return (rank + 1) if rank is not None else None
        except Exception:
            return None
