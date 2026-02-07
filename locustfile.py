"""
Load test for BrainBolt APIs.
Run: locust -f locustfile.py --host http://localhost:8000
Config: 50 users, 5 min (optional) - set in Locust UI.
"""
import uuid

from locust import HttpUser, task, between


class BrainBoltUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        """Signup, login, get token."""
        email = f"loadtest_{uuid.uuid4().hex[:8]}@example.com"
        password = "testpass123"
        self.client.post("/v1/auth/signup", json={"email": email, "password": password})
        r = self.client.post("/v1/auth/login", json={"email": email, "password": password})
        self.token = r.json().get("access_token")
        self.session_id = None
        self.question_id = None
        self.state_version = 0

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    @task(5)
    def get_next_question(self):
        qs = f"?session_id={self.session_id}" if self.session_id else ""
        r = self.client.get(f"/v1/quiz/next{qs}", headers=self._headers())
        if r.status_code == 200:
            data = r.json()
            self.session_id = data.get("session_id")
            self.question_id = data.get("question_id")
            self.state_version = data.get("state_version", 0)

    @task(3)
    def submit_answer(self):
        if not self.question_id:
            return
        payload = {
            "session_id": self.session_id or str(uuid.uuid4()),
            "question_id": self.question_id,
            "answer": "0",  # Often wrong - for load
            "state_version": self.state_version,
            "answer_idempotency_key": str(uuid.uuid4()),
        }
        r = self.client.post("/v1/quiz/answer", json=payload, headers=self._headers())
        if r.status_code == 200:
            data = r.json()
            self.state_version = data.get("state_version", 0)
            self.question_id = None  # Will get next on next task

    @task(2)
    def get_metrics(self):
        self.client.get("/v1/quiz/metrics", headers=self._headers())

    @task(1)
    def get_leaderboard_score(self):
        self.client.get("/v1/leaderboard/score", headers=self._headers())

    @task(1)
    def get_leaderboard_streak(self):
        self.client.get("/v1/leaderboard/streak", headers=self._headers())
