"""Database engine, session management, and safe SQLite column migration."""
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_schema_migrations(target_engine=None):
    """Safely add newly introduced columns on existing SQLite databases."""
    eng = target_engine or engine
    if not str(eng.url).startswith("sqlite"):
        return

    with eng.begin() as conn:
        existing_tables = {
            row[0]
            for row in conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            ).fetchall()
        }
        if "optimization_runs" in existing_tables:
            cols = {
                row[1]
                for row in conn.execute(text("PRAGMA table_info(optimization_runs)")).fetchall()
            }
            if "owner_id" not in cols:
                conn.execute(text("ALTER TABLE optimization_runs ADD COLUMN owner_id VARCHAR(36)"))
            if "workspace_id" not in cols:
                conn.execute(text("ALTER TABLE optimization_runs ADD COLUMN workspace_id VARCHAR(36)"))
            if "visibility" not in cols:
                conn.execute(
                    text("ALTER TABLE optimization_runs ADD COLUMN visibility VARCHAR(20) DEFAULT 'public_demo'")
                )
            conn.execute(
                text("UPDATE optimization_runs SET visibility = 'public_demo' WHERE visibility IS NULL")
            )


def init_db(target_engine=None):
    """Create all tables and apply safe column migrations."""
    eng = target_engine or engine
    import backend.app.models.optimization_run  # noqa: F401
    import backend.app.models.platform  # noqa: F401
    Base.metadata.create_all(bind=eng)
    ensure_schema_migrations(eng)


def get_db():
    """Dependency for providing request-scoped database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
