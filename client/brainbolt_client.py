"""
High-level BrainBolt client - typed methods, session flow, business logic.

Separation of concern: orchestrates API calls, manages session state for quiz flow.
"""
from dataclasses import dataclass
from typing import Any

from client.api_client import APIClient, APIError
from client.transport import RequestsTransport, Transport


@dataclass
class Question:
    question_id: str
    difficulty: int
    prompt: str
    choices: list[str]
    session_id: str
    state_version: int
    current_score: float
    current_streak: int


@dataclass
class AnswerResult:
    correct: bool
    new_difficulty: int
    new_streak: int
    score_delta: float
    total_score: float
    state_version: int
    leaderboard_rank_score: int | None
    leaderboard_rank_streak: int | None


@dataclass
class Metrics:
    current_difficulty: int
    streak: int
    max_streak: int
    total_score: float
    accuracy: float
    difficulty_histogram: dict[str, int]
    recent_performance: list[str]


@dataclass
class LeaderboardEntry:
    user_id: str
    total_score: float | None
    max_streak: int | None
    rank: int


@dataclass
class Leaderboard:
    entries: list[LeaderboardEntry]
    user_rank: int | None


class BrainBoltClient:
    """
    High-level client for BrainBolt API.

    Detachable: no app imports. Uses HTTP only.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        transport: Transport | None = None,
    ):
        self._transport = transport or RequestsTransport(base_url)
        self._api = APIClient(self._transport)
        self._session_id: str | None = None

    @property
    def is_authenticated(self) -> bool:
        return self._api._token is not None

    def signup(self, email: str, password: str) -> dict[str, Any]:
        return self._api.signup(email, password)

    def login(self, email: str, password: str) -> None:
        data = self._api.login(email, password)
        self._api.set_token(data["access_token"])

    def get_next_question(self, session_id: str | None = None) -> Question:
        sid = session_id or self._session_id
        data = self._api.get_next_question(session_id=sid)
        self._session_id = data["session_id"]
        return Question(
            question_id=data["question_id"],
            difficulty=data["difficulty"],
            prompt=data["prompt"],
            choices=data["choices"],
            session_id=data["session_id"],
            state_version=data["state_version"],
            current_score=data["current_score"],
            current_streak=data["current_streak"],
        )

    def submit_answer(
        self,
        session_id: str,
        question_id: str,
        answer: str,
        state_version: int,
        idempotency_key: str | None = None,
    ) -> AnswerResult:
        data = self._api.submit_answer(
            session_id=session_id,
            question_id=question_id,
            answer=answer,
            state_version=state_version,
            answer_idempotency_key=idempotency_key,
        )
        return AnswerResult(
            correct=data["correct"],
            new_difficulty=data["new_difficulty"],
            new_streak=data["new_streak"],
            score_delta=data["score_delta"],
            total_score=data["total_score"],
            state_version=data["state_version"],
            leaderboard_rank_score=data.get("leaderboard_rank_score"),
            leaderboard_rank_streak=data.get("leaderboard_rank_streak"),
        )

    def get_metrics(self) -> Metrics:
        data = self._api.get_metrics()
        return Metrics(
            current_difficulty=data["current_difficulty"],
            streak=data["streak"],
            max_streak=data["max_streak"],
            total_score=data["total_score"],
            accuracy=data["accuracy"],
            difficulty_histogram=data["difficulty_histogram"],
            recent_performance=data["recent_performance"],
        )

    def get_score_leaderboard(self, limit: int = 10) -> Leaderboard:
        data = self._api.get_score_leaderboard(limit=limit)
        entries = [
            LeaderboardEntry(
                user_id=e["user_id"],
                total_score=e.get("total_score"),
                max_streak=e.get("max_streak"),
                rank=e["rank"],
            )
            for e in data["entries"]
        ]
        return Leaderboard(entries=entries, user_rank=data.get("user_rank"))

    def get_streak_leaderboard(self, limit: int = 10) -> Leaderboard:
        data = self._api.get_streak_leaderboard(limit=limit)
        entries = [
            LeaderboardEntry(
                user_id=e["user_id"],
                total_score=e.get("total_score"),
                max_streak=e.get("max_streak"),
                rank=e["rank"],
            )
            for e in data["entries"]
        ]
        return Leaderboard(entries=entries, user_rank=data.get("user_rank"))
