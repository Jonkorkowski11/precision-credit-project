"""
=============================================================================
PERCISION CREDIT REPAIR — Application Configuration
=============================================================================
Centralized settings loaded from environment variables.
Uses Pydantic Settings for type-safe config management.
=============================================================================
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Settings:
    """Application settings loaded from environment variables."""

    # --- App ---
    APP_NAME: str = "Percision Credit Repair"
    APP_VERSION: str = "5.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    ALLOWED_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    ] + (["*"] if os.getenv("DEBUG", "false").lower() == "true" else [])

    # --- Database ---
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "sqlite:///percision_master.db"
    )

    # --- Security / Encryption ---
    FERNET_KEY: str = os.getenv("FERNET_KEY", "")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "CHANGE-ME-IN-PRODUCTION")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "15")
    )
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = int(
        os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7")
    )

    # --- Redis / Celery ---
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # --- External: OpenAI ---
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # --- External: Lob.com (USPS Mail) ---
    LOB_API_KEY: str = os.getenv("LOB_API_KEY", "")

    # --- External: AWS S3 ---
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", "percision-documents")
    S3_REGION: str = os.getenv("S3_REGION", "us-east-1")

    # --- External: Stripe ---
    STRIPE_SECRET_KEY: str = os.getenv("STRIPE_SECRET_KEY", "")
    STRIPE_WEBHOOK_SECRET: str = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    # --- Supabase ---
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    # --- Array Credit API (DEPRECATED) ---
    ARRAY_API_KEY: str = os.getenv("ARRAY_API_KEY", "")
    ARRAY_CLIENT_ID: str = os.getenv("ARRAY_CLIENT_ID", "")
    ARRAY_CLIENT_SECRET: str = os.getenv("ARRAY_CLIENT_SECRET", "")
    ARRAY_APP_KEY: str = os.getenv("ARRAY_APP_KEY", "")
    ARRAY_ENVIRONMENT: str = os.getenv("ARRAY_ENVIRONMENT", "sandbox")

    # --- Experian Credit API ---
    EXPERIAN_CLIENT_ID: str = os.getenv("EXPERIAN_CLIENT_ID", "")
    EXPERIAN_CLIENT_SECRET: str = os.getenv("EXPERIAN_CLIENT_SECRET", "")
    EXPERIAN_API_KEY: str = os.getenv("EXPERIAN_API_KEY", "")
    EXPERIAN_ENVIRONMENT: str = os.getenv("EXPERIAN_ENVIRONMENT", "sandbox")

    # --- File Storage ---
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads")
    PDF_OUTPUT_DIR: str = os.getenv("PDF_OUTPUT_DIR", "generated_pdfs")


settings = Settings()
