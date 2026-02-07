#!/usr/bin/env python3
"""
CLI example - interactive quiz flow using BrainBoltClient.

Run: python -m client.examples.cli_example
Or:  python client/examples/cli_example.py

Requires: requests (pip install requests)
"""
import sys
from pathlib import Path

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from client.brainbolt_client import BrainBoltClient
from client.api_client import APIError


def main():
    import os
    base_url = os.getenv("API_URL", "http://localhost:8000")
    client = BrainBoltClient(base_url=base_url)

    print("=== BrainBolt CLI Example ===\n")

    # Signup / Login
    email = input("Email: ").strip() or "demo@example.com"
    password = input("Password: ").strip() or "demo12345"

    try:
        client.signup(email, password)
        print("Signed up.")
    except APIError as e:
        body = str(e.body or "")
        if e.status_code == 400 and "already" in body.lower():
            print("User exists, logging in...")
        else:
            raise

    client.login(email, password)
    print("Logged in.\n")

    # Quiz loop
    while True:
        print("-" * 40)
        q = client.get_next_question()
        print(f"Difficulty {q.difficulty} | Score: {q.current_score} | Streak: {q.current_streak}")
        print(f"\n{q.prompt}\n")

        for i, choice in enumerate(q.choices, 1):
            print(f"  {i}. {choice}")
        print("  0. Quit")

        raw = input("\nChoice (1-{}): ".format(len(q.choices))).strip()
        if raw == "0":
            break

        try:
            idx = int(raw)
            if 1 <= idx <= len(q.choices):
                answer = q.choices[idx - 1]
            else:
                print("Invalid choice.")
                continue
        except ValueError:
            print("Invalid input.")
            continue

        result = client.submit_answer(
            q.session_id, q.question_id, answer, q.state_version
        )

        status = "✓ Correct!" if result.correct else "✗ Wrong"
        print(f"\n{status} | +{result.score_delta} | Total: {result.total_score}")
        print(f"New difficulty: {result.new_difficulty} | Streak: {result.new_streak}\n")

    # Summary
    metrics = client.get_metrics()
    print("\n=== Your Metrics ===")
    print(f"Score: {metrics.total_score} | Streak: {metrics.streak} | Max Streak: {metrics.max_streak}")
    print(f"Accuracy: {metrics.accuracy:.1%}")

    score_lb = client.get_score_leaderboard(limit=5)
    print(f"\n=== Top 5 by Score (your rank: {score_lb.user_rank}) ===")
    for e in score_lb.entries:
        mark = " <-- you" if score_lb.user_rank and e.rank == score_lb.user_rank else ""
        print(f"  #{e.rank} {e.user_id[:8]}... {e.total_score or 0}{mark}")

    print("\nDone.")


if __name__ == "__main__":
    main()
