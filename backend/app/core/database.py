"""SQLAlchemy engine and session management reusing analytics.scripts.config."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from analytics.scripts.config import get_sqlalchemy_engine


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Cached SQLAlchemy Engine built via analytics.scripts.config.get_sqlalchemy_engine."""
    return get_sqlalchemy_engine()


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return a configured SQLAlchemy Session factory."""
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, future=True)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a transactional read-only/analytical DB session."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
