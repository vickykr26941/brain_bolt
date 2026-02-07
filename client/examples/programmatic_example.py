#!/usr/bin/env python3
"""
Programmatic example - run quiz flow without user input.

Run: python -m client.examples.programmatic_example
Docker: API_URL env (default http://app:8000 in container)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from client.brainbolt_client import BrainBoltClient
from client.api_client import APIError


def main():
    base_url = os.getenv("API_URL", "http://localhost:8000")
    client = BrainBoltClient(base_url=base_url)
    email = "demo@example.com"
    password = "demo12345"

    # Auth
    try:
        client.signup(email, password)
    except APIError as e:
        if e.status_code != 400:
            raise
    client.login(email, password)

    # Answer 3 questions (pick first choice each time)
    for i in range(3):
        q = client.get_next_question()
        result = client.submit_answer(
            q.session_id, q.question_id, q.choices[0], q.state_version
        )
        print(f"Q{i+1}: {'✓' if result.correct else '✗'} | Score: {result.total_score}")

    metrics = client.get_metrics()
    print(f"\nFinal: Score={metrics.total_score}, Accuracy={metrics.accuracy:.1%}")


if __name__ == "__main__":
    main()
