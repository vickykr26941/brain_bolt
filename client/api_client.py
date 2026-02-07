"""
Low-level API client - raw HTTP calls to BrainBolt API.

Separation of concern: knows only about HTTP paths and responses. No business logic.
"""
import uuid
from typing import Any

from client.transport import Response, Transport


class APIError(Exception):
    def __init__(self, message: str, status_code: int | None = None, body: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


class APIClient:
    """Low-level API client. Handles HTTP, auth headers, error parsing."""

    def __init__(self, transport: Transport, token: str | None = None):
        self.transport = transport
        self._token = token

    def set_token(self, token: str) -> None:
        self._token = token

    def _headers(self, auth: bool = True) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if auth and self._token:
            h["Authorization"] = f"Bearer {self._token}"
        return h

    def _check(self, r: Response, context: str = "") -> dict:
        if not r.ok:
            raise APIError(
                f"{context}: {r.status_code}",
                status_code=r.status_code,
                body=r.body,
            )
        if r.body is None:
            raise APIError(f"{context}: empty response")
        return r.body if isinstance(r.body, dict) else {"data": r.body}

    # Auth
    def signup(self, email: str, password: str) -> dict:
        r = self.transport.post(
            "/v1/auth/signup",
            json={"email": email, "password": password},
            headers=self._headers(auth=False),
        )
        return self._check(r, "signup")

    def login(self, email: str, password: str) -> dict:
        r = self.transport.post(
            "/v1/auth/login",
            json={"email": email, "password": password},
            headers=self._headers(auth=False),
        )
        return self._check(r, "login")

    # Quiz
    def get_next_question(self, session_id: str | None = None) -> dict:
        path = "/v1/quiz/next"
        if session_id:
            path = f"{path}?session_id={session_id}"
        r = self.transport.get(path, headers=self._headers())
        return self._check(r, "get_next_question")

    def submit_answer(
        self,
        session_id: str,
        question_id: str,
        answer: str,
        state_version: int,
        answer_idempotency_key: str | None = None,
    ) -> dict:
        r = self.transport.post(
            "/v1/quiz/answer",
            json={
                "session_id": session_id,
                "question_id": question_id,
                "answer": answer,
                "state_version": state_version,
                "answer_idempotency_key": answer_idempotency_key or str(uuid.uuid4()),
            },
            headers=self._headers(),
        )
        return self._check(r, "submit_answer")

    def get_metrics(self) -> dict:
        r = self.transport.get("/v1/quiz/metrics", headers=self._headers())
        return self._check(r, "get_metrics")

    # Leaderboard
    def get_score_leaderboard(self, limit: int = 10) -> dict:
        r = self.transport.get(
            f"/v1/leaderboard/score?limit={limit}", headers=self._headers()
        )
        return self._check(r, "get_score_leaderboard")

    def get_streak_leaderboard(self, limit: int = 10) -> dict:
        r = self.transport.get(
            f"/v1/leaderboard/streak?limit={limit}", headers=self._headers()
        )
        return self._check(r, "get_streak_leaderboard")
