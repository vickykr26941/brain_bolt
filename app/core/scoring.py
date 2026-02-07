"""Score calculation with streak multiplier."""
from app.config import settings


def compute_score_delta(difficulty: int, correct: bool, streak: int) -> float:
    """
    Compute score delta for a correct answer.
    Formula: BASE_SCORE * difficulty * min(1 + streak * step, cap)
    """
    if not correct:
        return 0.0
    streak_multiplier = min(
        1 + streak * settings.streak_multiplier_per_step,
        settings.streak_multiplier_cap,
    )
    return settings.base_score * difficulty * streak_multiplier
