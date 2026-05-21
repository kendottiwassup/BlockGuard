"""
BlockGuard Configuration Module.

Manages all application settings using a class-based hierarchy.
Environment variables are loaded from a `.env` file via python-dotenv.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Base configuration with shared defaults."""

    # --- Flask Core ---
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "blockguard-dev-secret-change-in-prod")

    # --- Database ---
    DATABASE: str = os.environ.get("DATABASE_PATH", "blockguard_ledger.db")

    # --- AI / Groq API ---
    GROQ_API_KEY: str = os.environ.get("GROQ_API_KEY", "")
    GROQ_URL: str = "https://api.groq.com/openai/v1/chat/completions"
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    GROQ_TEMPERATURE: float = 0.5
    GROQ_TIMEOUT: int = 15

    # --- Web Crawler ---
    CRAWLER_TIMEOUT: int = 8
    CRAWLER_USER_AGENT: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )

    # --- AI Scan Thresholds ---
    IMAGE_PHASH_THRESHOLD: int = 10       # Hamming distance for perceptual hash match
    TEXT_SIMILARITY_THRESHOLD: float = 0.60  # SequenceMatcher ratio for plagiarism

    # --- File Uploads ---
    MAX_CONTENT_LENGTH: int = 32 * 1024 * 1024  # 32 MB max upload


class DevelopmentConfig(Config):
    """Development-specific overrides."""
    FLASK_DEBUG: bool = True


class ProductionConfig(Config):
    """Production-specific overrides."""
    FLASK_DEBUG: bool = False


def get_config() -> Config:
    """Factory that returns the correct config object based on the environment.

    Returns:
        A Config instance matching the FLASK_ENV environment variable.
    """
    env = os.environ.get("FLASK_ENV", "development").lower()
    configs = {
        "development": DevelopmentConfig,
        "production": ProductionConfig,
    }
    return configs.get(env, DevelopmentConfig)()
