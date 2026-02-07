# BrainBolt Client

Example client for the BrainBolt API. **Detachable** - no app imports, HTTP only.

## Structure (Separation of Concerns)

```
client/
├── transport.py       # HTTP abstraction (swap requests/httpx)
├── api_client.py      # Low-level API calls
├── brainbolt_client.py # High-level client, typed methods
├── examples/
│   ├── cli_example.py       # Interactive quiz
│   └── programmatic_example.py
└── README.md
```

| Layer | Responsibility |
|-------|----------------|
| **transport** | HTTP GET/POST. Swap implementation without changing upper layers. |
| **api_client** | Raw API calls, auth headers, error handling. |
| **brainbolt_client** | Typed methods, session flow, business logic. |

## Usage

```python
from client import BrainBoltClient

client = BrainBoltClient(base_url="http://localhost:8000")

# Auth
client.signup("user@example.com", "password123")
client.login("user@example.com", "password123")

# Quiz
q = client.get_next_question()
print(q.prompt, q.choices)

result = client.submit_answer(q.session_id, q.question_id, q.choices[0], q.state_version)
print(result.correct, result.total_score)

# Metrics & Leaderboards
metrics = client.get_metrics()
leaderboard = client.get_score_leaderboard()
```

## Run Examples

```bash
# Interactive CLI
python -m client.examples.cli_example

# Programmatic (no input)
python -m client.examples.programmatic_example
```

## Run in Docker

```bash
# Programmatic (runs once, then exits)
docker-compose --profile client up client

# Interactive CLI
docker-compose run --rm -it client python -m client.examples.cli_example
```

Uses `API_URL=http://app:8000` inside Docker.

## Detaching

To use in another project:

1. Copy the `client/` folder.
2. Add `requests` to requirements.
3. No other dependencies.

The client uses only HTTP - no imports from `app/`.
