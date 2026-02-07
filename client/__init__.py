"""
BrainBolt API client - detachable, separation of concerns.

Layers:
  - transport: HTTP abstraction (swap for different impl)
  - api_client: Low-level API calls
  - brainbolt_client: High-level client with typed methods

Usage:
  from client import BrainBoltClient
  client = BrainBoltClient(base_url="http://localhost:8000")
  client.signup("user@example.com", "password")
  client.login("user@example.com", "password")
  q = client.get_next_question()
  client.submit_answer(q["session_id"], q["question_id"], q["choices"][0], q["state_version"])
"""
from client.brainbolt_client import BrainBoltClient

__all__ = ["BrainBoltClient"]
