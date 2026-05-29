"""
=============================================================================
PERCISION CREDIT REPAIR — Database Engine & Session Management
=============================================================================
Supports both SQLite (local dev) and PostgreSQL (production).
=============================================================================
"""

from sqlmodel import SQLModel, create_engine, Session
from app.config import settings

# Connection args differ between SQLite and Postgres
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    connect_args=connect_args,
)


def init_db():
    """Create all tables. Called on application startup."""
    SQLModel.metadata.create_all(engine)


def get_db():
    """FastAPI dependency — yields a database session per request."""
    with Session(engine) as session:
        yield session
