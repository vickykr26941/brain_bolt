"""Adaptive difficulty algorithm."""
from app.config import settings


def get_next_difficulty(current_difficulty: int, correct: bool) -> int:
    """
    Compute next difficulty based on answer correctness.
    Correct -> increase (max 5), Wrong -> decrease (min 1).
    """
    if correct:
        return min(current_difficulty + 1, settings.difficulty_max)
    return max(current_difficulty - 1, settings.difficulty_min)
