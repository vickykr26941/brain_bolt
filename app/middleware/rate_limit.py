"""Rate limiting middleware - 100 req/min per user."""
from collections import defaultdict
from time import time
from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.config import settings
from app.middleware.auth import get_current_user_id

# In-memory rate limit (for single-instance; use Redis for multi-instance)
_user_requests: dict[str, list[float]] = defaultdict(list)
WINDOW = 60  # seconds


def _clean_old(user_id: str) -> None:
    now = time()
    cutoff = now - WINDOW
    _user_requests[user_id] = [t for t in _user_requests[user_id] if t > cutoff]


def check_rate_limit(user_id: str) -> None:
    _clean_old(user_id)
    if len(_user_requests[user_id]) >= settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Try again later.",
        )
    _user_requests[user_id].append(time())


async def rate_limit_dependency(
    user_id: Annotated[str, Depends(get_current_user_id)],
) -> str:
    check_rate_limit(user_id)
    return user_id
