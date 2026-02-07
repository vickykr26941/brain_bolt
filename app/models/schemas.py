"""Pydantic request/response schemas."""
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, EmailStr, Field


# Auth
class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)


class SignupResponse(BaseModel):
    id: str
    email: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Quiz - Next
class NextQuestionResponse(BaseModel):
    question_id: str
    difficulty: int
    prompt: str
    choices: list[str]
    session_id: str
    state_version: int
    current_score: float
    current_streak: int


# Quiz - Answer
class AnswerRequest(BaseModel):
    session_id: str
    question_id: str
    answer: str
    state_version: int
    answer_idempotency_key: str


class AnswerResponse(BaseModel):
    correct: bool
    new_difficulty: int
    new_streak: int
    score_delta: float
    total_score: float
    state_version: int
    leaderboard_rank_score: int | None
    leaderboard_rank_streak: int | None


# Metrics
class MetricsResponse(BaseModel):
    current_difficulty: int
    streak: int
    max_streak: int
    total_score: float
    accuracy: float
    difficulty_histogram: dict[str, int]
    recent_performance: list[str]


# Leaderboard
class LeaderboardEntry(BaseModel):
    user_id: str
    total_score: float | None = None
    max_streak: int | None = None
    rank: int


class LeaderboardResponse(BaseModel):
    entries: list[LeaderboardEntry]
    user_rank: int | None = None
