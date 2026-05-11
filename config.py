"""
config.py — loads all environment variables via pydantic-settings.
All other modules import `settings` from here; never read os.environ directly.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Reddit ─────────────────────────────────────────────────────────────────
    # No API key needed — we use the public JSON endpoints.
    # User-Agent is still required by Reddit's ToS; include your Reddit username.
    reddit_user_agent: str = Field(
        default="ai-digest-bot/1.0 (by u/your_reddit_username)",
        description="PRAW user-agent string",
    )

    # ── Gemini ─────────────────────────────────────────────────────────────────
    gemini_api_key: str = Field(..., description="Google AI Studio API key")
    gemini_model: str = Field(
        default="gemini-2.5-flash",
        description="Gemini model name",
    )
    gemini_max_output_tokens: int = Field(
        default=2048,
        description="Max tokens for the digest summary",
    )

    # ── Telegram ───────────────────────────────────────────────────────────────
    telegram_bot_token: str = Field(..., description="Token from @BotFather")
    telegram_chat_id: str = Field(
        ..., description="Your personal chat ID or channel username"
    )

    # ── Ingestion tuning ───────────────────────────────────────────────────────
    subreddits: list[str] = Field(
        default=[
            "OpenAI",
            "GenerativeAI",
            "MachineLearning",
            "ArtificialInteligence",
            "LLMDevs",
            "ClaudeAI",
        ],
        description="Subreddits to monitor",
    )
    posts_per_subreddit: int = Field(
        default=3,
        description="How many top posts to fetch per subreddit per run",
    )
    min_score: int = Field(
        default=100,
        description="Minimum upvote score to include a post",
    )

    # ── Paths ──────────────────────────────────────────────────────────────────
    seen_ids_path: str = Field(
        default="data/seen_ids.json",
        description="Path to the dedup store",
    )
    last_digest_path: str = Field(
        default="data/last_digest.md",
        description="Path to save the last generated digest (optional debug aid)",
    )


# Singleton — import this everywhere
settings = Settings(posts_per_subreddit=5, min_score=60)