# BrainBolt - Adaptive Infinite Quiz Platform

Adaptive quiz app. One question at a time. Correct → harder; wrong → easier. Streaks multiply score. Live leaderboards.

📖 **Full project explanation** — See [PROJECT_EXPLANATION.md](./PROJECT_EXPLANATION.md) for database structure, table relationships, code flow, streak/score management, and API behavior.

## Tech Stack

- **Backend**: Python 3.11, FastAPI
- **DB**: MySQL 8
- **Cache**: Redis 7
- **Auth**: JWT

## Quick Start

### Local (MySQL + Redis required)

```bash
# Create venv and install
python -m venv venv && source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# Copy env
cp .env.example .env

# Start MySQL and Redis (docker-compose or local)
docker-compose up -d mysql redis

# Create tables + seed 1000 questions
python -m scripts.seed_questions

# Run app
uvicorn app.main:app --reload
```

### Docker

```bash
docker-compose up -d

# Seed questions (first time only)
docker-compose exec app python -m scripts.seed_questions
```

## API Flow

1. **Signup** `POST /v1/auth/signup` → `{ email, password }`
2. **Login** `POST /v1/auth/login` → `{ access_token }`
3. **Next question** `GET /v1/quiz/next?session_id=...` (Header: `Authorization: Bearer <token>`)
4. **Submit answer** `POST /v1/quiz/answer` (same header)
5. **Metrics** `GET /v1/quiz/metrics`
6. **Leaderboards** `GET /v1/leaderboard/score`, `GET /v1/leaderboard/streak`

## Postman

Import `postman/BrainBolt_API.postman_collection.json` into Postman. Flow: Signup → Login → Get Next Question → Submit Answer. Token and session/question state are auto-saved between requests.

## Example Client

```bash
# Local
python -m client.examples.cli_example
python -m client.examples.programmatic_example

# Docker (with app running)
docker-compose --profile client up client                    # programmatic
docker-compose run --rm -it client python -m client.examples.cli_example  # interactive
```

See `client/README.md` for structure and detach instructions.

## Load Test (Optional)

```bash
# Install locust
pip install locust

# Run (edit locustfile.py for your base URL and token)
locust -f locustfile.py --host http://localhost:8000
```

## Env Vars

| Var | Default |
|-----|---------|
| DATABASE_URL | mysql+aiomysql://brainbolt:brainbolt@localhost:3306/brainbolt |
| REDIS_URL | redis://localhost:6379/0 |
| JWT_SECRET_KEY | change-me-in-production |

## Question Schema (LLM-Ready)

Questions have `source`: `seeded` \| `llm_generated`. Future LLM-generated questions can be inserted at runtime with `source='llm_generated'`.
