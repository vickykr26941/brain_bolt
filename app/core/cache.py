"""Cache keys and TTL constants."""
from app.config import settings

# TTLs (seconds)
USER_STATE_TTL = 60 * 60 * 24  # 24h
QUESTION_POOL_TTL = 60 * 60  # 1h
IDEMPOTENCY_TTL = 60 * 60 * 24  # 24h


def user_state_key(user_id: str) -> str:
    return f"user_state:{user_id}"


def question_pool_key(difficulty: int) -> str:
    return f"question_pool:{difficulty}"


def idempotency_key(key: str) -> str:
    return f"idempotency:{key}"


LEADERBOARD_SCORE_KEY = "leaderboard:score"
LEADERBOARD_STREAK_KEY = "leaderboard:streak"
