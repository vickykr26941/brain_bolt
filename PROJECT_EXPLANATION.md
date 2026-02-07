# BrainBolt - Complete Project Explanation

A comprehensive guide to the BrainBolt adaptive quiz platform: database structure, code flow, streak/score management, and API behavior.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Tech Stack & Architecture](#tech-stack--architecture)
3. [Database Structure & Relationships](#database-structure--relationships)
4. [Where Database is Used](#where-database-is-used)
5. [Code Flow](#code-flow)
6. [Streak & Score Management](#streak--score-management)
7. [API Reference & Data Flow](#api-reference--data-flow)

---

## Project Overview

**BrainBolt** is an adaptive infinite quiz platform where:

- **One question at a time** — users get questions one by one
- **Adaptive difficulty** — correct answers → harder questions; wrong answers → easier
- **Streak multiplier** — consecutive correct answers multiply your score
- **Live leaderboards** — rankings by total score and max streak

Questions are stored in MySQL with difficulty levels 1–5. The system supports future LLM-generated questions via a `source` field (`seeded` | `llm_generated`).

---

## Tech Stack & Architecture

| Component | Technology |
|-----------|------------|
| Backend | Python 3.11, FastAPI |
| Database | MySQL 8 (async via aiomysql) |
| Cache | Redis 7 (leaderboard sorted sets, optional user state cache) |
| Auth | JWT (python-jose) + bcrypt password hashing |

**Project structure:**

```
app/
├── main.py              # FastAPI app, lifespan, route registration
├── config.py            # Settings (env vars)
├── api/v1/               # API routes
│   ├── auth.py          # Signup, Login
│   ├── quiz.py          # Next question, Submit answer, Metrics
│   └── leaderboard.py   # Score & Streak leaderboards
├── core/                 # Business logic & infrastructure
│   ├── adaptive.py      # Difficulty adjustment algorithm
│   ├── scoring.py       # Score calculation with streak multiplier
│   ├── cache.py         # Redis key definitions
│   ├── database.py      # SQLAlchemy async engine & session
│   └── redis_client.py  # Redis connection
├── middleware/
│   ├── auth.py          # JWT creation/validation, password hashing
│   └── rate_limit.py    # 100 req/min per user
├── models/
│   ├── db_models.py     # SQLAlchemy ORM models
│   └── schemas.py       # Pydantic request/response schemas
├── repositories/        # Data access layer
│   ├── user_repo.py
│   ├── user_state_repo.py
│   ├── question_repo.py
│   ├── answer_repo.py
│   └── leaderboard_repo.py
└── services/            # Business logic orchestration
    ├── quiz_service.py
    ├── metrics_service.py
    └── leaderboard_service.py
```

---

## Database Structure & Relationships

### Entity Relationship Diagram

```
┌─────────────┐
│   users     │
├─────────────┤
│ id (PK)     │◄──────┐
│ email       │       │
│ password_hash│      │
│ created_at  │       │
└─────────────┘       │
                      │
┌─────────────────┐   │     ┌──────────────────┐
│   user_state    │   │     │    questions      │
├─────────────────┤   │     ├──────────────────┤
│ user_id (PK, FK)│───┘     │ id (PK)          │◄──────┐
│ current_difficulty│      │ difficulty       │       │
│ streak          │        │ prompt           │       │
│ max_streak      │        │ choices (JSON)    │       │
│ total_score     │        │ correct_answer_hash│      │
│ last_question_id│────────┼►question_id (FK)  │       │
│ last_answer_at  │        │ source           │       │
│ state_version   │        │ tags (JSON)      │       │
│ updated_at      │        │ created_at       │       │
└─────────────────┘        └──────────────────┘       │
                                                      │
┌─────────────────┐   ┌────────────────────────────┐│
│ answer_log      │   │  leaderboard_score          ││
├─────────────────┤   ├────────────────────────────┤│
│ id (PK)         │   │ user_id (PK, FK)           ││
│ user_id (FK)    │───┤ total_score                ││
│ question_id (FK)│───┘ updated_at                  ││
│ session_id      │   └────────────────────────────┘│
│ difficulty      │                                  │
│ answer          │   ┌────────────────────────────┐│
│ correct         │   │  leaderboard_streak        ││
│ score_delta     │   ├────────────────────────────┤│
│ streak_at_answer│   │ user_id (PK, FK)           ││
│ answered_at     │   │ max_streak                 ││
│ idempotency_key │   │ updated_at                  ││
└─────────────────┘   └────────────────────────────┘│
```

### Table Descriptions

| Table | Purpose |
|-------|---------|
| **users** | User accounts. `id` (UUID), `email` (unique), `password_hash`, `created_at`. |
| **questions** | Quiz questions. `difficulty` (1–5), `prompt`, `choices` (JSON array), `correct_answer_hash` (SHA256 of answer), `source` (seeded/llm_generated). |
| **user_state** | Per-user quiz progress. Tracks `current_difficulty`, `streak`, `max_streak`, `total_score`, `last_question_id`, `state_version` (optimistic concurrency). |
| **answer_log** | Every submitted answer. For analytics, idempotency, and metrics. `idempotency_key` ensures duplicate submissions return same result. |
| **leaderboard_score** | Denormalized total score per user for fast leaderboard queries. |
| **leaderboard_streak** | Denormalized max streak per user for fast leaderboard queries. |

### Relationships

- **users** → **user_state**: 1:1 (user_id FK, CASCADE on delete)
- **users** → **answer_log**: 1:N (user_id FK, CASCADE on delete)
- **users** → **leaderboard_score** / **leaderboard_streak**: 1:1 (user_id PK/FK)
- **questions** → **user_state**: N:1 (last_question_id FK, nullable)
- **questions** → **answer_log**: N:1 (question_id FK)

---

## Where Database is Used

| Operation | Table(s) | Repository |
|-----------|----------|------------|
| Signup | users | UserRepo |
| Login | users | UserRepo |
| Get next question | user_state, questions | UserStateRepo, QuestionRepo |
| Submit answer | answer_log, user_state, leaderboard_score, leaderboard_streak | AnswerRepo, UserStateRepo, LeaderboardRepo |
| Metrics | user_state, answer_log | UserStateRepo, AnswerRepo |
| Leaderboards | leaderboard_score, leaderboard_streak | LeaderboardRepo |

**Redis** is used for:

- **Leaderboard sorted sets** (`leaderboard:score`, `leaderboard:streak`) — updated on each answer for fast rank lookups; DB is source of truth
- **User state cache** (optional) — `user_state:{user_id}` stores `state_version:streak:total_score` for 24h to reduce DB reads
- **Idempotency** — Answer idempotency is checked via DB (`answer_log.idempotency_key`), not Redis

---

## Code Flow

### 1. Application Startup (`main.py`)

```
1. lifespan() starts
2. init_db() → creates all tables if not exist (Base.metadata.create_all)
3. init_redis() → connects to Redis
4. Routes registered: /v1/auth/*, /v1/quiz/*, /v1/leaderboard/*
5. On shutdown: close_redis()
```

### 2. Auth Flow

```
POST /v1/auth/signup
  → UserRepo.get_by_email() — check if email exists
  → UserRepo.create() — hash password (bcrypt), insert user
  → return { id, email }

POST /v1/auth/login
  → UserRepo.get_by_email() — find user
  → verify_password() — bcrypt verify
  → create_access_token({"sub": user_id}) — JWT, 24h expiry
  → return { access_token }
```

### 3. Quiz Flow: Get Next Question

```
GET /v1/quiz/next?session_id=... (Bearer token)
  → rate_limit_dependency → get_current_user_id (JWT decode)
  → QuizService.get_next_question(user_id, session_id)

  QuizService.get_next_question:
    1. UserStateRepo.get_or_create(user_id) — load or create user_state
    2. Streak decay: if last_answer_at > 24h ago → streak = 0, state_version++
    3. difficulty = state.current_difficulty (first question = 1)
    4. exclude = [last_question_id] to avoid repeat
    5. QuestionRepo.get_random_by_difficulty(difficulty, exclude)
       → if none: get_fallback_difficulty (try ±1, ±2)
    6. session_id = query param or new UUID
    7. Redis: cache user state (state_version:streak:total_score) for 24h
    8. return { question_id, difficulty, prompt, choices, session_id, state_version, current_score, current_streak }
```

### 4. Quiz Flow: Submit Answer

```
POST /v1/quiz/answer (Bearer token)
  Body: { session_id, question_id, answer, state_version, answer_idempotency_key }
  → QuizService.submit_answer(...)

  QuizService.submit_answer:
    1. AnswerRepo.get_by_idempotency_key() — if exists, return cached result (idempotent)
    2. UserStateRepo.get_or_create() — load state
    3. State version check: state.state_version != state_version → raise "State version mismatch"
    4. QuestionRepo.get_by_id(question_id) — load question
    5. correct = SHA256(answer) == question.correct_answer_hash
    6. get_next_difficulty(current_difficulty, correct) — adaptive logic
    7. new_streak = streak+1 if correct else 0
    8. new_max_streak = max(max_streak, new_streak)
    9. compute_score_delta(difficulty, correct, streak) — scoring formula
    10. AnswerRepo.create() — persist answer_log
    11. UserStateRepo.update_after_answer() — update difficulty, streak, total_score, last_question_id
    12. LeaderboardRepo.upsert_score(), upsert_streak() — update leaderboard tables
    13. Redis: zadd leaderboard:score, leaderboard:streak — update sorted sets
    14. Redis: delete user_state cache
    15. Get rank from Redis (zrevrank)
    16. return { correct, new_difficulty, new_streak, score_delta, total_score, state_version, ranks }
```

### 5. Metrics Flow

```
GET /v1/quiz/metrics
  → MetricsService.get_metrics(user_id)

  MetricsService.get_metrics:
    1. UserStateRepo.get_by_user_id() — load user_state
    2. AnswerRepo.get_recent_by_user(limit=10) — last 10 answers
    3. SELECT COUNT(*) FROM answer_log WHERE user_id = ? AND correct = true
    4. accuracy = correct_count / total
    5. SELECT difficulty, COUNT(*) ... GROUP BY difficulty — histogram
    6. return { current_difficulty, streak, max_streak, total_score, accuracy, difficulty_histogram, recent_performance }
```

### 6. Leaderboard Flow

```
GET /v1/leaderboard/score?limit=10
  → LeaderboardService.get_score_leaderboard(limit, user_id)
  → LeaderboardRepo.get_top_scores(limit) — ORDER BY total_score DESC
  → LeaderboardRepo.get_user_score_rank(user_id) — find user's rank in full list
  → return { entries: [{ user_id, total_score, rank }], user_rank }

GET /v1/leaderboard/streak?limit=10
  → LeaderboardService.get_streak_leaderboard(limit, user_id)
  → LeaderboardRepo.get_top_streaks(limit) — ORDER BY max_streak DESC
  → LeaderboardRepo.get_user_streak_rank(user_id)
  → return { entries: [{ user_id, max_streak, rank }], user_rank }
```

---

## Streak & Score Management

### Streak Logic

| Event | Streak Change |
|-------|---------------|
| Correct answer | `streak = streak + 1` |
| Wrong answer | `streak = 0` |
| No answer for 24+ hours | `streak = 0` (decay on next `get_next_question`) |

**max_streak** is the highest streak ever achieved for that user, stored in `user_state` and `leaderboard_streak`.

### Score Formula

**Only correct answers earn points.** Wrong answers give `score_delta = 0`.

```
score_delta = BASE_SCORE × difficulty × streak_multiplier
```

Where:

- `BASE_SCORE` = 10 (config)
- `streak_multiplier` = min(1 + streak × 0.2, 3.0)

Examples:

| Difficulty | Streak | Multiplier | Score Delta |
|------------|--------|------------|-------------|
| 1 | 0 | 1.0 | 10 |
| 1 | 5 | 2.0 | 20 |
| 3 | 10 | 3.0 (capped) | 90 |
| 5 | 0 | 1.0 | 50 |

### Where Score & Streak Are Stored

| Data | Table | When Updated |
|------|-------|--------------|
| total_score | user_state | After every answer |
| total_score | leaderboard_score | After every answer |
| streak | user_state | After every answer |
| max_streak | user_state | After every answer (if new max) |
| max_streak | leaderboard_streak | After every answer (if new max) |
| score_delta, streak_at_answer | answer_log | Every answer (audit trail) |

---

## API Reference & Data Flow

### Auth (no JWT required)

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| POST | /v1/auth/signup | `{ email, password }` (min 8 chars) | `{ id, email }` |
| POST | /v1/auth/login | `{ email, password }` | `{ access_token }` |

### Quiz (JWT required: `Authorization: Bearer <token>`)

| Method | Endpoint | Request | Response |
|--------|----------|---------|----------|
| GET | /v1/quiz/next | `?session_id=...` (optional) | `{ question_id, difficulty, prompt, choices, session_id, state_version, current_score, current_streak }` |
| POST | /v1/quiz/answer | `{ session_id, question_id, answer, state_version, answer_idempotency_key }` | `{ correct, new_difficulty, new_streak, score_delta, total_score, state_version, leaderboard_rank_score, leaderboard_rank_streak }` |
| GET | /v1/quiz/metrics | — | `{ current_difficulty, streak, max_streak, total_score, accuracy, difficulty_histogram, recent_performance }` |

### Leaderboard (JWT required)

| Method | Endpoint | Query | Response |
|--------|----------|-------|----------|
| GET | /v1/leaderboard/score | `?limit=10` (1–100) | `{ entries: [{ user_id, total_score, rank }], user_rank }` |
| GET | /v1/leaderboard/streak | `?limit=10` (1–100) | `{ entries: [{ user_id, max_streak, rank }], user_rank }` |

### How APIs Give Data

1. **Next question** — Returns question + **current_score** and **current_streak** from `user_state` so the client can display them before answering.
2. **Submit answer** — Returns **score_delta**, **total_score**, **new_streak**, **new_difficulty**, and **leaderboard ranks** immediately after persisting.
3. **Metrics** — Aggregates from `user_state` and `answer_log`: accuracy, difficulty histogram, recent performance (last 10 answers as `["correct","wrong",...]`).
4. **Leaderboards** — Top N from `leaderboard_score` / `leaderboard_streak` tables; `user_rank` is the authenticated user's 1-based rank in the full list.

### Idempotency

Answer submission is idempotent via `answer_idempotency_key`. If the same key is sent again (e.g. retry), the API returns the previously stored result without re-processing.

### State Version (Optimistic Concurrency)

`state_version` is returned with each question and must be sent back when submitting the answer. If the user answered an old question (e.g. after refreshing and getting a new one), the server returns `409 Conflict` with "State version mismatch - please refetch". This prevents race conditions when multiple tabs or rapid clicks occur.

---

## Configuration (config.py)

| Variable | Default | Description |
|----------|---------|-------------|
| DATABASE_URL | mysql+aiomysql://brainbolt:brainbolt@localhost:3306/brainbolt | MySQL connection |
| REDIS_URL | redis://localhost:6379/0 | Redis connection |
| JWT_SECRET_KEY | change-me-in-production | JWT signing key |
| difficulty_min / difficulty_max | 1 / 5 | Difficulty range |
| streak_decay_hours | 24 | Hours of inactivity before streak resets |
| base_score | 10.0 | Base score per correct answer |
| streak_multiplier_per_step | 0.2 | Per streak point added to multiplier |
| streak_multiplier_cap | 3.0 | Max multiplier |
| rate_limit_per_minute | 100 | Requests per user per minute |

---

## Quick Start

```bash
# Local
docker-compose up -d mysql redis
python -m scripts.seed_questions   # Creates tables + 1000 questions
uvicorn app.main:app --reload

# Docker
docker-compose up -d
# Seed runs automatically on first app start
```

Postman collection: `postman/BrainBolt_API.postman_collection.json`


<!-- run mysql -->
# Connect to MySQL as the brainbolt user
docker-compose exec mysql mysql -u brainbolt -pbrainbolt brainbolt
docker-compose exec mysql mysql -u root -proot brainbolt


<!-- run app inside docker on another port -->
uvicorn app.main:app --host 0.0.0.0 --port 8080