#!/bin/sh
set -e

echo "Waiting for MySQL..."
max_attempts=30
attempt=0

while [ $attempt -lt $max_attempts ]; do
  if python -c "
import asyncio
import os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

url = os.getenv('DATABASE_URL', 'mysql+aiomysql://brainbolt:brainbolt@mysql:3306/brainbolt')
async def check():
  try:
    engine = create_async_engine(url)
    async with engine.begin() as conn:
      await conn.run_sync(lambda c: c.execute(text('SELECT 1')))
    return True
  except Exception:
    return False

if asyncio.run(check()):
  exit(0)
exit(1)
" 2>/dev/null; then
    echo "MySQL is ready"
    break
  fi
  attempt=$((attempt + 1))
  echo "Attempt $attempt/$max_attempts - MySQL not ready, waiting 2s..."
  sleep 2
done

if [ $attempt -eq $max_attempts ]; then
  echo "MySQL did not become ready in time"
  exit 1
fi

echo "Seeding questions..."
python -m scripts.seed_questions 2>/dev/null || echo "Seed skipped (may already exist)"

echo "Starting app..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
