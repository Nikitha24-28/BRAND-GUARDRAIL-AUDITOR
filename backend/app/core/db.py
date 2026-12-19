"""Database engine, session management, and initialization helpers."""

import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./brand_guardrail.db")


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy 2.x declarative models."""


def create_db_engine(database_url: str = DATABASE_URL) -> Engine:
    """Create a SQLAlchemy engine, enabling check_same_thread=False for SQLite."""
    connect_args: dict[str, object] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(database_url, connect_args=connect_args, future=True)


engine: Engine = create_db_engine()
SessionLocal: sessionmaker[Session] = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def init_db(target_engine: Engine | None = None) -> None:
    """Create all database tables if they do not already exist."""
    import app.models  # noqa: F401  # Ensure models are registered on Base.metadata

    Base.metadata.create_all(bind=target_engine or engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
