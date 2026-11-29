"""Database configuration for ALEX GSM.

Set DATABASE_URL to a PostgreSQL connection string for production.
SQLite remains available for local development.
"""
import os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

def normalize_database_url(raw_url: str) -> str:
    """Use psycopg 3 explicitly and accept legacy postgres:// URLs."""
    value = (raw_url or "").strip()
    if value.startswith("postgres://"):
        value = "postgresql+psycopg://" + value[len("postgres://"):]
    elif value.startswith("postgresql://"):
        value = "postgresql+psycopg://" + value[len("postgresql://"):]
    if not value:
        raise RuntimeError("DATABASE_URL est vide.")
    return value

DATABASE_URL = normalize_database_url(
    os.getenv("DATABASE_URL", "sqlite:///./alexgsm.db")
)

_is_sqlite = DATABASE_URL.startswith("sqlite")
_engine_options = {"pool_pre_ping": True}
if _is_sqlite:
    _engine_options["connect_args"] = {"check_same_thread": False}
else:
    # Small, conservative pool suitable for a modest Render web service.
    _engine_options.update(pool_size=5, max_overflow=5, pool_recycle=1800)

engine = create_engine(DATABASE_URL, **_engine_options)
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)

def check_database_connection() -> None:
    """Raise the underlying SQLAlchemy error if the database is unreachable."""
    with engine.connect() as connection:
        connection.exec_driver_sql("SELECT 1")
