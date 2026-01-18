"""Database configuration and session management for production (Turso)."""
import time
import logging
from typing import Generator
from sqlalchemy import create_engine, text, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from .config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Validate database configuration at module load
_missing = settings.validate_required_settings()
if "TURSO_DATABASE_URL" in _missing or "TURSO_AUTH_TOKEN" in _missing:
    raise RuntimeError(
        "Database not configured. Required environment variables:\n"
        "  - TURSO_DATABASE_URL: Your Turso database URL (libsql://your-db.turso.io)\n"
        "  - TURSO_AUTH_TOKEN: Your Turso authentication token\n"
        "\nGet these from https://turso.tech dashboard."
    )


def create_db_engine():
    """Create database engine with Turso configuration."""
    try:
        import sqlalchemy_libsql
    except ImportError:
        raise RuntimeError(
            "sqlalchemy-libsql package not installed. "
            "Install with: pip install sqlalchemy-libsql"
        )

    db_url = settings.database_url  # Uses the property that includes auth token

    engine = create_engine(
        db_url,
        echo=settings.debug,
        pool_pre_ping=True,  # Verify connections before use
        pool_recycle=settings.db_pool_recycle,  # Recycle connections after 30 min
    )

    # Add connection event listeners for monitoring
    @event.listens_for(engine, "connect")
    def on_connect(dbapi_conn, connection_record):
        logger.info("Database connection established")

    @event.listens_for(engine, "checkout")
    def on_checkout(dbapi_conn, connection_record, connection_proxy):
        logger.debug("Database connection checked out from pool")

    return engine


def _create_engine_with_retry() -> any:
    """Create engine with retry logic for transient failures."""
    last_error = None

    for attempt in range(settings.db_connect_retries):
        try:
            engine = create_db_engine()
            # Test the connection
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database connection verified successfully")
            return engine
        except OperationalError as e:
            last_error = e
            logger.warning(
                f"Database connection attempt {attempt + 1}/{settings.db_connect_retries} failed: {e}"
            )
            if attempt < settings.db_connect_retries - 1:
                time.sleep(settings.db_retry_delay * (attempt + 1))  # Exponential backoff

    raise RuntimeError(
        f"Failed to connect to database after {settings.db_connect_retries} attempts. "
        f"Last error: {last_error}"
    )


# Create engine with retry
engine = _create_engine_with_retry()

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


class DatabaseError(Exception):
    """Custom exception for database errors."""
    pass


def get_db() -> Generator[Session, None, None]:
    """
    Dependency to get database session with error handling.

    Usage in FastAPI:
        @router.get("/items")
        def get_items(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as e:
        logger.error(f"Database error in request: {e}")
        db.rollback()
        raise DatabaseError(f"Database operation failed: {str(e)}")
    finally:
        db.close()


def init_db():
    """Initialize database tables."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully")
    except SQLAlchemyError as e:
        logger.error(f"Failed to initialize database tables: {e}")
        raise


def health_check() -> dict:
    """
    Check database connectivity and return health status.

    Returns:
        dict with status and details
    """
    try:
        start = time.time()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        latency_ms = (time.time() - start) * 1000

        return {
            "status": "healthy",
            "database": "turso",
            "latency_ms": round(latency_ms, 2),
        }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "database": "turso",
            "error": str(e),
        }


def execute_with_retry(session: Session, operation: callable, max_retries: int = 3):
    """
    Execute a database operation with retry logic.

    Args:
        session: SQLAlchemy session
        operation: Callable that performs the database operation
        max_retries: Maximum number of retry attempts

    Returns:
        Result of the operation

    Raises:
        DatabaseError if all retries fail
    """
    last_error = None

    for attempt in range(max_retries):
        try:
            result = operation()
            session.commit()
            return result
        except OperationalError as e:
            last_error = e
            session.rollback()
            logger.warning(f"Database operation attempt {attempt + 1}/{max_retries} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(0.5 * (attempt + 1))
        except SQLAlchemyError as e:
            session.rollback()
            raise DatabaseError(f"Database operation failed: {str(e)}")

    raise DatabaseError(
        f"Database operation failed after {max_retries} attempts. Last error: {last_error}"
    )
