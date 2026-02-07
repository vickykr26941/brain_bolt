"""Application configuration."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    app_name: str = "BrainBolt"
    debug: bool = False

    # Database (MySQL)
    database_url: str = "mysql+aiomysql://brainbolt:brainbolt@localhost:3306/brainbolt"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret_key: str = "change-me-in-production-use-long-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24  # 24 hours

    # Rate limiting
    rate_limit_per_minute: int = 100

    # Quiz constants
    difficulty_min: int = 1
    difficulty_max: int = 5
    streak_decay_hours: int = 24
    base_score: float = 10.0
    streak_multiplier_per_step: float = 0.2
    streak_multiplier_cap: float = 3.0
    leaderboard_default_limit: int = 10


settings = Settings()
