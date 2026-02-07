# BrainBolt - Implementation Plan

## 1. Project Summary (Minimal)

**BrainBolt** = Adaptive quiz app. One question at a time. Correct → harder; wrong → easier. Streaks multiply score. Live leaderboards for total score and streak.

---

## 2. Final Decisions (Confirmed)

| # | Decision |
|---|----------|
| 1 | **Auth**: JWT token |
| 2 | **Streak decay**: 24h |
| 3 | **Database**: MySQL + Redis |
| 4 | **Difficulty**: 1–5 |
| 5 | **Leaderboard**: Top 10 |
| 6 | **Real-time**: Polling via API response (no WebSocket) |
| 7 | **User creation**: User must be created first (signup before quiz) |
| 8 | **Question pool**: 5 per level, 1000 total (~200 per difficulty) |
| 9 | **Rate limiting**: 100 req/min per user |
| 10 | **Load test**: 50 concurrent users (optional) |

---

## 3. High-Level Design (HLD)

### Architecture (Monolith)

```
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Monolith                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Quiz Router │  │ Metrics     │  │ Leaderboard Router       │  │
│  │ /v1/quiz/*  │  │ /v1/quiz/   │  │ /v1/leaderboard/*        │  │
│  │             │  │ metrics     │  │                          │  │
│  └──────┬──────┘  └──────┬──────┘  └────────────┬──────────────┘  │
│         │                │                      │                  │
│  ┌──────┴────────────────┴──────────────────────┴──────────────┐ │
│  │                    Service Layer                             │ │
│  │  QuizService | MetricsService | LeaderboardService            │ │
│  └──────┬───────────────────────────────────────────────────────┘ │
│         │                                                          │
│  ┌──────┴───────────────────────────────────────────────────────┐ │
│  │                    Repository Layer                           │ │
│  │  UserRepo | QuestionRepo | AnswerRepo | LeaderboardRepo         │ │
│  └──────┬───────────────────────────────────────────────────────┘ │
│         │                                                          │
│  ┌──────┴───────────────────────────────────────────────────────┐ │
│  │                    Cache Layer (Redis)                         │ │
│  │  UserState | QuestionPool | Leaderboard (sorted sets)           │ │
│  └──────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
         │                                    │
         ▼                                    ▼
┌─────────────────┐                 ┌─────────────────┐
│     MySQL       │                 │     Redis       │
│   (persistent)  │                 │   (cache/real-  │
│                 │                 │   time rank)    │
└─────────────────┘                 └─────────────────┘
```

### Data Flow

1. **nextQuestion**: Get user state from cache/DB → compute next difficulty → pick question from pool → return question + current state.
2. **submitAnswer**: Validate idempotency → compute correctness → update streak → compute score delta → persist answer → update user state → update leaderboards → return response with ranks.
3. **getUserMetrics**: Aggregate from user_state + answer_log.

### Consistency Model

- **Strong consistency** for user score/streak: single DB transaction per answer.
- **Leaderboard**: Redis sorted sets; updated synchronously after each answer.
- **Cache invalidation**: Write-through; on answer submit, update DB + Redis + leaderboard in order.

### Failure Modes

- Redis down: Fall back to DB reads; leaderboard may be stale.
- DB down: All writes fail; return 503.
- Idempotency: Answer log dedup by `answerIdempotencyKey`.

---

## 4. Database Schema Plan (MySQL)

### Tables

- **users**: id, email, password_hash, created_at (signup required)
- **questions**: id, difficulty, prompt, choices(JSON), correct_answer_hash, source(seeded|llm_generated), tags, created_at — LLM-ready
- **user_state**: user_id, current_difficulty, streak, max_streak, total_score, last_question_id, last_answer_at, state_version, updated_at
- **answer_log**: id, user_id, question_id, session_id, difficulty, answer, correct, score_delta, streak_at_answer, answered_at, idempotency_key (UNIQUE)
- **leaderboard_score**: user_id, total_score, updated_at
- **leaderboard_streak**: user_id, max_streak, updated_at

### Question Source (LLM-Ready)

- `source` enum: `seeded` | `llm_generated` — for future LLM-generated questions at runtime

### Migrations

- Alembic for schema migrations.
- Seed script for questions.

---

## 5. API Schema Plan

### Base

- **Base URL**: `/v1`
- **Auth**: `Authorization: Bearer <jwt_token>` (JWT)
- **Content-Type**: `application/json`

---

### POST /v1/auth/signup

**Request**: `{ "email": "user@example.com", "password": "..." }`  
**Response 201**: `{ "id": "uuid", "email": "..." }`

### POST /v1/auth/login

**Request**: `{ "email": "user@example.com", "password": "..." }`  
**Response 200**: `{ "access_token": "jwt", "token_type": "bearer" }`

---

### GET /v1/quiz/next

**Request**

| Param | Type | Required | Description |
|-------|------|----------|-------------|
| sessionId | UUID | No | If omitted, new session created |
| userId | - | Yes | Via header `X-User-Id` |

**Response 200**

```json
{
  "questionId": "uuid",
  "difficulty": 1,
  "prompt": "What is 2+2?",
  "choices": ["2", "3", "4", "5"],
  "sessionId": "uuid",
  "stateVersion": 5,
  "currentScore": 125.5,
  "currentStreak": 3
}
```

**Errors**: 401 (missing userId), 404 (no questions)

---

### POST /v1/quiz/answer

**Request**

```json
{
  "sessionId": "uuid",
  "questionId": "uuid",
  "answer": "4",
  "stateVersion": 5,
  "answerIdempotencyKey": "uuid or unique string"
}
```

**Response 200**

```json
{
  "correct": true,
  "newDifficulty": 2,
  "newStreak": 4,
  "scoreDelta": 15.5,
  "totalScore": 141.0,
  "stateVersion": 6,
  "leaderboardRankScore": 3,
  "leaderboardRankStreak": 2
}
```

**Errors**: 400 (invalid request), 409 (state version mismatch), 200 with same data (idempotent duplicate)

---

### GET /v1/quiz/metrics

**Request**: `X-User-Id` header

**Response 200**

```json
{
  "currentDifficulty": 3,
  "streak": 5,
  "maxStreak": 12,
  "totalScore": 450.5,
  "accuracy": 0.78,
  "difficultyHistogram": { "1": 10, "2": 25, "3": 30, "4": 15, "5": 5 },
  "recentPerformance": ["correct", "wrong", "correct", "correct"]
}
```

---

### GET /v1/leaderboard/score

**Query**: `?limit=10` (default 10)

**Response 200**

```json
{
  "entries": [
    { "userId": "uuid", "totalScore": 1200.5, "rank": 1 },
    { "userId": "uuid", "totalScore": 980.0, "rank": 2 }
  ],
  "userRank": 3
}
```

---

### GET /v1/leaderboard/streak

**Query**: `?limit=10`

**Response 200**

```json
{
  "entries": [
    { "userId": "uuid", "maxStreak": 25, "rank": 1 }
  ],
  "userRank": 2
}
```

---

## 6. Design Patterns

| Pattern | Use |
|---------|-----|
| **Repository** | Abstract DB access (UserRepo, QuestionRepo, AnswerRepo, LeaderboardRepo) |
| **Service** | Business logic (QuizService, MetricsService, LeaderboardService) |
| **Dependency Injection** | FastAPI Depends() for services, DB session, Redis |
| **Idempotency** | `answerIdempotencyKey` → check answer_log before processing |
| **Circuit Breaker** | Optional for Redis fallback |
| **Write-through Cache** | Update DB, then Redis on each write |

---

## 7. Adaptive Algorithm (Pseudocode)

```
DIFFICULTY_MIN = 1, DIFFICULTY_MAX = 5
STEP_UP = 1, STEP_DOWN = 1

function getNextDifficulty(currentDifficulty, correct):
    if correct:
        return min(currentDifficulty + STEP_UP, DIFFICULTY_MAX)
    else:
        return max(currentDifficulty - STEP_DOWN, DIFFICULTY_MIN)
```

**Edge cases**:
- First question: difficulty = 1
- Ping-pong (correct, wrong, correct, wrong): difficulty oscillates
- Boundary: at 5 correct → stay 5; at 1 wrong → stay 1

---

## 8. Score Calculation (Pseudocode)

```
BASE_SCORE = 10
STREAK_MULTIPLIER_CAP = 3.0
STREAK_MULTIPLIER_PER_STEP = 0.2  # e.g. streak 5 → 1 + 5*0.2 = 2.0

function computeScoreDelta(difficulty, correct, streak):
    if not correct:
        return 0
    difficultyWeight = difficulty  # 1–5
    streakMultiplier = min(1 + streak * STREAK_MULTIPLIER_PER_STEP, STREAK_MULTIPLIER_CAP)
    return BASE_SCORE * difficultyWeight * streakMultiplier
```

---

## 9. Cache Strategy (Redis)

| Key | TTL | Invalidation |
|-----|-----|--------------|
| `user_state:{userId}` | 24h | Write-through on answer |
| `question_pool:{difficulty}` | 1h | Refresh on app start / rarely |
| `leaderboard:score` | Sorted set | Update on each answer |
| `leaderboard:streak` | Sorted set | Update on each answer |
| `idempotency:{key}` | 24h | Check before insert |

**Real-time**: Leaderboard and user state updated in same request → next `next`/`answer` sees fresh data.

---

## 10. Edge Cases

| Edge Case | Handling |
|-----------|----------|
| Streak reset on wrong | Set streak = 0 in same transaction |
| Streak decay (inactivity) | On nextQuestion, if last_answer_at > 24h, reset streak to 0 |
| Duplicate answer (idempotency) | Check `idempotency_key`; return cached response |
| State version mismatch | Return 409; client refetches state |
| No questions at difficulty | Fall back to nearest difficulty |
| First-time user | Create user + user_state; difficulty = 1 |
| Boundary difficulty 1 wrong | Stay at 1 |
| Boundary difficulty 5 correct | Stay at 5 |

---

## 11. Project Structure (Monolith)

```
brain_bolt/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── api/
│   │   ├── v1/
│   │   │   ├── quiz.py
│   │   │   └── leaderboard.py
│   ├── services/
│   │   ├── quiz_service.py
│   │   ├── metrics_service.py
│   │   └── leaderboard_service.py
│   ├── repositories/
│   │   ├── user_repo.py
│   │   ├── question_repo.py
│   │   ├── answer_repo.py
│   │   └── leaderboard_repo.py
│   ├── models/
│   │   ├── db_models.py
│   │   └── schemas.py
│   ├── core/
│   │   ├── adaptive.py
│   │   ├── scoring.py
│   │   └── cache.py
│   └── middleware/
│       ├── rate_limit.py
│       └── auth.py
├── alembic/
├── scripts/
│   └── seed_questions.py
├── tests/
├── docker/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── PLANNING.md
```

---

## 12. Tech Stack

- **Backend**: Python 3.11+, FastAPI
- **DB**: MySQL 8+
- **Cache**: Redis 7+
- **ORM**: SQLAlchemy 2.0 (async)
- **Migrations**: Alembic
- **Load test**: Locust or k6
- **Container**: Docker, docker-compose

---

## Next Steps

1. **You answer** the clarification questions in Section 2.
2. **I implement** according to this plan.
3. **Optional**: Adjust plan based on your answers.

Reply with your choices (or "use assumptions") and we proceed.
